"""User-mediated Copilot contribution. Never connects to or controls Copilot.
The user reviews/copies a prompt, uses the official application themselves,
and manually supplies a response. The existing engine validates proposals.
"""
import threading
import secrets
import time
from protocol_v5 import parse_response, validate_response

PROVIDER = 'copilot_windows'
MODEL = 'manual-review'
WAIT_SECONDS = 600


class CopilotHandoff:
    def __init__(self):
        self.model = MODEL
        self.calls = 0
        self.limit = 10
        self.enabled = False
        self._lock = threading.Lock()
        self._pending = None

    def configure(self, d):
        if not d.get('consent'):
            raise ValueError('Cần đồng ý với quy trình sao chép thủ công.')
        self.limit = max(1, min(50, int(d.get('limit', 10))))
        self.enabled = True

    def state(self):
        with self._lock:
            p = self._pending
            return {'enabled':self.enabled, 'provider':PROVIDER, 'model':self.model, 'calls':self.calls, 'limit':self.limit, 'configured':True, 'manual':True, 'pending':{k:p[k] for k in ('id', 'role', 'prompt', 'expires')} if p and not p['event'].is_set() else None}

    def call(self, role, system, context):
        with self._lock:
            if not self.enabled or self.calls >= self.limit:
                raise RuntimeError('Copilot Windows: chưa bật hoặc hết lượt thủ công.')
            if self._pending:
                raise RuntimeError('Đang có yêu cầu Copilot Windows chờ xử lý.')
            p = {'id':secrets.token_urlsafe(18), 'role':role, 'prompt':system+'\n\n'+context+'\n\nReturn the requested JSON object only; do not claim tools ran unless evidence is provided.', 'expires':int(time.time()+WAIT_SECONDS), 'event':threading.Event(), 'result':None}
            self.calls += 1
            self._pending = p
        try:
            if not p['event'].wait(WAIT_SECONDS):
                raise RuntimeError('Copilot Windows: hết thời gian chờ phản hồi thủ công. Tiếp tục checkpoint để thử lại.')
            if p['result'] is None:
                raise RuntimeError('Copilot Windows: yêu cầu thủ công đã bị hủy; không công nhận kết quả.')
            return p['result']
        finally:
            with self._lock:
                if self._pending is p:
                    self._pending = None

    def submit(self, id, text):
        if not isinstance(text, str) or not 0<len(text.encode('utf-8')) <= 120_000:
            raise ValueError('Nhập phản hồi JSON (tối đa 120 KB UTF-8).')
        try:
            result = validate_response(parse_response(text))
        except (ValueError, TypeError, KeyError) as e:
            raise ValueError('Phản hồi chưa đúng JSON của agent. Giữ nguyên yêu cầu và xin Copilot trả lại JSON hợp lệ.') from e
        with self._lock:
            p = self._pending
            if not p or p['id'] != id or p['event'].is_set() or time.time() >= p['expires']:
                raise ValueError('Yêu cầu Copilot đã hết hạn hoặc không còn chờ.')
            p['result'] = result
            p['event'].set()

    def cancel(self):
        with self._lock:
            if self._pending and not self._pending['event'].is_set():
                self._pending['event'].set()
