"""Host-owned sync target policy. Only the actual user command may override UI choice."""
import re


def validate_mode(mode):
    if mode not in ('branch', 'main', 'auto'):
        raise ValueError('Chế độ đồng bộ không hợp lệ.')
    return mode


def resolve_mode(prompt):
# Conservative: never interpret questions, negations, quotations, or explanatory mentions as authorization.
    p = prompt.strip().casefold()
    if '?' in p:
        return None
        # Permit an explicit action at the beginning or after a sequencing delimiter.
    for clause in re.split(r'[;\n]|\b(?:rồi|sau đó|then)\s+', p):
        clause = re.sub(r'^(?:hãy|vui lòng|please)\s+', '', clause.strip())
        if re.search(r'\b(?:không|đừng|chưa|not|never|avoid|nếu|if)\b', clause):
            continue
        if re.match(r'^(?:ghi đè|push|đẩy|cập nhật|overwrite|replace|update)\s+(?:(?:mã nguồn|code|trực tiếp)\s+)*(?:(?:lên|vào|to|onto)\s+)?(?:nhánh\s+)?main\b', clause):
            return 'main'
        if re.match(r'^(?:lưu|push|đẩy|tạo|save|create)\s+(?:(?:mã nguồn|code|dưới dạng|dạng|lên|vào|to|a|nhánh)\s+)*(?:branch(?:es)?|rẽ nhánh|nhánh riêng|nhánh mới)\b', clause):
            return 'branch'
        if re.match(r'^(?:tự quyết định|ai quyết định|tự chọn|auto choose|decide)\b.*(?:main|branch|nhánh)', clause):
            return 'auto'
    return None


def choose_auto(report, recommendation, remote_main, head_descends, base, remote_default='main'):
    """AI's recommendation is advisory; explicit host checks can only downgrade to branch."""
    changes = report.get('changes', {})
    paths = [p for xs in changes.values() for p in xs]
    risk = any(re.search(r'(^|/)(?:\.github|migrations?|infra|deploy)(/|$)|(?:requirements[^/]*\.txt|package(?:-lock)?\.json|pyproject\.toml|Dockerfile|Cargo\.toml|go\.mod|\.env[^/]*)$', p, re.I) for p in paths)
    tests = report.get('test') or {}
    argv = report.get('test_argv') or []
    # Build-only checks are insufficient for autonomous main updates. Reject obvious no-op commands.
    exe = argv[0].replace('\\', '/').rsplit('/', 1)[-1].lower() if argv else ''
    real_suite = ((exe.startswith(('python', 'py.')) and argv[1:3] in (['-m', 'pytest'], ['-m', 'unittest'])) or (exe in ('npm', 'npm.cmd', 'cargo', 'cargo.exe', 'go', 'go.exe', 'dotnet', 'dotnet.exe') and argv[1:2] == ['test'])) and not any(x in ('-c', '--passWithNoTests', '--pass-with-no-tests') for x in argv)
    if recommendation == 'main' and report.get('status') == 'verified' and tests.get('exit_code') == 0 and real_suite and not risk and not changes.get('deleted') and len(paths) <= 20 and remote_main and head_descends and base == 'main' and remote_default == 'main':
        return 'main'
    return 'branch'
