"""Review/revert one unstaged text hunk with an exact snapshot token.
No staged changes, renames, binary files or untracked files are modified.
"""
import hashlib
import os
import re
import subprocess
from pathlib import Path
from orchestrator import safe
from gitops import git


def clean_index(root):
    if git(root, 'diff', '--cached', '--name-only', '-z', '--'):
        raise ValueError('Có thay đổi đã stage. Không hoàn tác hunk cho đến khi kiểm tra index.')


def hunks(root, path):
    root = Path(root).resolve()
    q = safe(root, path)
    if not q.is_file() or q.stat().st_size>1_000_000:
        raise ValueError('Chỉ hỗ trợ file văn bản đang tồn tại ≤1 MB.')
    q.read_bytes().decode('utf-8')  # no binary or invalid UTF-8
    clean_index(root)
    raw = git(root, '--literal-pathspecs', 'diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--no-color', '--src-prefix=a/', '--dst-prefix=b/', '--unified=3', '--', path)
    if not raw:
        return []
    lines = raw.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if re.match(r'^@@ -\d', line)]
    if not starts or any(line.startswith(('new file mode', 'deleted file mode', 'old mode', 'new mode', 'Binary files', 'GIT binary patch')) for line in lines[:starts[0]]):
        raise ValueError('Loại thay đổi này chưa hỗ trợ hoàn tác từng hunk.')
    header = ''.join(lines[:starts[0]])
    snapshot = hashlib.sha256(raw.encode('utf-8')+q.read_bytes()).hexdigest()
    result = []
    for i, start in enumerate(starts):
        body = ''.join(lines[start:starts[i+1] if i+1<len(starts) else len(lines)])
        patch = header+body
        result.append({'id':hashlib.sha256((snapshot+'\n'+patch).encode('utf-8')).hexdigest(), 'path':path, 'header':lines[start].strip(), 'text':body, 'patch':patch})
    return result


def public_hunks(root):
    clean_index(root)
    paths = list(filter(None, git(root, 'diff', '--name-only', '--no-renames', '-z', '--').split('\0')))
    output = []
    skipped = []
    total = 0
    for path in paths[:100]:
        try:
            for h in hunks(root, path):
                total += len(h['text'])
                if len(output) >= 200 or total>300000:
                    return {'hunks':output, 'skipped':skipped, 'partial':True}
                output.append({k:v for k, v in h.items() if k != 'patch'})
        except (ValueError, RuntimeError, OSError) as exc:
            skipped.append({'path':path, 'reason':str(exc)[:220]})
    return {'hunks':output, 'skipped':skipped, 'partial':len(paths)>100}


def revert_hunk(root, path, hunk_id):
    root = Path(root).resolve()
    h = next((x for x in hunks(root, path) if x['id'] == hunk_id), None)
    if h is None:
        raise ValueError('Diff đã thay đổi. Mở lại review trước khi hoàn tác.')
        # Git checks context and refuses if the patch no longer applies. Never touch index.
    env = {k:v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env['GIT_TERMINAL_PROMPT'] = '0'
    for check in (True, False):
        args = ['git', '-c', 'core.hooksPath='+os.devnull, '-c', 'core.fsmonitor=false', 'apply', '--reverse', '--whitespace=nowarn']+(['--check'] if check else [])+['-']
        cp = subprocess.run(args, input=h['patch'].encode('utf-8'), cwd=root, env=env, capture_output=True, timeout=30)
        if cp.returncode:
            raise RuntimeError(cp.stderr.decode('utf-8', 'replace')[:1500] or 'Không áp dụng được patch.')
    return {'path':path, 'reverted':hunk_id, 'notice':'Hoàn tác đúng hunk đã chọn; chưa commit hoặc push. Cần kiểm thử lại.'}
