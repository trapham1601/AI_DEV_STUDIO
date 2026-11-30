"""Thread-scoped, durable objective contracts. Never replay an interrupted job.
Goal completion means the specified verification passed, not general model parity.
"""
import copy
import uuid
from pathlib import Path
from checkpoint import atomic_json
from orchestrator import hashes


def protected_paths(snapshot):
    names = {'package.json', 'package-lock.json', 'pyproject.toml', 'pytest.ini', 'setup.cfg', 'tox.ini', 'conftest.py', 'cargo.toml', 'cargo.lock', 'go.mod', 'go.sum', 'platformio.ini', 'makefile', 'cmakelists.txt'}
    return {p:h for p, h in snapshot.items() if (Path(p).name.casefold() in names or any(part.casefold() in ('test', 'tests', '__tests__', '.github') for part in Path(p).parts) or Path(p).name.casefold().startswith(('test_', 'test.')) or any(x in Path(p).name.casefold() for x in ('_test.', '.test.', '.spec.')))}


class Goals:
    def __init__(self, path):
        import json
        self.path = Path(path)
        try:
            self.rows = json.loads(self.path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            self.rows = {}
        if not isinstance(self.rows, dict):
            raise ValueError('Invalid goal store')
            # All unfinished objectives need a deliberate resume after a restart.
        for g in self.rows.values():
            if g['state'] in ('active', 'running'):
                g['state'] = 'interrupted' if g['state'] == 'running' else 'paused'
                g['reason'] = 'Ứng dụng đã khởi động lại; không tự chạy lại tác vụ.'
        self.save()

    def save(self):
        atomic_json(self.path, self.rows)

    def get(self, session):
        return self.rows.get(session)

    def public(self, session):
        g = self.get(session)
        return {k:copy.deepcopy(g[k]) for k in ('id', 'objective', 'root', 'state', 'reason', 'attempts', 'max_attempts', 'calls', 'max_calls', 'test', 'history')} if g else None

    def create(self, session, objective, req, max_attempts=3):
        old = self.get(session)
        if old and old['state'] not in ('completed', 'cleared'):
            raise ValueError('Đã có Goal. Dùng /goal clear trước khi thay thế.')
        if not isinstance(objective, str) or not 1 <= len(objective.strip()) <= 3500:
            raise ValueError('Goal cần mục tiêu 1–3500 ký tự.')
        if req.get('access_mode') == 'readonly' or not req.get('allow_commands'):
            raise ValueError('Goal cần quyền sửa workspace và chạy test.')
        test = req.get('test')
        if not isinstance(test, list) or not test or not all(isinstance(x, str) and x for x in test):
            raise ValueError('Goal cần lệnh kiểm thử đã xác định.')
        if req.get('team_routes') or req.get('auto_push'):
            raise ValueError('Goal v6.0 chỉ dùng Local; không tự push từng lượt.')
        snap = hashes(Path(req['root']))
        protect = protected_paths(snap)
        if not protect:
            raise ValueError('Cần có bộ kiểm thử/cấu hình kiểm thử gốc để bảo vệ điều kiện nghiệm thu.')
        cap = max(10, min(300, int(req['max_calls'])))
        g = {'id':uuid.uuid4().hex, 'objective':objective.strip(), 'root':req['root'], 'state':'active', 'reason':'Chờ bắt đầu', 'attempts':0, 'max_attempts':max(1, min(5, int(max_attempts))), 'calls':0, 'max_calls':cap, 'test':list(test), 'request':copy.deepcopy(req), 'protected':protect, 'last_snapshot':snap, 'baseline':snap, 'history':[], 'job':None}
        self.rows[session] = g
        self.save()
        return g

    def pause(self, session):
        g = self.get(session)
        if not g or g['state'] not in ('active', 'running'):
            raise ValueError('Không có Goal đang hoạt động.')
        g['state'] = 'paused'
        g['reason'] = 'Người dùng tạm dừng.'
        self.save()

    def resume(self, session, root):
        g = self.get(session)
        if not g or g['state'] != 'paused' or g['root'] != root or g['job']:
            raise ValueError('Chỉ tiếp tục Goal đã tạm dừng tại ranh giới an toàn, đúng workspace.')
        g['state'] = 'active'
        g['reason'] = 'Người dùng tiếp tục.'
        self.save()

    def clear(self, session):
        g = self.get(session)
        if g and g['state'] == 'running':
            raise ValueError('Dừng worker trước khi xóa Goal.')
        self.rows.pop(session, None)
        self.save()

    def reserve(self, session, root, job):
        g = self.get(session)
        if not g or g['state'] != 'active' or root != g['root']:
            return None
        if g['attempts'] >= g['max_attempts'] or g['max_calls']-g['calls']<10:
            g.update(state='budget', reason='Đã hết ngân sách Goal.')
            self.save()
            return None
        if hashes(Path(root)) != g['last_snapshot']:
            g.update(state='blocked', reason='Workspace đã thay đổi ngoài Goal.')
            self.save()
            return None
        req = copy.deepcopy(g['request'])
        req['max_calls'] = g['max_calls']-g['calls']
        req['rounds'] = 1
        prior = g['history'][-1] if g['history'] else None
        req['task'] = 'Persistent user Goal: '+g['objective']+'\nVerification command (do not alter or weaken existing tests/config): '+str(g['test'])+'\nImplement the objective in this workspace; use actual test evidence. Never mark complete from prose alone.'
        if prior:
            req['task'] += '\nPrevious attempt: '+str(prior['test_tail'])[-1000:]+'\nContinue from actual files; do not recreate the project.'
        req.update(goal_id=g['id'], adaptive_harness=True, require_changes=False, auto_push=False, auto_prepare=False, goal_protected=g['protected'])
        g['attempts'] += 1
        g['job'] = str(job)
        g['state'] = 'running'
        g['reason'] = 'Đang thực thi'
        self.save()
        return req

    def finish(self, session, job, report, checkpoint, ok):
        g = self.get(session)
        if not g or g.get('job') != str(job):
            return None
            # Missing receipts or interrupted processes are not safe to auto replay.
        if not ok or not checkpoint or checkpoint.get('pending') or report.get('status') == 'paused':
            g.update(state='interrupted', reason='Tác vụ gián đoạn; kiểm tra checkpoint trước khi tiếp tục.')
            self.save()
            return g
        calls = report.get('calls')
        valid_calls = isinstance(calls, int) and not isinstance(calls, bool) and 0 <= calls <= g['max_calls']-g['calls']
        g['calls'] += calls if valid_calls else g['max_calls']-g['calls']
        current = hashes(Path(g['root']))
        test = report.get('test') or {}
        changed = current != g['last_snapshot']
        g['history'].append({'job':Path(job).name, 'calls':calls, 'status':report.get('status'), 'exit_code':test.get('exit_code'), 'test_tail':str(test.get('output', ''))[-1000:], 'changed':changed})
        was_paused = g['state'] == 'paused'
        g['job'] = None
        protected_ok = all(current.get(p) == h for p, h in g['protected'].items())
        # The official test receipt must correspond to the final file tree and exact command.
        proof = checkpoint.get('official_test_receipt') or {}
        before_test = proof.get('before') or {}
        protected_before_ok = all(before_test.get(p) == h for p, h in g['protected'].items())
        # `before` is the tree immediately before the official test. It may
        # legitimately differ from the final tree because the coder changed
        # implementation files. Only protected tests/config and the final
        # snapshot must match; requiring the whole tree to equal `before` made
        # every successful multi-attempt Goal appear blocked.
        valid = (valid_calls and protected_ok and protected_before_ok and current == checkpoint.get('expected') and report.get('workspace') == g['root'] and report.get('test_argv') == g['test'] and checkpoint.get('done') and proof.get('argv') == g['test'] and proof.get('snapshot') == current and proof.get('exit_code') == test.get('exit_code'))
        if not valid:
            g.update(state='blocked', reason='Không đủ bằng chứng kiểm thử đúng cây mã nguồn hoặc test gốc đã đổi.')
        elif report.get('status') == 'verified' and test.get('exit_code') == 0 and current != g['baseline']:
            g.update(state='completed', reason='Đã đạt lệnh kiểm thử đã chọn và có thay đổi file. Cần review phạm vi chức năng nếu tiêu chí rộng hơn bộ test.')
        elif was_paused:
            g.update(state='paused', reason='Đã dừng tại ranh giới tác vụ.')
        elif not changed:
            g.update(state='blocked', reason='Không có tiến triển mã nguồn mới; không lặp vô hạn.')
        elif g['attempts'] >= g['max_attempts'] or g['max_calls']-g['calls']<10:
            g.update(state='budget', reason='Hết ngân sách, chưa đạt điều kiện.')
        else:
            g.update(state='active', reason='Chưa đạt điều kiện; tiếp tục khi rảnh.')
        g['last_snapshot'] = current
        self.save()
        return g
