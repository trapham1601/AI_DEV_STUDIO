"""Explicit multi-provider inference broker. No credentials in jobs/checkpoints.
Cloud replies are proposals only; existing checkpoint engine executes validated tools.
"""
import copy
import hmac
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from model_hub import ROLES
from protocol_v5 import parse_response, validate_response
from studio_plus import Cloud
from account_cli import CodexAccount
from copilot_handoff import CopilotHandoff, PROVIDER as WINDOWS_COPILOT, WAIT_SECONDS

ENDPOINTS = {'openai':'https://api.openai.com/v1/chat/completions', 'gemini':'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions', 'deepseek':'https://api.deepseek.com/chat/completions', 'mistral':'https://api.mistral.ai/v1/chat/completions'}
PROVIDERS = ('openai', 'anthropic', 'gemini', 'deepseek', 'mistral', 'copilot', 'codex', WINDOWS_COPILOT)


class TeamCloud:
    def __init__(self):
        self.clients = {}
        self.routes = {}
        self.enabled = False
        self.lock = threading.Lock()

    def state(self):
        return {'enabled':self.enabled, 'routes':dict(self.routes), 'providers':{p:c.state() for p, c in self.clients.items()}, 'copilot_installed':bool(shutil.which('copilot'))}

    def configure(self, d):
        p = d.get('provider')
        if p not in PROVIDERS:
            raise ValueError('Nhà cung cấp chưa hỗ trợ.')
        if not d.get('enabled'):
            self.clients.pop(p, None)
            self.routes = {r:v for r, v in self.routes.items() if v != p}
            return
        if not d.get('consent'):
            raise ValueError('Cần đồng ý gửi ngữ cảnh dự án và chi phí API.')
        c = self.clients.get(p)
        if p == WINDOWS_COPILOT:
            c = c or CopilotHandoff()
            c.configure(d)
        elif p == 'codex':
            c = c or CodexAccount()
            c.configure(d)
        elif p == 'copilot':
            c = c or Copilot()
            c.configure(d)
        else:
            c = c or Cloud()
            if p in ('openai', 'anthropic'):
                c.configure(d)
            else:
                c.configure({**d, 'provider':'openai', 'key':d.get('key') or c.key})
                c.provider = p
        self.clients[p] = c

    def cancel_handoff(self):
        c = self.clients.get(WINDOWS_COPILOT)
        if c:
            c.cancel()

    def submit_handoff(self, id, text):
        c = self.clients.get(WINDOWS_COPILOT)
        if not c:
            raise ValueError("Copilot Windows chưa bật.")
        c.submit(id, text)

    def assign(self, role, provider):
        if role not in ROLES:
            raise ValueError('Vai trò không hợp lệ.')
        if provider == 'local':
            self.routes.pop(role, None)
            return
        if provider not in self.clients:
            raise ValueError('Kết nối nhà cung cấp trước.')
        self.routes[role] = provider

    def snapshot(self):
        if not self.enabled:
            return {}
        return {r:{'provider':p, 'model':self.clients[p].model} for r, p in self.routes.items() if p in self.clients}

    def validate(self, routes, direct=False):
        if not self.enabled and routes and not direct:
            raise ValueError('Bật Cloud Team trước khi tiếp tục checkpoint.')
        for r, v in routes.items():
            if r not in ROLES or v.get('provider') not in self.clients or not self.clients[v['provider']].enabled or self.clients[v['provider']].model != v.get('model'):
                raise ValueError('Kết nối đúng model cloud của checkpoint trước khi tiếp tục.')

    def infer(self, routes, role, system, context, direct=False):
        self.validate(routes, direct=direct)
        if role not in routes:
            raise ValueError('Vai trò không được cấp quyền cloud.')
        c = self.clients[routes[role]['provider']]
        with self.lock:
            if isinstance(c, CopilotHandoff):
                return c.call(role, system, context)
            if isinstance(c, (Copilot, CodexAccount)):
                return c.call(system, context)
                # A single paid call, using the exact role protocol. No external tools.
            if not c.enabled or c.calls >= c.limit:
                raise RuntimeError('Đã hết ngân sách Cloud Team.')
            from orchestrator import NoRedirect
            headers = {'Content-Type':'application/json'}
            messages = [{'role':'user', 'content':context}]
            if c.provider in ENDPOINTS:
                url = ENDPOINTS[c.provider]
                headers['Authorization'] = 'Bearer '+c.key
                body = {'model':c.model, 'messages':[{'role':'system', 'content':system}, *messages], 'response_format':{'type':'json_object'}}
                if c.provider == 'openai':
                    body.update(max_completion_tokens=c.tokens, store=False)
                else:
                    body['max_tokens'] = c.tokens
            else:
                url = 'https://api.anthropic.com/v1/messages'
                headers.update({'x-api-key':c.key, 'anthropic-version':'2023-06-01'})
                body = {'model':c.model, 'system':system, 'messages':messages, 'max_tokens':c.tokens}
            c.calls += 1
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers), timeout=180) as response:
                    obj = json.loads(response.read(4_000_000))
            except urllib.error.HTTPError as e:
                raise RuntimeError(f'Cloud Team HTTP {e.code}; kiểm tra quyền, model hoặc số dư.') from None
            c.last_usage = obj.get('usage', {})
            if c.provider in ENDPOINTS:
                choice = obj['choices'][0]
                m = choice['message']
                text = m.get('content') or ''
                if m.get('refusal') or choice.get('finish_reason') == 'content_filter':
                    raise RuntimeError('Nhà cung cấp từ chối yêu cầu; không chuyển model để vượt chính sách.')
                if choice.get('finish_reason') == 'length':
                    raise ValueError('Cloud output truncated; use smaller action batches.')
            else:
                if obj.get('stop_reason') in ('refusal', 'max_tokens'):
                    raise RuntimeError('Claude dừng phản hồi: '+str(obj.get('stop_reason')))
                text = '\n'.join(x['text'] for x in obj.get('content', []) if x.get('type') == 'text')
            return validate_response(parse_response(text))


class Copilot:
    """Official GitHub Copilot CLI; distinct from Microsoft consumer Copilot."""

    def __init__(self):
        self.model = ''
        self.calls = 0
        self.limit = 10
        self.enabled = False

    def state(self):
        return {'enabled':self.enabled, 'provider':'copilot', 'model':self.model, 'calls':self.calls, 'limit':self.limit, 'configured':True, 'installed':bool(shutil.which('copilot'))}

    def configure(self, d):
        if not shutil.which('copilot'):
            raise ValueError('Cài GitHub Copilot CLI và đăng nhập copilot login trước.')
        m = str(d.get('model') or 'default').strip()
        if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}', m):
            raise ValueError('Nhập model ID hỗ trợ bởi Copilot CLI.')
        self.model = m
        self.limit = max(1, min(50, int(d.get('limit', 10))))
        self.enabled = True

    def call(self, system, context):
        exe = shutil.which('copilot')
        if not exe or not self.enabled or self.calls >= self.limit:
            raise RuntimeError('Copilot CLI chưa sẵn sàng hoặc hết lượt.')
        self.calls += 1
        # Restrict exposed tools to an empty-purpose allowlist and explicitly deny standard tool categories.
        # CLI compatibility is fail-closed: no retry using broader privileges.
        with tempfile.TemporaryDirectory(prefix='studio-copilot-') as cwd:
            from account_cli import env_for_cli
            env = {k:v for k, v in env_for_cli().items() if not k.upper().startswith('COPILOT_')}
            env['COPILOT_AUTO_UPDATE'] = 'false'
            env['GITHUB_COPILOT_PROMPT_MODE_EXTENSIONS'] = 'false'
            args = [exe, *(['--model='+self.model] if self.model != 'default' else []), '--no-ask-user', '--no-auto-update', '--silent', '--available-tools=__studio_no_tools__', '--deny-tool=shell,write,read,url,memory', '--prompt', system+'\n\n'+context]
            # Avoid executing a .cmd shim through shell; use official executable only on Windows.
            if os.name == 'nt' and not exe.lower().endswith('.exe'):
                raise RuntimeError('Cần Copilot CLI native .exe, không dùng shim .cmd.')
            try:
                r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
            except subprocess.TimeoutExpired:
                raise RuntimeError('Copilot CLI quá thời gian.') from None
            if r.returncode:
                raise RuntimeError('Copilot CLI không chạy được với cấu hình giới hạn tool; kiểm tra đăng nhập và phiên bản CLI.')
            return validate_response(parse_response(r.stdout))


class Broker:
    def __init__(self, team, routes):
        team.validate(routes)
        self.token = secrets.token_urlsafe(32)
        self.routes = copy.deepcopy(routes)
        self.team = team
        parent = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass
            def do_POST(self):
                if self.path != '/infer' or not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer '+parent.token):
                    self.send_error(403)
                    return
                try:
                    n = int(self.headers.get('Content-Length', 0))
                    if not 0<n <= 150000:
                        raise ValueError('Invalid context size')
                    d = json.loads(self.rfile.read(n))
                    role = d['role']
                    system = d['system']
                    context = d['context']
                    if not isinstance(system, str) or not isinstance(context, str):
                        raise ValueError('Invalid context')
                    result = team.infer(parent.routes, role, system, context)
                    out = {'result':result}
                except Exception as e:
                    out = {'error':str(e)[:400], 'retryable':isinstance(e, ValueError)}
                b = json.dumps(out, ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def env(self):
        return {'STUDIO_TEAM_PORT':str(self.srv.server_port), 'STUDIO_TEAM_TOKEN':self.token}

    def close(self):
        self.token = ''
        self.team.cancel_handoff()
        self.srv.shutdown()
        self.srv.server_close()


class RoutedModel:
    def __init__(self, local, routes, port, token):
        self.local = local
        self.routes = routes
        self.port = port
        self.token = token

    def call(self, role, system, context):
        if role not in self.routes:
            return self.local.call(role, system, context)
        if not self.port or not self.token:
            raise RuntimeError('Cloud Team broker chưa kết nối.')
        from orchestrator import NoRedirect
        body = json.dumps({'role':role, 'system':system, 'context':context}).encode()
        req = urllib.request.Request(f'http://127.0.0.1:{self.port}/infer', data=body, headers={'Authorization':'Bearer '+self.token, 'Content-Type':'application/json'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=WAIT_SECONDS+30 if self.routes[role]['provider'] == WINDOWS_COPILOT else 290) as r:
            out = json.loads(r.read(4_000_000))
        if 'error' in out:
            raise (ValueError if out.get('retryable') else RuntimeError)(out['error'])
        return validate_response(out['result'])
