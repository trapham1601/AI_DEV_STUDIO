"""Route explicit user requests to actual capabilities, before invoking any LLM."""
import re
from gitops import github_url
URL = re.compile(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?', re.I)
FETCH = re.compile(r'\b(?:lấy|tải|kéo|nhập|đọc|pull|clone|fetch|import|download|read)\b.{0,100}\b(?:github|repo(?:sitory)?|mã nguồn|source(?: code)?)\b', re.I|re.S)
BUILD = re.compile(r'\b(?:sửa|viết|xây dựng|triển khai|hiện thực hóa|hiện thực hoá|áp dụng|thực hiện|cải tiến|nâng cấp|lập trình|tối ưu|chỉnh sửa|kiểm thử|build|fix|implement|refactor|develop|write|update|test)\b', re.I)
READ = re.compile(r'\b(?:đọc|phân tích|giải thích|tóm tắt|rà soát|review|analyze|explain|inspect|summarize)\b', re.I)
PROJECT = re.compile(r'\b(?:dự án|mã nguồn|repo(?:sitory)?|github|codebase|project|source code|file|tệp)\b|\.(?:py|js|ts|cpp|java|ino|rs|json|md)\b', re.I)
MEDIA = {'image':r'(?:hình ảnh|ảnh|image|picture|illustration|logo|icon|thumbnail)', 'audio':r'(?:âm thanh|giọng nói|audio|voice|speech|sound|nhạc|music)', 'video':r'(?:video|hoạt hình|animation|clip)'}
MAKE = r'(?:tạo|vẽ|sinh|thiết kế|generate|draw|render|create|make)'


def repo_url(text):
# Reject nested URLs (blob/tree/etc.) rather than silently cloning the wrong target.
    m = URL.search(text)
    if not m:
        return None
    if m.end()<len(text) and text[m.end()] in '/?#@':
        raise ValueError('Dùng URL repository GitHub gốc (owner/repo), không dùng URL file/branch.')
    if m.group().endswith('/') and m.end()<len(text) and re.match(r'[A-Za-z0-9_.-]', text[m.end()]):
        raise ValueError('Dùng URL repository GitHub gốc.')
    return github_url(m.group().rstrip('.,;'))
    # Reviews are not permission to edit merely because they mention upgrades.
REVIEW_GOAL = re.compile(r'\b(?:báo cáo|đánh giá|nhận xét|đề xuất|khả quan|khả thi|report|assessment|recommendations?|audit|review)\b', re.I)
REVIEW_SCOPE = re.compile(r'\b(?:code|mã nguồn|dự án|repository|repo|project|codebase|toàn bộ|file|tệp)\b', re.I)
EXPLICIT_CHANGE = re.compile(r'(?:^|[;.!\n]|\b(?:rồi|sau đó|then|đồng thời)\s+)\s*(?:(?:hãy|vui lòng|please|tôi muốn(?: bạn)?)\s+)?(?:sửa|viết|xây dựng|triển khai|hiện thực hóa|hiện thực hoá|áp dụng|thực hiện|chỉnh sửa|cải tiến|nâng cấp|tối ưu|kiểm thử|ghi đè|push|đẩy|fix|implement|refactor|update|write|build|test|modify)\b', re.I)
# Follow-up commands must refer to the active conversation, not a new imaginary task.
FOLLOW_ACTION = re.compile(r'^(?:(?:hãy|vui lòng|please|tôi muốn(?: bạn)?)\s+)?(?:hiện thực h[oó][aá]|hiện thực hoá|hiện thực hóa|triển khai|thực hiện|thực thi|áp dụng|làm theo|làm hết|làm đi|tiến hành|implement|apply|execute|proceed|do it)\b', re.I)
FOLLOW_REFERENCE = re.compile(r'đề xuất|khuyến nghị|kế hoạch|phương án|nãy giờ|vừa rồi|trước đó|ở trên|những gì|các bước|recommendations?|suggestions?|above|previous|the plan|\bthem\b|\bthose\b', re.I)


def followup_implementation(text):
    s = text.strip()
    return bool(FOLLOW_ACTION.search(s) and (FOLLOW_REFERENCE.search(s) or re.fullmatch(r'(?:hãy\s+)?(?:làm đi|tiến hành|do it|proceed)[.! ]*', s, re.I)) and not s.endswith('?'))


def prior_proposal(messages, root):
    """Find the previous completed conversational turn, skipping repeated implementation requests.

    Do not feed the failed answer to a repeated 'implement the previous proposal' back as a new plan.
    New messages are tagged with their workspace; legacy ones remain scoped to the selected session.
    """
    prior = []
    for m in reversed(messages):
        if m.get('role') == 'system' or m.get('kind') == 'execution_receipt':
            continue
        if m.get('workspace_root', root) != root:
            break
        text = m.get('text', '').strip()
        if m.get('role') == 'user':
            if followup_implementation(text):
                prior = []
                continue
            if text and prior:
                return text, prior
            return '', []
        if text:
            prior.insert(0, text)
    return '', []


def review_intent(text):
    return bool(REVIEW_GOAL.search(text) and REVIEW_SCOPE.search(text) and not EXPLICIT_CHANGE.search(text.strip()))


def intent(text, mode='auto', has_project=False):
    s = text.strip()
    if mode != 'chat' and followup_implementation(s):
        return 'implement_followup', None
    url = repo_url(s)
    bare = bool(url and s.rstrip('/') == url.rstrip('/'))
    rest = URL.sub('', s)
    # URL-only is an explicit import; never execute code from the remote merely by cloning.
    if url or (FETCH.search(s) and (re.search(r'github|repo(?:sitory)?', s, re.I) or re.search(r'\b(?:lấy|tải|kéo|nhập|clone|fetch|import|download)\b', s, re.I))):
        if not url and not has_project:
            return 'repo_missing', None
        if url or re.search(r'\b(?:lấy|tải|kéo|nhập|pull|clone|fetch|import|download)\b', s, re.I):
            follow = 'read' if not bare and mode != 'build' and review_intent(rest) else 'build' if not bare and mode != 'chat' and BUILD.search(rest) else 'read' if not bare and READ.search(rest) else None
            return 'repo_import', {'url':url, 'follow':follow}
    if mode in ('auto', 'chat') and has_project and review_intent(s):
        return 'repo_review', None
    if mode in ('auto', 'chat') and has_project and READ.search(s) and PROJECT.search(s) and not BUILD.search(s):
        return 'repo_query', None
        # Media-only requests, not requests to create an app for image/video processing.
    if not re.search(r'\b(?:app|ứng dụng|phần mềm|website|code|mã nguồn|dự án|project|chương trình)\b', s, re.I):
        for kind, pat in MEDIA.items():
            if re.search(r'^(?:hãy\s+|vui lòng\s+|please\s+|tôi muốn\s+)?'+MAKE+r'\s+(?:\w+\s+){0,3}'+pat+r'\b', s, re.I):
                return 'media', kind
    if mode == 'chat':
        return None, None
    if mode == 'auto' and has_project and READ.search(s) and PROJECT.search(s) and not BUILD.search(s):
        return 'repo_query', None
    if mode == 'auto' and BUILD.search(s) and PROJECT.search(s) and not s.endswith('?') and not re.search(r'^(?:cách|làm sao|how|tại sao|why|có thể)', s, re.I):
        return 'build', None
    return None, None
