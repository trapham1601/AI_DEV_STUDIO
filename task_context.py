"""Resolve numbered follow-ups against user-visible plans and actual job receipts.
No dependency on Codex or a remote model for this state management.
"""
import re

STEP = re.compile(r'^\s*(?:(?:hãy|vui lòng|tiếp tục|thực hiện|triển khai|làm|continue|implement)\s+)?(?:bước|step|giai đoạn|phase)\s*(\d{1,3})\s*(.*?)\s*[.!?]*$', re.I)
HEADING = re.compile(r'^\s*(?:#{1,6}\s*)?(?:[-*]\s+)?(?:\*\*|__)?(?:bước|step|giai đoạn|phase)\s*(\d{1,3})\s*(?:\*\*|__)?\s*[:.\-–—)]\s*(.+)$', re.I)


def numbered_request(text):
    m = STEP.fullmatch(text.strip())
    if not m:
        return None
    tail = m[2].strip().rstrip('?.!').strip().casefold()
    if tail in ('đâu', 'đến đâu', 'xong chưa', 'đã xong chưa', 'thế nào', 'sao rồi', 'status', 'where', 'done yet', ''):
        return int(m[1]), 'status' if tail or text.rstrip().endswith('?') else 'execute'
    return None


def find_step(messages, root, number):
# Prefer a complete numbered plan, but allow an explicit single step title in a prior reply.
    fallback = None
    for msg in reversed(messages):
        if msg.get('workspace_root', root) != root:
            break
        if msg.get('role') in ('system',) or msg.get('kind') == 'execution_receipt':
            continue
        text = msg.get('text', '')
        lines = text.splitlines()
        headings = []
        fenced = False
        for i, line in enumerate(lines):
            if line.lstrip().startswith('```'):
                fenced = not fenced
                continue
            if fenced:
                continue
            match = HEADING.match(line)
            if match:
                headings.append((i, int(match[1]), match[2].strip('*_ ')))
        for pos, (i, n, title) in enumerate(headings):
            if n != number:
                continue
            end = headings[pos+1][0] if pos+1<len(headings) else len(lines)
            body = '\n'.join(lines[i+1:end]).strip()
            result = {'number':n, 'title':title[:300], 'body':body[:3500], 'message_id':msg.get('id')}
            if len(headings)>1:
                return result
            if fallback is None:
                fallback = result
    return fallback


def task_report(report):
    if report.get('verification_mode'):
        from verify_project import render
        return render(report)
    changes = report.get('changes') or {}
    paths = [p for v in changes.values() for p in v]
    test = report.get('test') or {}
    status = report.get('status', 'unknown')
    label = {'verified':'Kiểm thử đạt', 'reviewed_unverified':'Chưa có kiểm thử xác nhận', 'incomplete':'Chưa hoàn thành', 'paused':'Đã dừng / cần tiếp tục'}.get(status, status)
    parts = ['**Kết quả thực thi: '+label+'**',f'- Tệp thay đổi: {len(paths)}']
    parts.extend('- `'+str(p)+'`' for p in paths[:20])
    if len(paths)>20:
        parts.append(f'- Còn {len(paths)-20} tệp; xem Git / Diff.')
    parts.append('- Kiểm thử: '+('hết thời gian / chưa xác nhận' if test.get('exit_code') is None and 'exit_code' in test else 'exit code '+str(test['exit_code']) if 'exit_code' in test else 'chưa có kết quả'))
    if report.get('test_argv'):
        parts.append('- Lệnh được cấu hình: `'+str(report['test_argv'])+'`')
    sync = report.get('sync')
    info = report.get('sync_details') or {}
    if sync == 'pushed' and info.get('remote_verified') and info.get('commit'):
        parts.append('- GitHub: '+str(info.get('target'))+' @ '+str(info['commit'])[:12]+(' (không có thay đổi mới)' if not paths else ' (đã đối chiếu SHA)'))
    else:
        parts.append('- GitHub: '+str(sync or 'chưa đồng bộ'))
    if report.get('error'):
        parts.append('- Trở ngại: '+str(report['error'])[:500])
    return '\n'.join(parts)
