"""Git actions are host-controlled; never passed to an AI tool as credentials."""
import os
import re
import shutil
import subprocess
import uuid
import datetime
from pathlib import Path
from orchestrator import excluded, is_link, copy_project

GITHUB = re.compile(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?/?\Z', re.I)


def github_url(s):
    if not GITHUB.fullmatch(s):
        raise ValueError('Chỉ hỗ trợ URL HTTPS GitHub không chứa token.')
    return s.rstrip('/')


def git(root, *args, timeout=180):
    if not shutil.which('git'):
        raise RuntimeError('Cài Git for Windows trước.')
    env = os.environ.copy()
    env['GIT_TERMINAL_PROMPT'] = '0'
    env['GIT_LFS_SKIP_SMUDGE'] = '1'
    for k in list(env):
        if k.startswith(('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_', 'GIT_CONFIG_VALUE_')):
            env.pop(k)
    r = subprocess.run(['git', '-c', 'core.hooksPath='+os.devnull, '-c', 'core.fsmonitor=false', *args], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if r.returncode:
        raise RuntimeError(r.stderr.decode('utf-8', 'replace')[-6000:] or 'Git error '+str(r.returncode))
    return r.stdout.decode('utf-8', 'replace')


def branch_name():
    return 'ai/studio-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]


def prepare(source, dest):
    dest = Path(dest).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise ValueError('Workspace đã tồn tại')
    remote = None
    base = None
    if source.startswith('https://'):
        remote = github_url(source)
        git(dest.parent, 'clone', '--no-recurse-submodules', '--', remote, str(dest), timeout=600)
    else:
        src = Path(source).expanduser().resolve()
        if not src.is_dir() or dest.is_relative_to(src) or src.is_relative_to(dest):
            raise ValueError('Thư mục nguồn/workspace không hợp lệ')
        if (src/'.git').exists():
            if git(src, 'status', '--porcelain'):
                raise ValueError('Repository nguồn có thay đổi chưa commit; hãy commit hoặc stash trước.')
            base = git(src, 'branch', '--show-current').strip()
            if not base:
                raise ValueError('Repository nguồn đang detached HEAD.')
            try:
                remote = github_url(git(src, 'remote', 'get-url', 'origin').strip())
            except (ValueError, RuntimeError):
                remote = None
            git(dest.parent, 'clone', '--no-local', '--no-recurse-submodules', '--branch', base, '--', str(src), str(dest), timeout=600)
            if remote:
                git(dest, 'remote', 'set-url', 'origin', remote)
            else:
                git(dest, 'remote', 'remove', 'origin')
        else:
            copy_project(src, dest)
            return {'branch':None, 'base':None, 'remote':None}
    base = base or git(dest, 'branch', '--show-current').strip()
    branch = branch_name()
    git(dest, 'switch', '-c', branch)
    # Ignore generated local files without modifying the project's tracked .gitignore.
    with (dest/'.git/info/exclude').open('a', encoding='utf-8') as f:
        f.write('\n__pycache__/\n.venv/\nvenv/\nnode_modules/\n.pytest_cache/\n.env*\n*.pem\n*.key\n')
    return {'branch':branch, 'base':base, 'remote':remote, 'start_commit':git(dest, 'rev-parse', 'HEAD').strip()}


def assert_branch(root, meta):
    if not meta.get('branch') or not meta['branch'].startswith('ai/studio-'):
        raise ValueError('Workspace không có nhánh AI quản lý.')
    if git(root, 'branch', '--show-current').strip() != meta['branch']:
        raise ValueError('Nhánh hiện tại khác nhánh AI.')


def changed_paths(root):
    return sorted(set(filter(None, (git(root, 'diff', '--name-only', '--no-renames', '-z', 'HEAD', '--')+git(root, 'ls-files', '--others', '--exclude-standard', '-z')).split('\0'))))


def review(root):
    return git(root, 'status', '--short')+'\n'+git(root, 'diff', '--stat', 'HEAD', '--')+'\n'+git(root, 'diff', 'HEAD', '--')[:100000]+'\nUntracked / changed paths:\n'+'\n'.join(changed_paths(root))


def validate_changes(root, paths):
    for rel in paths:
        p = Path(rel)
        q = root/p
        if p.is_absolute() or '..' in p.parts or any(excluded(x) for x in p.parts):
            raise ValueError('Từ chối đồng bộ đường dẫn nhạy cảm: '+rel)
        if any(is_link(a) for a in [q, *[a for a in q.parents if a != root and a.is_relative_to(root)]]):
            raise ValueError('Từ chối symlink: '+rel)
        if not q.exists():
            continue
        if not q.is_file() or q.stat().st_size>50*1024*1024:
            raise ValueError('File không hợp lệ hoặc >50 MB: '+rel)
        if q.stat().st_size<2_000_000:
            data = q.read_bytes()
            if re.search(rb'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}', data):
                raise ValueError('Có dấu hiệu khóa bí mật: '+rel)


def commit(root, meta, message):
    assert_branch(root, meta)
    paths = changed_paths(root)
    if not paths:
        return 'Không có thay đổi cần commit.'
    validate_changes(root, paths)
    if git(root, 'diff', '--cached', '--name-only'):
        raise ValueError('Index đã được stage trước; hãy kiểm tra thủ công.')
    try:
        for p in paths:
            git(root, '--literal-pathspecs', 'add', '-A', '--', p)
        return git(root, 'commit', '-m', message[:200] or 'AI Dev Studio update')
    except Exception:
        git(root, 'reset', '--mixed', 'HEAD')
        raise


def push(root, meta):
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if git(root, 'remote', 'get-url', '--push', 'origin').strip() != remote:
        raise ValueError('Remote push không khớp cấu hình đã xác nhận.')
    if git(root, 'status', '--porcelain'):
        raise ValueError('Còn file chưa commit.')
    if meta.get('start_commit'):
        git(root, 'merge-base', '--is-ancestor', meta['start_commit'], 'HEAD')
        paths = list(filter(None, git(root, 'diff', '--name-only', '--no-renames', '-z', meta['start_commit'], 'HEAD', '--').split('\0')))
        validate_changes(root, paths)
    return git(root, 'push', '--set-upstream', 'origin', 'HEAD:refs/heads/'+meta['branch'], timeout=600) or 'Push thành công.'


def remote_head(root, branch):
    ref = 'refs/heads/'+branch
    raw = git(root, 'ls-remote', '--heads', 'origin', ref, timeout=25)
    rows = [line.split() for line in raw.splitlines() if line.strip()]
    matches = [row[0] for row in rows if len(row) == 2 and row[1] == ref]
    if not matches:
        return None
    if len(matches) != 1 or not re.fullmatch(r'[0-9a-f]{40,64}', matches[0]):
        raise RuntimeError('SHA remote không hợp lệ.')
    return matches[0]


def verified_branch_push(root, meta, mode='branch'):
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if git(root, 'remote', 'get-url', '--push', 'origin').strip() != remote or git(root, 'remote', 'get-url', 'origin').strip() != remote:
        raise ValueError('Remote đọc và ghi không khớp.')
    branch = meta['branch']
    head = git(root, 'rev-parse', 'HEAD').strip()
    previous = remote_head(root, branch)
    out = push(root, meta)
    if remote_head(root, branch) != head:
        raise RuntimeError('Push chưa được xác minh: SHA trên nhánh remote khác HEAD.')
    return {'target':branch, 'backup':None, 'commit':head, 'local_commit':head, 'previous':previous, 'remote_verified':True, 'ref_changed':previous != head, 'mode':mode, 'output':out}


def live_sync_status(root, meta):
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if git(root, 'remote', 'get-url', 'origin').strip() != remote or git(root, 'remote', 'get-url', '--push', 'origin').strip() != remote:
        raise ValueError('Remote không khớp cấu hình đã xác nhận.')
    branch = meta['branch']
    head = git(root, 'rev-parse', 'HEAD').strip()
    dirty = bool(git(root, 'status', '--porcelain').strip())
    branch_sha = remote_head(root, branch)
    main_sha = remote_head(root, 'main')
    return {'remote':remote, 'branch':branch, 'head':head, 'branch_sha':branch_sha, 'main_sha':main_sha, 'dirty':dirty}


def status_text(info, receipt=None, lang='vi'):
    receipt = receipt or {}
    head = info['head']
    b = info['branch_sha']
    m = info['main_sha']
    dirty = info['dirty']
    main_matches = m == head or bool(m and receipt.get('remote_verified') and receipt.get('target') == 'main' and receipt.get('commit') == m and receipt.get('local_commit') == head)
    published = b == head or main_matches
    if lang == 'vi':
        title = 'Còn thay đổi cục bộ chưa commit/push.' if dirty else 'HEAD cục bộ khớp với phiên bản đã xác minh trên remote.' if published else 'HEAD cục bộ chưa được xác nhận trên nhánh remote hoặc main.'
        lines = [title, 'Workspace HEAD: '+head, info['branch']+': '+(b or 'Chưa tồn tại'), 'main: '+(m or 'Chưa tồn tại')]
        if b and b == m:
            lines.append('Nhánh AI và main cùng commit; không có commit mới trên nhánh AI so với main.')
        lines.append('Đối chiếu SHA tại thời điểm kiểm tra; không tự chứng minh từng bước yêu cầu đã được triển khai.')
    else:
        title = 'Uncommitted local changes; not fully synced.' if dirty else 'Local HEAD matches a confirmed remote revision.' if published else 'Local HEAD is not confirmed on either remote target.'
        lines = [title, 'Workspace HEAD: '+head, info['branch']+': '+(b or 'Not present'), 'main: '+(m or 'Not present')]
        if b and b == m:
            lines.append('AI branch and main point to the same commit.')
        lines.append('SHA verification is not proof that every requested step was implemented.')
    return '\n'.join(lines)


def pull(root, meta):
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if git(root, 'remote', 'get-url', 'origin').strip() != remote:
        raise ValueError('Remote không khớp.')
    if git(root, 'status', '--porcelain'):
        raise ValueError('Commit thay đổi trước khi pull.')
    return git(root, 'pull', '--ff-only', 'origin', meta['branch'], timeout=600)


def pr(root, meta, title):
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if not shutil.which('gh'):
        raise RuntimeError('Cài GitHub CLI và chạy gh auth login.')
    r = subprocess.run(['gh', 'pr', 'create', '--repo', remote.removesuffix('.git'), '--base', meta['base'], '--head', meta['branch'], '--title', title[:200] or 'AI Dev Studio update', '--body', 'Changes generated with local AI. Please review before merge.'], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    if r.returncode:
        raise RuntimeError(r.stderr.decode('utf-8', 'replace'))
    return r.stdout.decode('utf-8', 'replace')


def connect_new(root, remote):
    """Explicit user operation: attach an existing EMPTY GitHub repo, never force push."""
    remote = github_url(remote)
    root = Path(root).resolve()
    if (root/'.git').exists():
        raise ValueError('Workspace đã có Git. Không thay đổi remote hiện tại.')
    if git(root, 'ls-remote', remote, timeout=60).strip():
        raise ValueError('Repository GitHub phải trống. Nếu có mã nguồn, hãy dùng Clone.')
        # Require a real configured Git identity, rather than inventing an author.
    git(root, 'var', 'GIT_AUTHOR_IDENT')
    try:
        git(root, 'init', '-b', 'main')
        git(root, 'commit', '--allow-empty', '-m', 'Initialize AI Dev Studio workspace')
        git(root, 'remote', 'add', 'origin', remote)
        branch = branch_name()
        git(root, 'switch', '-c', branch)
        with (root/'.git/info/exclude').open('a', encoding='utf-8') as f:
            f.write('\n__pycache__/\n.venv/\nvenv/\nnode_modules/\n.pytest_cache/\n.env*\n*.pem\n*.key\n')
        return {'branch':branch, 'base':'main', 'remote':remote, 'start_commit':git(root, 'rev-parse', 'HEAD').strip()}
    except Exception:
    # A newly initialized repo contains only our empty commit. No working files or remote were changed.
        if (root/'.git').is_dir() and not is_link(root/'.git'):
            shutil.rmtree(root/'.git', ignore_errors=True)
        raise


def auto_prepare(root, meta, record=lambda m:None):
    """Called only after opt-in Auto Push and passing actual tests. Never publish publicly."""
    root = Path(root).resolve()
    meta = dict(meta or {})
    if meta.get('remote'):
        assert_branch(root, meta)
        github_url(meta['remote'])
        if git(root, 'remote', 'get-url', '--push', 'origin').strip() != meta['remote']:
            raise ValueError('Remote không khớp.')
        if shutil.which('gh'):
            subprocess.run(['gh', 'auth', 'setup-git', '--hostname', 'github.com'], cwd=root, capture_output=True, timeout=30)
        try:
            git(root, 'var', 'GIT_AUTHOR_IDENT')
            return meta
        except RuntimeError:
            pass
    if not shutil.which('gh'):
        raise RuntimeError('Cài GitHub CLI trước để tự tạo repository riêng tư.')
    import json

    def gh(*args):
        r = subprocess.run(['gh', *args], cwd=root, capture_output=True, encoding='utf-8', errors='replace', timeout=90, env={**os.environ, 'GH_PROMPT_DISABLED':'1', 'GIT_TERMINAL_PROMPT':'0'})
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[-2000:] or 'GitHub CLI failed')
        return r.stdout.strip()
    user = json.loads(gh('api', '--hostname', 'github.com', 'user'))
    login = user.get('login', '')
    if not re.fullmatch(r'[A-Za-z0-9-]+', login):
        raise ValueError('Không xác minh được tài khoản GitHub.')
    gh('auth', 'setup-git', '--hostname', 'github.com')
    if meta.get('remote'):
        uid = user.get('id')
        if not isinstance(uid, int):
            raise ValueError('Không xác minh được Git identity.')
        git(root, 'config', '--local', 'user.name', login)
        git(root, 'config', '--local', 'user.email',f'{uid}+{login}@users.noreply.github.com')
        return meta
    if meta.get('worktree_source'):
        raise ValueError('Worktree dùng chung cấu hình Git với dự án gốc. Hãy kết nối remote trên dự án gốc hoặc tạo clone riêng trước khi Auto Push.')
        # Check existing remotes; never replace or redirect them silently.
    if (root/'.git').exists():
        if git(root, 'remote').strip():
            raise ValueError('Có remote chưa xác minh; không tự thay đổi đích đồng bộ.')
        assert_branch(root, meta)
    else:
        git(root, 'init', '-b', 'main')
        try:
            git(root, 'var', 'GIT_AUTHOR_IDENT')
        except RuntimeError:
            git(root, 'config', '--local', 'user.name', login)
            uid = user.get('id')
            if not isinstance(uid, int):
                raise ValueError('Không xác minh được Git identity.')
            git(root, 'config', '--local', 'user.email',f'{uid}+{login}@users.noreply.github.com')
        git(root, 'commit', '--allow-empty', '-m', 'Initialize AI Dev Studio workspace')
        branch = branch_name()
        git(root, 'switch', '-c', branch)
        meta = {'branch':branch, 'base':'main', 'remote':None, 'start_commit':git(root, 'rev-parse', 'HEAD').strip()}
    record(dict(meta))
    with (root/'.git/info/exclude').open('a', encoding='utf-8') as f:
        f.write('\n__pycache__/\n.venv/\nvenv/\nnode_modules/\n.pytest_cache/\n.env*\n*.pem\n*.key\n')
    validate_changes(root, changed_paths(root))
    # Name includes managed workspace UUID, so accidental collisions are unlikely. Refuse existing name.
    repo = re.sub(r'[^A-Za-z0-9_.-]', '-', root.name)[:80].strip('.-')+'-ai'
    remote = github_url(f'https://github.com/{login}/{repo}')
    gh('repo', 'create',f'{login}/{repo}', '--private')
    info = json.loads(gh('repo', 'view',f'{login}/{repo}', '--json', 'url,isPrivate'))
    if not info.get('isPrivate') or github_url(info.get('url', '')) != remote:
        raise ValueError('Repository riêng tư chưa được xác minh; không push.')
    git(root, 'remote', 'add', 'origin', remote)
    meta['remote'] = remote
    return meta


def sync_verified(root, meta, mode, report, recommendation=None):
    """Publish only a committed, tested snapshot. Main replacement preserves previous history.

    Main and backup are sent in one atomic transaction. Exact leases prevent races.
    Auto may choose main only for a low-risk fast-forward and an affirmative verifier recommendation.
    """
    from sync_policy import validate_mode, choose_auto
    mode = validate_mode(mode)
    root = Path(root).resolve()
    if report.get('status') != 'verified' or (report.get('test') or {}).get('exit_code') != 0:
        raise ValueError('Chưa có kiểm thử đạt.')
    assert_branch(root, meta)
    remote = github_url(meta.get('remote') or '')
    if git(root, 'remote', 'get-url', '--push', 'origin').strip() != remote or git(root, 'remote', 'get-url', 'origin').strip() != remote:
        raise ValueError('Remote không khớp.')
    if git(root, 'status', '--porcelain'):
        raise ValueError('Còn thay đổi chưa commit.')
    head = git(root, 'rev-parse', 'HEAD').strip()
    if mode == 'branch':
        return verified_branch_push(root, meta, mode)
    raw = git(root, 'ls-remote', '--heads', 'origin', 'refs/heads/main', timeout=60).strip()
    old = raw.split()[0] if raw else ''
    if old and not re.fullmatch(r'[0-9a-f]{40,64}', old):
        raise ValueError('Không xác minh được main.')
    if old:
        git(root, 'fetch', '--no-tags', 'origin', 'refs/heads/main', timeout=600)
        if git(root, 'rev-parse', 'FETCH_HEAD').strip() != old:
            raise RuntimeError('Main vừa thay đổi; dừng đồng bộ.')
    descends = False
    if old:
        try:
            git(root, 'merge-base', '--is-ancestor', old, head)
            descends = True
        except RuntimeError:
            pass
    if mode == 'auto':
        default = git(root, 'ls-remote', '--symref', 'origin', 'HEAD', timeout=60)
        actual = set(filter(None, git(root, 'diff', '--name-only', '--no-renames', '-z', old, head, '--').split('\0'))) if old else set()
        reported = {p for xs in report.get('changes', {}).values() for p in xs}
        # The verifier assessed this task, not earlier unmerged changes. Never auto-merge an unreviewed cumulative diff.
        if not actual.issubset(reported):
            recommendation = 'branch'
        chosen = choose_auto(report, recommendation, old, descends, meta.get('base'), 'main' if 'ref: refs/heads/main\tHEAD' in default else 'other')
        if chosen == 'branch':
            return {**verified_branch_push(root, meta, mode), 'recommendation':recommendation}
            # Validate every path changed against the actual remote target, not only the current task.
    paths = list(filter(None, (git(root, 'diff', '--name-only', '--no-renames', '-z', old, head, '--') if old else git(root, 'ls-tree', '-r', '--name-only', '-z', head)).split('\0')))
    validate_changes(root, paths)
    candidate = head
    if old and not descends:
    # A new merge commit preserves both histories while selecting exactly the tested tree.
        tree = git(root, 'rev-parse', head+'^{tree}').strip()
        candidate = git(root, 'commit-tree', tree, '-p', old, '-p', head, '-m', 'AI Dev Studio: replace main with verified workspace snapshot').strip()
    if old:
        git(root, 'merge-base', '--is-ancestor', old, candidate)
    backup = 'ai/backup-main-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8] if old and old != candidate else None
    args = ['push', '--atomic', '--force-with-lease=refs/heads/main:'+old]
    if backup:
        args += ['--force-with-lease=refs/heads/'+backup+':']
    args += ['origin', candidate+':refs/heads/main']
    if backup:
        args += [old+':refs/heads/'+backup]
    try:
        out = git(root, *args, timeout=600)
    except RuntimeError as exc:
        if mode != 'auto':
            raise
        main_now = git(root, 'ls-remote', '--heads', 'origin', 'refs/heads/main', timeout=60).strip().split()
        backup_now = git(root, 'ls-remote', '--heads', 'origin', 'refs/heads/'+backup, timeout=60).strip() if backup else ''
        if (main_now[0] if main_now else '') != old or backup_now:
            raise RuntimeError('Không xác định được trạng thái main sau lỗi push; cần kiểm tra GitHub.') from exc
        return {**verified_branch_push(root, meta, mode), 'recommendation':recommendation, 'fallback':'Main bị từ chối; đã chuyển sang nhánh riêng.'}
        # Confirm remote state, not only process exit status.
    actual = git(root, 'ls-remote', '--heads', 'origin', 'refs/heads/main', timeout=60).strip().split()
    if not actual or actual[0] != candidate:
        raise RuntimeError('Push chưa được xác minh hoặc main đã thay đổi sau push.')
    if backup:
        actual_backup = git(root, 'ls-remote', '--heads', 'origin', 'refs/heads/'+backup, timeout=60).strip().split()
        if not actual_backup or actual_backup[0] != old:
            raise RuntimeError('Chưa xác minh được nhánh sao lưu.')
    return {'target':'main', 'backup':backup, 'commit':candidate, 'local_commit':head, 'remote_verified':True, 'ref_changed':candidate != old, 'previous':old or None, 'output':out or 'Push main thành công.', 'mode':mode, 'recommendation':recommendation}


def create_worktree(root, dest, meta):
    """Create a new managed branch from committed HEAD; never alter source files."""
    root = Path(root).resolve()
    dest = Path(dest).resolve()
    if dest.exists() or dest.parent != root.parent:
        raise ValueError('Worktree phải là workspace mới cùng thư mục quản lý.')
    assert_branch(root, meta)
    head = git(root, 'rev-parse', 'HEAD').strip()
    branch = branch_name()
    git(root, 'worktree', 'add', '-b', branch, str(dest), head, timeout=120)
    return {'branch':branch, 'base':meta.get('base'), 'remote':meta.get('remote'), 'start_commit':head, 'worktree_source':str(root)}
