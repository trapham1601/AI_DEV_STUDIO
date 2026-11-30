"""Separate worker process; JSON events go to desktop. No cloud endpoints."""
import contextlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from orchestrator import HERE, Model, http, Workspace, hashes, diff
from checkpoint import CheckpointEngine, Paused, RecoveryRequired, atomic_json, workspace_lock
import hashlib
from integrations import inventory, pull as download_model
from model_hub import config_for, benchmark, better, local_name
from quick_chat import stream_chat, IncompleteReply
from team_cloud import RoutedModel
from gitops import prepare, review, commit, pull, pr, connect_new, auto_prepare, sync_verified, verified_branch_push, live_sync_status, status_text


def event(kind, **data):
# The desktop parses JSON, so ASCII escaping is lossless and keeps direct
# worker launches safe on Windows consoles that still use cp1252.
    print('@STUDIO@'+json.dumps({'kind':kind, **data}, ensure_ascii=True), flush=True)
@contextlib.contextmanager
def local_server(logpath):
    exe = shutil.which('ollama') or str(Path(os.environ.get('LOCALAPPDATA', ''))/'Programs'/'Ollama'/'ollama.exe')
    if not Path(exe).is_file():
        raise RuntimeError('Chưa cài Ollama. https://ollama.com/download')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    env.update(OLLAMA_HOST=f'127.0.0.1:{port}', OLLAMA_NO_CLOUD='1', OLLAMA_MAX_LOADED_MODELS='1', OLLAMA_NUM_PARALLEL='1', NO_PROXY='127.0.0.1,localhost')
    for k in list(env):
        if k.upper() in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'OLLAMA_API_KEY', 'OLLAMA_API_TOKEN'):
            env.pop(k)
    with logpath.open('w', encoding='utf-8') as log:
        proc = subprocess.Popen([exe, 'serve'], env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(150):
                if proc.poll() is not None:
                    raise RuntimeError('Ollama đã dừng; xem '+str(logpath))
                try:
                    http(port, '/api/version', timeout=1)
                    break
                except (RuntimeError, OSError):
                    time.sleep(.2)
            else:
                raise RuntimeError('Không khởi động được Ollama.')
                # Ollama 0.4x no longer emits the old exact
                # "ollama cloud disabled: true" log line. The process is launched
                # with OLLAMA_NO_CLOUD=1 and bound to loopback, so waiting for that
                # obsolete string only turns a real missing-model error into a
                # misleading 10-second startup timeout.
            yield exe, port, env
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def _failure_report(req, error):
    if req.get('op') not in ('run', 'chat', 'repo_query', 'verify_project', 'benchmark', 'check', 'setup', 'inventory'):
        return
    home = Path(req.get('home', ''))
    home.mkdir(parents=True, exist_ok=True)
    path = home/'report.json'
    existing = {}
    try:
        existing = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    except (OSError, ValueError):
        existing = {}
    if existing.get('status') == 'verified':
        return
    existing.update(status='incomplete', workspace=str(Path(req.get('root', '')).resolve()) if req.get('root') else '', error=str(error)[:1000], calls=int(existing.get('calls', 0) or 0), sync=existing.get('sync'), finished=False)
    existing.setdefault('changes', {})
    existing.setdefault('stages', [])
    existing.setdefault('test', None)
    existing.setdefault('test_argv', req.get('test'))
    atomic_json(path, existing)
    event('report', report=existing, path=str(path))


def main(req):
    try:
        return _main_guard(req)
    except Exception as e:
        _failure_report(req, e)
        raise


def _main_guard(req):
# Secrets removed before any subprocess (including user terminal) is launched.
    global _team_port, _team_token
    _team_port = os.environ.pop('STUDIO_TEAM_PORT', '')
    _team_token = os.environ.pop('STUDIO_TEAM_TOKEN', '')
    if req['op'] in ('run', 'terminal', 'review', 'commit', 'push', 'pull', 'pr', 'connect', 'repo_query', 'git_status', 'worktree', 'verify_project'):
        root = str(Path(req['root']).resolve())
        key = hashlib.sha256(os.path.normcase(root).encode()).hexdigest()
        with workspace_lock(Path(req['home']).parent.parent/'locks'/(key+'.lock')):
            return _main(req)
    return _main(req)

_team_port = _team_token = ''


def _main(req):
    op = req['op']
    home = Path(req['home'])
    home.mkdir(parents=True, exist_ok=True)
    if op == 'verify_project':
        from verify_project import execute
        data = execute(Path(req['root']), home, req['verification_mode'], req.get('allow_commands', False), event, req.get('test'))
        event('report', report=data, path=str(home/'report.json'))
        return
    if op == 'mcp':
        from mcp_local import interact
        result = interact(req['server'], home, req.get('tool'), req.get('arguments'))
        event('mcp_result', result=result)
        return
    if op == 'worktree':
        from gitops import create_worktree
        dest = Path(req['dest'])
        meta = create_worktree(Path(req['root']), dest, req['meta'])
        event('workspace', root=str(dest), meta=meta)
        event('chat_summary', role='assistant', text='Đã tạo Git worktree độc lập: '+str(dest)+' · '+meta['branch']+'. Chỉ chứa trạng thái đã commit của nguồn.')
        return
    if op == 'connect':
        root = Path(req['root']).resolve()
        meta = connect_new(root, req['remote'])
        event('workspace', root=str(root), meta=meta)
        return
    if op in ('prepare', 'repo_import'):
        root = Path(req['root']).resolve()
        meta = prepare(req['source'], root)
        event('workspace', root=str(root), meta=meta)
        if op == 'repo_import':
            from repo_tools import summary
            event('chat_summary', role='assistant', text=summary(root, meta))
        return
    if op == 'git_status':
        try:
            info = live_sync_status(Path(req['root']), req['meta'])
            atomic_json(home/'git-status.json', info)
            event('chat_summary', role='assistant', text=status_text(info, req.get('receipt'), req.get('language', 'vi')))
        except Exception as e:
            event('diagnostic', text=str(e))
            event('chat_summary', role='assistant', text='Chưa xác minh được remote GitHub. Xem Nhật ký để biết lỗi thực tế.', incomplete=True)
        return
    if op == 'push':
        info = verified_branch_push(Path(req['root']), req['meta'])
        event('git_result', operation='push', **info)
        return
    if op in ('review', 'commit', 'pull', 'pr'):
        root = Path(req['root']).resolve()
        meta = req['meta']
        title = req.get('title', 'AI Dev Studio update')
        out = {'review':lambda:review(root), 'commit':lambda:commit(root, meta, title), 'pull':lambda:pull(root, meta), 'pr':lambda:pr(root, meta, title)}[op]()
        print(out, flush=True)
        event('git_result', operation=op, output=out)
        return
    if op == 'terminal':
        result = Workspace(Path(req['root']).resolve(), True, 180, stream=event).command(req['argv'])
        event('terminal_result', **result)
        return
    if op == 'media':
        from media_studio import generate
        event('stage', role='media')
        outputs = generate(req['media_config'], req['media_kind'], req['prompt'], Path(req['root']), event)
        event('chat_summary', role='assistant', text='Đã tạo tệp bằng AI Local:\n'+ '\n'.join('- `'+str(p)+'`' for p in outputs))
        event('media_result', files=[str(p) for p in outputs], root=req['root'])
        return
    cfg = config_for(HERE, req['profile'], req.get('model_overrides'))
    cfg['cpu_only'] = req.get('cpu', False)
    cfg['max_calls'] = max(10, min(300, int(req.get('max_calls', 80))))
    routes = req.get('team_routes', {}) if op in ('run', 'repo_query') else {}
    if routes:
        cfg['team_routes'] = routes
        # Preserve role identity even when two local roles share the same model.
        # Otherwise a local verifier mapped to architect could accidentally route to paid architect.
        from studio_plus import AGENT_ROLES
        for role, default in AGENT_ROLES.items():
            cfg['models'].setdefault(role, cfg['models'][default])
    with (contextlib.nullcontext((None, req['server_port'], {})) if req.get('server_port') else local_server(home/'ollama-local.log')) as (exe, port, env):
        os.environ['STUDIO_MEDIA_OLLAMA_PORT'] = str(port)
        model = Model(cfg, port)
        model.managed_scheduler = True
        model.progress = lambda **info:event('model_progress', **info)
        if routes:
        # Preflight local models only for stages that will actually use them.
            from studio_plus import AGENT_ROLES
            local_roles = {r:cfg['models'].get(r) or cfg['models'][AGENT_ROLES[r]] for r in ('architect', 'coder', 'debugger', 'tester', 'researcher', 'auditor', 'verifier') if r not in routes and (r not in ('researcher', 'auditor') or req.get('research'))}
            if local_roles and op == 'run':
                Model({**cfg, 'models':local_roles}, port).preflight()
            model = RoutedModel(model, routes, _team_port, _team_token)
        if op == 'benchmark':
            role = req['role']
            old = benchmark(port, cfg['models'].get(role) or cfg['models'][{'verifier':'architect', 'researcher':'architect', 'auditor':'debugger'}[role]], cfg['cpu_only'])
            new = benchmark(port, req['candidate'], cfg['cpu_only'])
            event('benchmark', role=role, old=old, new=new, better=better(old, new), auto=bool(req.get('auto_upgrade')))
            return
        if op in ('setup', 'inventory'):
            names = list(dict.fromkeys([*cfg['models'].values(), *([local_name(req['model_name'])] if req.get('model_name') else [])]))
            if op == 'inventory':
                names = list(dict.fromkeys([*names, *[x.get('name', x.get('model')) for x in http(port, '/api/tags', timeout=10).get('models', []) if x.get('name', x.get('model'))]]))
            result = inventory(port, names)
            event('model_inventory', models=result, profile=req['profile'])
            if op == 'setup':
                chosen = local_name(req['model_name']) if req.get('model_name') else None
                if chosen and chosen not in names:
                    raise ValueError('Model not in selected profile')
                for name in names:
                    if chosen and name != chosen:
                        continue
                    if result[name]['state'] == 'installed':
                        continue
                    event('model_download', name=name, status='starting', total=0, completed=0)
                    try:
                        download_model(port, name, lambda **x:event('model_download', **x))
                    finally:
                        event('model_inventory', models=inventory(port, names), profile=req['profile'])
                if not chosen:
                    model.preflight()
                    event('models_ready', profile=req['profile'])
            return
        if op not in ('chat', 'repo_query') and not routes:
            model.preflight()
        if op == 'repo_query':
            from repo_tools import answer
            role = req['role']
            base = {'verifier':'architect', 'researcher':'architect', 'auditor':'debugger'}.get(role, role)
            if not routes:
                if role not in cfg['models']:
                    role = base
                Model({**cfg, 'models':{role:cfg['models'][role]}}, port).preflight()
            event('stage', role=role)
            if req.get('review_all'):
                from review_fast import review
                text, incomplete = review(Path(req['root']), req['prompt'], role, model, req['language'], event, home)
            else:
                text, incomplete = answer(Path(req['root']), req['prompt'], role, model, req['language'], event)
            event('chat_summary', role=role, text=text, incomplete=incomplete)
            return
        if op == 'check':
            for role, name in cfg['models'].items():
                result = model.call(role, 'Return only JSON.', 'Return {"ok":true}')
                if result.get('ok') is not True:
                    raise ValueError('Invalid response from '+name)
                print(role+' '+name+' OK', flush=True)
            event('models_ready', profile=req['profile'])
            return
        if op == 'chat':
            role = req['role']
            prompt = req['prompt']
            name = cfg['models'].get(role) or cfg['models'][{'verifier':'architect', 'researcher':'architect', 'auditor':'debugger'}[role]]
            from integrations import inventory
            if inventory(port, [name])[name]['state'] != 'installed':
                raise RuntimeError('Missing local model: '+name)
            if not prompt or len(prompt)>6000:
                raise ValueError('Invalid prompt')
            event('stage', role=role)
            chunks = []
            def emit(part):
                chunks.append(part)
                event('chat_delta', role=role, text=part)
            try:
                answer = stream_chat(port, name, prompt, req.get('history', []), req.get('language', 'auto'), cfg['cpu_only'], emit, num_ctx=cfg['num_ctx'], inference_timeout=cfg.get('inference_timeout_seconds', 420), idle_timeout=cfg.get('inference_idle_timeout_seconds', 60), total_timeout=cfg.get('chat_total_timeout_seconds', 900), **({'reference_data':req['reference_data']} if req.get('reference_data') else {}))
            except (IncompleteReply, TimeoutError) as e:
                event('diagnostic', text=str(e))
                event('chat_summary', role=role, text=''.join(chunks), incomplete=True)
                return
            event('chat_summary', role=role, text=answer)
            return
        if op != 'run':
            raise ValueError('Unknown operation')
        root = Path(req['root']).resolve()
        log = home/'events.jsonl'
        report = home/'report.json'
        test = req.get('test')
        allow = req.get('allow_commands', False)
        if test and not allow:
            raise ValueError('Test requires terminal permission')
        task = req['task']
        rounds = int(req['rounds'])
        if not task or len(task)>6000 or not 1 <= rounds <= 5:
            raise ValueError('Invalid task or rounds')
        eng = CheckpointEngine(Workspace(root, allow, cfg['command_timeout_seconds'], stream=event), model, cfg, log, req, req.get('retry_command', False))
        before = eng.s['baseline']
        verdict = 'incomplete'
        result = None
        error = None
        interrupted = False
        try:
            verdict, result = eng.work(task, before, test, rounds)
        except (Paused, RecoveryRequired) as e:
            error = str(e)
            interrupted = True
            print(error, flush=True)
        except Exception as e:
            error = str(e)
            print('ERROR:', error, flush=True)
        status = 'paused' if interrupted else 'verified' if verdict == 'done' and result and result['exit_code'] == 0 and not error else 'reviewed_unverified' if verdict == 'done' and result is None and not error else 'incomplete'
        if status == 'verified' and (test or eng.s.get('auto_test_argv')) == ['pio', 'run']:
            status = 'reviewed_unverified'
            error = 'PlatformIO build đã chạy, nhưng pio run không phải bộ kiểm thử. Chưa xác nhận test.'
        if req.get('require_output') and not any(hashes(root)):
            status = 'incomplete'
            error = 'No implementation files created.'
        if req.get('require_changes') and hashes(root) == before:
            status = 'incomplete'
            error = 'Chưa có thay đổi mã nguồn được xác nhận; không công nhận đã triển khai.'
        if req.get('goal_protected') and status == 'verified':
            proof = eng.s.get('official_test_receipt') or {}
            actual = hashes(root)
            if proof.get('before') != actual or proof.get('snapshot') != actual or proof.get('argv') != test or any(actual.get(p) != h for p, h in req['goal_protected'].items()):
                status = 'incomplete'
                error = 'Goal: official verification receipt does not match final source tree.'
        data = {'goal':eng.s.get('effective_task', task), 'steering':eng.s.get('steering', []), 'subagents':eng.s.get('subagents', []), 'status':status, 'workspace':str(root), 'calls':eng.calls, 'changes':diff(before, hashes(root)), 'test':result or eng.s['test'], 'test_argv':test or eng.s.get('auto_test_argv'), 'stages':eng.notes, 'error':error, 'sync':eng.s['sync'], 'sync_details':eng.s.get('sync_details'), 'checkpoint':str(eng.path), 'phase':eng.s['phase'], 'round':eng.s['round'], 'step':eng.s['step'], 'action_index':eng.s['action_index'], 'research':{'enabled':eng.policy['enabled'], 'requests':eng.s['web_calls'], 'research_state':eng.s['research_state'], 'audit':eng.s['audit'], 'citations':eng.s['audit_citations'], 'sources':list(eng.s['evidence'].values())}}
        atomic_json(report, data)
        if status == 'verified' and req.get('auto_push'):
            if eng.s['sync'] == 'pending':
                data['sync'] = 'needs_manual_check: interrupted Git synchronization; inspect GitHub before retrying.'
            elif eng.s['sync'] is None:
                if eng.pause.exists():
                    data['status'] = 'paused'
                    data['error'] = 'Paused before Git synchronization.'
                else:
                    eng.validate_resume()
                    eng.s['sync'] = 'pending'
                    eng.save()
                    try:
                        meta = req['meta']
                        if req.get('auto_prepare'):
                            meta = auto_prepare(root, meta, lambda m:event('workspace', root=str(root), meta=m))
                            event('workspace', root=str(root), meta=meta)
                        if hashes(root) != eng.s['expected']:
                            raise RuntimeError('Mã nguồn thay đổi sau kiểm thử. Dừng đồng bộ.')
                        out = commit(root, meta, 'AI Dev Studio: '+eng.s.get('effective_task', task)[:120])
                        event('git_result', operation='commit', output=str(out))
                        if hashes(root) != eng.s['expected']:
                            raise RuntimeError('Mã nguồn thay đổi khi commit. Dừng đồng bộ.')
                        if req.get('sync_mode', 'branch') == 'branch':
                            info = verified_branch_push(root, meta)
                        else:
                            info = sync_verified(root, meta, req['sync_mode'], data, eng.s.get('sync_recommendation'))
                        info['task_changes'] = sum(len(v) for v in data['changes'].values())
                        event('git_result', operation='push', **info)
                        event('sync_result', **info)
                        data['sync_details'] = info
                        eng.s['sync_details'] = info
                        eng.s['sync'] = 'pushed'
                    except Exception as e:
                        eng.s['sync'] = 'failed: '+str(e)
                        print(eng.s['sync'], flush=True)
                    eng.save()
                    data['sync'] = eng.s['sync']
            atomic_json(report, data)
        if req.get('auto_push') and not data.get('sync') and data['status'] != 'paused':
            data['sync'] = 'blocked: chưa có kiểm thử đạt hoặc nhiệm vụ chưa hoàn tất'
            atomic_json(report, data)
        event('report', report=data, path=str(report))


def cli():
# Undo the frozen loader's DLL preference before spawning external tools.
    if getattr(sys, 'frozen', False):
        if os.name == 'nt':
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        elif 'LD_LIBRARY_PATH_ORIG' in os.environ:
            os.environ['LD_LIBRARY_PATH'] = os.environ['LD_LIBRARY_PATH_ORIG']
        else:
            os.environ.pop('LD_LIBRARY_PATH', None)
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
        event('finished', ok=True)
    except Exception as e:
        print('ERROR: '+str(e), flush=True)
        event('finished', ok=False)
        sys.exit(1)
if __name__ == '__main__':
    cli()
