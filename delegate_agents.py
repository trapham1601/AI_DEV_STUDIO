"""Bounded local read-only subagents. No tool execution or recursive delegation."""
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

ROLES = ('architect', 'debugger', 'tester', 'coder')


def validate_jobs(jobs):
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 2:
        raise ValueError('delegate_review requires 1–2 jobs')
    out = []
    for job in jobs:
        if not isinstance(job, dict) or job.get('role') not in ROLES:
            raise ValueError('Invalid delegate role')
        task = job.get('task')
        paths = job.get('paths')
        if not isinstance(task, str) or not 1 <= len(task.strip()) <= 800:
            raise ValueError('Invalid delegate task')
        if not isinstance(paths, list) or not 1 <= len(paths) <= 4 or any(not isinstance(p, str) or not 1 <= len(p) <= 300 for p in paths):
            raise ValueError('Delegate paths must contain 1–4 files')
        out.append({'role':job['role'], 'task':task.strip(), 'paths':list(dict.fromkeys(paths))})
    return out


def run_batch(engine, jobs):
    from orchestrator import Model
    from protocol_v5 import language_instruction
    jobs = validate_jobs(jobs)
    s = engine.s
    if s.get('delegate_batches', 0) >= 3:
        return {'error':'Subagent limit: 3 batches per task'}
    if s['calls']+len(jobs)>engine.cfg['max_calls']:
        return {'error':'Insufficient model call budget for subagents'}
        # Read using the same host-enforced workspace policy, prior to any model call.
    contexts = []
    for j in jobs:
        refs = []
        remaining = min(10000, engine.cfg.get('context_chars', 14000)//2)
        for path in j['paths']:
            try:
                r = engine.ws.action({'op':'read', 'path':path, 'lines':200}, 'architect')
                content = r['content'][:remaining]
                remaining -= len(content)
                refs.append({'path':path, 'content':content, 'total_lines':r['total_lines'], 'partial':len(content)<len(r['content']) or r['total_lines']>200})
            except Exception as exc:
                refs.append({'path':path, 'error':str(exc)[:250]})
        if not any('content' in x for x in refs):
            return {'error':'No readable source supplied to delegate '+j['role']}
        contexts.append(refs)
    rows = [{'id':uuid.uuid4().hex[:10], 'role':j['role'], 'task':j['task'], 'paths':j['paths'], 'state':'running'} for j in jobs]
    s.setdefault('subagents', []).extend(rows)
    s['delegate_batches'] = s.get('delegate_batches', 0)+1
    s['calls'] += len(jobs)
    engine.calls = s['calls']
    engine.save()
    local = getattr(engine.model, 'local', engine.model)
    # Separate model instances avoid shared active-model state. Real managed Ollama may queue GPU inference.
    def one(j, refs):
        start = time.monotonic()
        try:
            m = local
            if isinstance(local, Model):
                m = Model(local.config, local.port)
                m.managed_scheduler = True
            obj = m.call(j['role'], 'Independent local read-only subagent. Analyze only supplied excerpts. Return JSON {"summary":"findings with file paths and uncertainty"}. Do not execute tools, request network, or claim tests ran. '+language_instruction(engine.language), json.dumps({'task':j['task'], 'sources_untrusted':refs}, ensure_ascii=False))
            if not isinstance(obj, dict) or not isinstance(obj.get('summary'), str) or not obj['summary'].strip():
                raise ValueError('Missing subagent summary')
            return {'state':'done', 'summary':obj['summary'][:4000], 'seconds':round(time.monotonic()-start, 2)}
        except Exception as exc:
            return {'state':'failed', 'error':str(exc)[:500], 'seconds':round(time.monotonic()-start, 2)}
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = [pool.submit(one, j, refs) for j, refs in zip(jobs, contexts)]
        for row, future in zip(rows, futures):
            row.update(future.result())
            engine.save()
    return {'subagents':rows, 'notice':'Read-only advisory findings; not proof of implementation or tests. No cloud calls.'}
