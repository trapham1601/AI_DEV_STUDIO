"""Host-owned verification. No model, invented commands, repairs, or Git push."""
import json
import os
import re
import time
from pathlib import Path
from orchestrator import Workspace, files, hashes, diff, safe
from auto_test import detect
from checkpoint import atomic_json

# Conservative command routing: explicit verification, not requests to explain or repair.
def verification_intent(text):
    s = text.strip().casefold()
    if s in ('/verify', '/build', '/test'):
        return {'/verify':'both', '/build':'build', '/test':'test'}[s]
    if s.endswith('?') or re.search(r'\b(?:không|đừng|chưa|sửa|nâng cấp|triển khai|viết|tạo|fix|implement|modify|write|install)\b', s):
        return None
    s = re.sub(r'^(?:(?:hãy|vui lòng|tự|please|bạn hãy|tôi muốn bạn|thử nghiệm|thử|chạy|thực hiện)\s+)+', '', s)
    if not re.match(r'^(?:build|test|kiểm thử|biên dịch)\b', s):
        return None
    b = bool(re.search(r'\b(?:build|biên dịch)\b', s))
    t = bool(re.search(r'\b(?:test|kiểm thử)\b', s))
    return 'both' if b and t else 'build' if b else 'test'


def verification_status(text):
    s = text.strip().casefold()
    if s == '/verify status':
        return True
    return bool(re.search(r'\b(?:build|test|kiểm thử|biên dịch)\b', s) and re.search(r'\b(?:chưa|xong chưa|kết quả|trạng thái|đến đâu|status|passed|yet)\b', s) and not re.match(r'^(?:hãy|vui lòng|chạy|tự|sửa|triển khai|không|đừng)\b', s) and len(s)<150)


def discover(root, mode, explicit=None):
    """Only use actual manifests or known test entry points. No inferred board."""
    root = Path(root)
    paths = list(files(root))
    specs = []
    blockers = []
    want_build = mode in ('both', 'build')
    want_test = mode in ('both', 'test')

    def add(kind, folder, argv):
        item = {'kind':kind, 'cwd':folder.relative_to(root).as_posix(), 'argv':argv}
        if item not in specs:
            specs.append(item)
    manifests = {'package.json', 'Cargo.toml', 'go.mod', 'platformio.ini', 'pytest.ini', 'pyproject.toml'}
    dirs = {root}|{p.parent for p in paths if p.name in manifests or p.suffix == '.sln'}
    # Include Python test suites in subprojects without a packaging manifest.
    dirs |= {p.parent.parent if p.parent.name == 'tests' else p.parent for p in paths if p.name.startswith('test_') and p.suffix == '.py'}
    # Scope limit is explicit, never silently pretend all projects were covered.
    if len(dirs)>24:
        blockers.append('Quá 24 thư mục dự án; cần chọn phạm vi nhỏ hơn.')
        return [], blockers
    npm = 'npm.cmd' if os.name == 'nt' else 'npm'
    for d in sorted(dirs):
        names = {p.name for p in paths if p.parent == d}
        rel = d.relative_to(root).as_posix()
        if 'package.json' in names:
            try:
                scripts = json.loads(safe(root, (d/'package.json').relative_to(root).as_posix()).read_text(encoding='utf-8')).get('scripts', {})
            except (OSError, ValueError):
                blockers.append(rel+': package.json không hợp lệ')
                scripts = {}
            if not isinstance(scripts, dict):
                blockers.append(rel+': scripts không hợp lệ')
                scripts = {}
            if want_build and isinstance(scripts.get('build'), str) and scripts['build'].strip():
                add('build', d, [npm, 'run', 'build'])
        if want_build:
            if 'Cargo.toml' in names:
                add('build', d, ['cargo', 'build'])
            if 'go.mod' in names:
                add('build', d, ['go', 'build', './...'])
            if 'platformio.ini' in names:
                add('build', d, ['pio', 'run'])
            if any(x.endswith('.sln') for x in names):
                add('build', d, ['dotnet', 'build'])
        if want_test and not explicit:
            argv = detect(d)
            # PlatformIO build is not a test. Only run tests if a suite is present.
            if argv == ['pio', 'run']:
                argv = ['pio', 'test'] if any(p.is_relative_to(d/'test') for p in paths) else None
            if argv:
                add('test', d, argv)
    if want_test and explicit:
        add('test', root, explicit)
        # Arduino sketches must not be assigned a fabricated FQBN. PlatformIO coverage is local to its project.
    sketches = [p for p in paths if p.suffix.lower() == '.ino' and not any(p.is_relative_to(d) and (d/'platformio.ini').is_file() for d in dirs)]
    if want_build and sketches:
        for p in sketches:
        # A sketch with an explicitly configured default profile can be compiled by Arduino CLI.
            config = p.parent/'sketch.yaml'
            if config in paths and re.search(r'^default_profile:\s*\S+', config.read_text(encoding='utf-8', errors='replace'), re.M):
                add('build', p.parent, ['arduino-cli', 'compile', '.'])
            else:
                blockers.append(p.relative_to(root).as_posix()+': chưa xác định board/FQBN hoặc default_profile trong sketch.yaml; không tự chọn board.')
    if want_build and not any(s['kind'] == 'build' for s in specs):
        blockers.append('Chưa phát hiện cấu hình build có thể chạy; không tạo dự án mẫu.')
    if want_test and not any(s['kind'] == 'test' for s in specs):
        blockers.append('Chưa phát hiện bộ test tự động; chưa thể xác nhận kiểm thử.')
    if want_build and any(p.suffix in ('.py', '.pyw') for p in paths):
        specs.insert(0, {'kind':'syntax', 'cwd':'.', 'argv':[]})
    return specs, blockers


def execute(root, home, mode, allow, emit, explicit=None, timeout=180):
    root = Path(root).resolve()
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    if not allow:
        raise PermissionError('Chưa cấp quyền Terminal.')
    if mode not in ('build', 'test', 'both'):
        raise ValueError('Chế độ build/test không hợp lệ.')
    before = hashes(root)
    specs, blockers = discover(root, mode, explicit)
    receipts = []
    data = {'workspace':str(root), 'verification_mode':mode, 'status':'incomplete', 'checks':receipts, 'blockers':blockers, 'changes':{}, 'sync':None, 'calls':0, 'stages':[], 'test':None, 'test_argv':None}
    path = home/'report.json'
    atomic_json(path, data)
    deadline = time.monotonic()+600
    for spec in specs:
        left = deadline-time.monotonic()
        if left <= 0:
            blockers.append('Hết ngân sách 10 phút; còn lệnh chưa chạy.')
            break
        r = {**spec, 'status':'running', 'exit_code':None}
        receipts.append(r)
        atomic_json(path, data)
        emit('stage', role='tester')
        emit('review_progress', role='tester', text='Đang '+spec['kind']+' tại '+spec['cwd']+': '+json.dumps(spec['argv'], ensure_ascii=False))
        try:
            cwd = safe(root, spec['cwd'])
            if spec['kind'] == 'syntax':
                checked = 0
                errors = []
                for f in files(root):
                    if f.suffix not in ('.py', '.pyw'):
                        continue
                    if time.monotonic() >= deadline:
                        errors.append('Hết thời gian kiểm tra cú pháp.')
                        break
                    try:
                        if f.stat().st_size>2_000_000:
                            raise ValueError('Tệp quá lớn cho kiểm tra cú pháp.')
                        compile(f.read_bytes(), f.relative_to(root).as_posix(), 'exec')
                        checked += 1
                    except (OSError, SyntaxError, ValueError) as exc:
                        errors.append(f.relative_to(root).as_posix()+': '+str(exc))
                result = {'exit_code':1 if errors or not checked else 0, 'output':f'Python syntax: {checked} tệp đã biên dịch cú pháp; không chạy chương trình.\n'+'\n'.join(errors)}
                emit('terminal_output', argv=['Python compile() — static check'], text=result['output'], exit_code=result['exit_code'])
            else:
                result = Workspace(cwd, True, min(timeout, left), stream=emit).command(spec['argv'])
            r.update(result)
            output = result.get('output', '')
            code = result.get('exit_code')
            r['status'] = 'passed' if code == 0 else 'timeout' if code is None else 'failed'
            if spec['kind'] == 'test' and (re.search(r'Ran\s+0\s+tests|no tests? (?:ran|found|collected|discovered)|collected\s+0\s+items|No tests found|no test files', output, re.I) or any(str(x).casefold() == '--passwithnotests' for x in spec['argv'])):
                r['status'] = 'no_tests'
                r['exit_code'] = 1
        except (OSError, ValueError, RuntimeError) as e:
            r.update(status='blocked', error=str(e))
        atomic_json(path, data)
    data['changes'] = diff(before, hashes(root))
    data['status'] = 'verified' if receipts and len(receipts) == len(specs) and not blockers and all(r['status'] == 'passed' for r in receipts) else 'incomplete'
    tests = [r for r in receipts if r['kind'] == 'test']
    data['test'] = tests[-1] if tests else None
    data['test_argv'] = tests[-1]['argv'] if tests else None
    atomic_json(path, data)
    return data


def render(data):
    parts = ['**Kết quả build/test thực tế — '+('đạt các lệnh đã yêu cầu' if data.get('status') == 'verified' else 'chưa hoàn thành')+'**', '- Workspace: `'+str(data.get('workspace', '?'))+'`', '- Lượt gọi AI: 0. Báo cáo do engine tạo từ kết quả lệnh, không phải model.']
    labels = {'passed':'exit 0', 'failed':'lỗi', 'timeout':'hết thời gian', 'blocked':'không chạy được', 'no_tests':'không phát hiện test', 'running':'chưa xác nhận kết quả'}
    for r in data.get('checks', []):
        parts.append('- '+r['kind']+' · `'+r['cwd']+'` · `'+(json.dumps(r['argv'], ensure_ascii=False) if r['argv'] else 'Python compile() — kiểm tra cú pháp tĩnh')+'` — '+labels.get(r['status'], r['status'])+(' (exit '+str(r['exit_code'])+')' if r.get('exit_code') is not None else ''))
        if r.get('error'):
            parts.append('  - '+str(r['error'])[:500])
    if not data.get('checks'):
        parts.append('- Không có lệnh nào đã chạy.')
    for b in data.get('blockers', []):
        parts.append('- Trở ngại: '+b)
    parts.append('- Tệp thay đổi: '+str(sum(len(v) for v in data.get('changes', {}).values()))+' (gồm tệp được build/test tạo ra, nếu có).')
    parts.append('- Không tự sửa code, cài phụ thuộc, nạp firmware hay push GitHub. Xem Terminal để đọc đầu ra thật. Exit 0 chỉ xác nhận lệnh đã chạy thành công, không chứng minh thiết bị IoT hoạt động.')
    return '\n'.join(parts)
