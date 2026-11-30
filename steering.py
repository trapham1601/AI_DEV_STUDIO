"""Durable steering mailbox, consumed only at checkpoint boundaries."""
import json
import time
import uuid
from contextlib import contextmanager, ExitStack
from pathlib import Path


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default

@contextmanager
def guard(job):
    from checkpoint import workspace_lock, RecoveryRequired
    with ExitStack() as stack:
        for i in range(30):
            try:
                stack.enter_context(workspace_lock(job/'steer.lock'))
                break
            except RecoveryRequired:
                if i == 29:
                    raise
                time.sleep(.02)
        yield


def submit(job, text):
    from checkpoint import workspace_lock, atomic_json
    job = Path(job)
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1600:
        raise ValueError('Điều chỉnh phải từ 1–1600 ký tự.')
    with guard(job):
        s = read(job/'checkpoint.json', {})
        if not s.get('identity', {}).get('adaptive_harness') or s.get('done') or (job/'steer.closed').exists():
            raise ValueError('Tác vụ chưa sẵn sàng hoặc đã kết thúc; gửi yêu cầu mới.')
        if read(job/'steer.json'):
            raise ValueError('Đang có một điều chỉnh chờ tiếp nhận.')
        if len(s.get('steering', [])) >= 5:
            raise ValueError('Đã đạt 5 lần điều chỉnh cho nhiệm vụ này.')
        entry = {'id':uuid.uuid4().hex, 'text':text.strip(), 'created':time.time()}
        atomic_json(job/'steer.json', entry)
        return entry


def consume(engine, closing=False):
    from checkpoint import workspace_lock
    from agent_harness import project_guidance, research_required
    job = engine.path.parent
    s = engine.s
    # Never discard a persisted action whose side effects need recovery.
    if s.get('pending'):
        return False
    with guard(job):
        entry = read(job/'steer.json')
        if entry:
            applied = s.setdefault('steering', [])
            if not any(x['id'] == entry['id'] for x in applied):
                applied.append(entry)
                goal = s['identity']['task']+'\n\nUser steering (latest instruction wins within existing permissions):\n'+'\n'.join(x['text'] for x in applied)
                s['effective_task'] = goal
                s.setdefault('revision_notes', []).append(list(engine.notes))
                engine.notes.clear()
                engine.research_needed = engine.policy['enabled'] and research_required(goal)
                # Preserve previous actual changes, receipts and consumed budget. Discard stale plan/actions/tests.
                s.update(phase='researcher' if engine.research_needed else 'architect', round=1, step=0, history=[], response=None, action_index=0, architecture=None, stage_states=[], test=None, verdict='incomplete', done=False, audit=None, research_state=None, audit_citations=[], plan=[], guidance=project_guidance(engine.ws.root, goal))
                for k in ('stage_blocker', 'stage_reads', 'duplicate_reads', 'sync_recommendation', 'auto_test_argv'):
                    s.pop(k, None)
                engine.save()
                print('@STUDIO@'+json.dumps({'kind':'steer_applied', 'id':entry['id'], 'text':entry['text']}, ensure_ascii=False), flush=True)
            (job/'steer.json').unlink(missing_ok=True)
            return not s['done']
        if closing:
            (job/'steer.closed').touch()
    return False
