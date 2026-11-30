"""V5.3 optional services. Public evidence cache, explicit cloud chat, private phone monitor."""
import datetime
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from protocol_v5 import language_instruction

SOURCES = [
    ('python packaging dependencies pip venv', 'https://docs.python.org/3/library/venv.html'),
    ('python tests unittest', 'https://docs.python.org/3/library/unittest.html'),
    ('git push branch remote', 'https://git-scm.com/docs/git-push'),
    ('ollama model api chat', 'https://docs.ollama.com/api/chat'),
    ('github cli repository', 'https://cli.github.com/manual/gh_repo_create'),
    ('python json schema serialization', 'https://docs.python.org/3/library/json.html'),
]
AGENT_ROLES = {'researcher':'architect', 'auditor':'debugger', 'verifier':'architect'}


def collect(index):
    from research import get, page_text
    topic, url = SOURCES[index%len(SOURCES)]
    final, typ, raw = get(url, limit=2*1024*1024)
    title, text, _ = page_text(final, typ, raw)
    if len(text.strip())<100:
        raise ValueError('Document has insufficient text')
        # Only public reference data; never execute, install, or train from this corpus.
    return {'topic':topic, 'url':final, 'title':title, 'text':text[:18000], 'sha256':hashlib.sha256(raw).hexdigest(), 'checked':time.time()}


def references(cache, prompt, limit=2):
    words = set(re.findall(r'[a-z0-9]{3,}', prompt.lower()))
    rows = []
    for d in cache.values():
        if time.time()-d.get('checked', 0)>7*86400:
            continue
        score = len(words & set(d['topic'].split()))
        if score:
            lines = d['text'].splitlines()
            ranked = sorted(lines, key=lambda x:len(words & set(re.findall(r'[a-z0-9]{3,}', x.lower()))), reverse=True)
            excerpt = '\n'.join(ranked[:8])[:1000]
            rows.append((score, {'url':d['url'], 'title':d['title'], 'excerpt':excerpt}))
    return [d for _, d in sorted(rows, key=lambda x:x[0], reverse=True)[:limit]]


class Cloud:
    """Session-only credentials, explicit foreground calls, no tools or silent fallback."""

    def __init__(self):
        self.enabled = False
        self.provider = 'openai'
        self.model = ''
        self.key = ''
        self.calls = 0
        self.limit = 10
        self.tokens = 2048
        self.cancel = threading.Event()
        self.last_usage = {}

    def state(self):
        return {'enabled':self.enabled, 'provider':self.provider, 'model':self.model, 'configured':bool(self.key), 'calls':self.calls, 'limit':self.limit, 'tokens':self.tokens, 'usage':self.last_usage}

    def configure(self, d):
        if not d.get('enabled'):
            self.enabled = False
            self.key = ''
            return
        p = d.get('provider')
        m = str(d.get('model', '')).strip()
        key = str(d.get('key', '')).strip()
        if p not in ('openai', 'anthropic') or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}', m):
            raise ValueError('Chọn nhà cung cấp và tên model API hợp lệ.')
        if not key and p == self.provider:
            key = self.key
        if not key or len(key)>500 or not key.isascii() or any(ord(c)<33 or ord(c)>126 for c in key):
            raise ValueError('Nhập API key hợp lệ. Không nhập mật khẩu tài khoản.')
        if not d.get('consent'):
            raise ValueError('Cần đồng ý gửi nội dung chat và chi phí API.')
        limit = max(1, min(50, int(d.get('limit', 10))))
        tokens = max(128, min(8192, int(d.get('tokens', 2048))))
        self.provider = p
        self.model = m
        self.key = key
        self.limit = limit
        self.tokens = tokens
        self.enabled = True

    def ask(self, prompt, history, lang):
        from orchestrator import NoRedirect
        if not self.enabled or not self.key or self.calls >= self.limit:
            raise ValueError('Cloud chưa bật hoặc đã hết ngân sách lượt gọi phiên.')
        system = 'You are a coding assistant. No tools or filesystem access. '+language_instruction(lang)
        # Only selected chat history, no files, environment, or secrets from the host.
        messages = [{'role':m['role'], 'content':str(m['content'])[:4000]} for m in history[-8:] if m.get('role') in ('user', 'assistant')]+[{'role':'user', 'content':prompt}]
        headers = {'Content-Type':'application/json'}
        if self.provider == 'openai':
            url = 'https://api.openai.com/v1/chat/completions'
            headers['Authorization'] = 'Bearer '+self.key
            body = {'model':self.model, 'messages':[{'role':'system', 'content':system}, *messages], 'max_completion_tokens':self.tokens, 'store':False}
        else:
            url = 'https://api.anthropic.com/v1/messages'
            headers.update({'x-api-key':self.key, 'anthropic-version':'2023-06-01'})
            body = {'model':self.model, 'system':system, 'messages':messages, 'max_tokens':self.tokens}
        self.calls += 1
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers), timeout=120) as r:
                obj = json.loads(r.read(4_000_000))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f'Cloud API HTTP {e.code}; kiểm tra model, quyền và số dư.') from None
        except Exception:
            raise RuntimeError('Không kết nối được Cloud API.') from None
        self.last_usage = obj.get('usage', {})
        if self.provider == 'openai':
            choice = obj['choices'][0]
            return choice['message'].get('content') or '', choice.get('finish_reason') == 'length'
        return '\n'.join(x['text'] for x in obj.get('content', []) if x.get('type') == 'text'), obj.get('stop_reason') == 'max_tokens'


class Companion:
    """Separate loopback listener. Tailnet HTTPS is configured by owner, no public exposure."""

    def __init__(self, app, web):
        self.app = app
        self.web = Path(web)
        self.token = ''
        self.srv = None
        self.commands = False
        self.terminal = False
        self.receipts = {}

    def enable(self):
        if self.srv:
            return
        parent = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass
            def reply(self, status, body, mime):
                self.send_response(status)
                self.send_header('Content-Type', mime)
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def auth(self):
                return bool(parent.token) and hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer '+parent.token)
            def do_GET(self):
                path = urlsplit(self.path).path
                files = {'/':'phone.html', '/phone.js':'phone.js', '/phone.css':'phone.css', '/phone.webmanifest':'phone.webmanifest', '/phone-icon-192.png':'phone-icon-192.png', '/phone-icon-512.png':'phone-icon-512.png', '/phone-sw.js':'phone-sw.js'}
                if path in files:
                    mime = {'html':'text/html; charset=utf-8', 'js':'text/javascript', 'css':'text/css', 'webmanifest':'application/manifest+json', 'svg':'image/svg+xml', 'png':'image/png'}[files[path].rsplit('.', 1)[1]]
                    return self.reply(200, (parent.web/files[path]).read_bytes(), mime)
                if path != '/status':
                    return self.reply(404, b'Not found', 'text/plain')
                if not self.auth():
                    return self.reply(401, b'Unauthorized', 'text/plain')
                with parent.app.lock:
                    out = parent.snapshot()
                return self.reply(200, json.dumps(out, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
            def do_POST(self):
                if not self.auth():
                    return self.reply(403, b'Forbidden', 'text/plain')
                if self.path == '/submit':
                    try:
                        n = int(self.headers.get('Content-Length', 0))
                        if not 0<n <= 30000:
                            raise ValueError('Yêu cầu quá dài.')
                        d = json.loads(self.rfile.read(n))
                        with parent.app.lock:
                            out = parent.submit(d)
                        return self.reply(200, json.dumps(out, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
                    except Exception as e:
                        return self.reply(409, json.dumps({'error':str(e)}, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
                if self.path != '/pause':
                    return self.reply(403, b'Forbidden', 'text/plain')
                with parent.app.lock:
                # Only safe cooperative checkpoint pause; no shell, resume, Git, or arbitrary actions.
                    if not parent.app.current or parent.app.current.get('op') != 'run':
                        return self.reply(409, b'No build running', 'text/plain')
                    parent.app.stop(False)
                return self.reply(200, b'{"ok":true}', 'application/json')
        self.commands = False
        self.terminal = False
        self.receipts = {}
        self.token = secrets.token_urlsafe(32)
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def disable(self):
        self.token = ''
        self.commands = False
        self.terminal = False
        self.receipts = {}
        srv = self.srv
        self.srv = None
        if srv:
            threading.Thread(target=lambda:(srv.shutdown(), srv.server_close()), daemon=True).start()

    def info(self):
        return {'enabled':bool(self.srv), 'port':self.srv.server_port if self.srv else None, 'token':self.token, 'commands':self.commands, 'terminal':self.terminal}

    def submit(self, d):
        if not self.commands:
            raise PermissionError('Máy tính chưa cấp quyền giao nhiệm vụ từ điện thoại.')
        if not isinstance(d, dict):
            raise ValueError('Invalid request')
        nonce = d.get('id')
        prompt = d.get('prompt')
        target = d.get('target')
        mode = d.get('mode')
        if not isinstance(nonce, str) or not re.fullmatch(r'[a-zA-Z0-9-]{12,100}', nonce):
            raise ValueError('Invalid request ID')
        if nonce in self.receipts:
            return self.receipts[nonce]
        if not isinstance(prompt, str) or not 0<len(prompt.strip()) <= 6000 or mode not in ('chat', 'build'):
            raise ValueError('Nhập yêu cầu hợp lệ.')
        a = self.app
        a.idle()
        if target == 'new':
            a.new_session()
        else:
            if not isinstance(target, str) or not any(x['id'] == target for x in a.sessions):
                raise ValueError('Chọn đúng hội thoại hoặc tạo mới.')
            a.session = target
            # Mobile can submit a task but cannot call arbitrary desktop actions, select cloud or set Git publication.
        a.dispatch('send', {'prompt':prompt, 'mode':mode, 'role':'architect', 'access':'workspace' if mode == 'build' else 'readonly', 'terminal':self.terminal and mode == 'build', 'auto_push':False, 'research':False, '_companion':True})
        out = {'ok':True, 'session':a.session, 'job':Path((a.current or {}).get('job') or '').name if a.current else None}
        self.receipts[nonce] = out
        if len(self.receipts)>256:
            self.receipts.pop(next(iter(self.receipts)))
        return out

    def snapshot(self):
        a = self.app
        x = a.selected()
        current = a.current or {}
        job = Path(current['job']) if current.get('job') else None
        # Private monitor intentionally excludes secrets, raw logs, source files and full chat.
        report = a.report or {}
        r = report.get('research') or {}
        test = report.get('test') or {}
        return {
            'time': datetime.datetime.now().astimezone().isoformat(),
            'project': x.get('title', ''),
            'status': a.status,
            'agent': a.agent,
            'agents': a.effective_models(),
            'can_submit': self.commands,
            'can_terminal': self.terminal,
            'targets': [{'id': item['id'], 'title': item.get('title', '')} for item in a.sessions[:50]],
            'selected': a.session,
            'busy': bool(a.current or a.proc),
            'operation': current.get('op'),
            'stages': a.live_stages if current else [{k: st.get(k) for k in ('role', 'status')} for st in report.get('stages', [])],
            'activity': a.live_tool if current else None,
            'test_exit': test.get('exit_code'),
            'sources': len(r.get('sources', [])),
            'sync': str(report.get('sync') or ''),
            'notifications': [{k: n.get(k) for k in ('level', 'time')} for n in a.notifications[-10:]],
            'schedules': [{'name': sc.get('name'), 'state': sc.get('state'), 'due': sc.get('due')} for sc in a.store.items[:30]],
            'learning': a.study_public(),
            'replies': (
                [
                    {'role': m['role'], 'text': m['text'][-8000:], 'time': m.get('time', '')}
                    for m in x.get('messages', [])[-12:]
                    if m.get('role') != 'system'
                ]
                if self.commands
                else []
            ),
        }


def validate_import(data):
    title = str(data.get('title', 'Imported conversation')).strip()[:100] or 'Imported conversation'
    rows = data.get('messages')
    total = 0
    messages = []
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise ValueError('Chọn 1–500 tin nhắn để nhập.')
    for m in rows:
        if not isinstance(m, dict) or m.get('role') not in ('user', 'assistant') or not isinstance(m.get('text'), str):
            raise ValueError('Invalid imported message')
        text = m['text']
        total += len(text.encode('utf-8'))
        if total>220000:
            raise ValueError('Hội thoại quá lớn cho một lượt nhập; chia thành phần nhỏ hơn.')
        messages.append({'role':m['role'], 'text':text})
    return title, messages
