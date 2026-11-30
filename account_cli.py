"""Account-based Codex integration using the documented CLI, no OAuth token handling."""
import os
import shutil
import subprocess
import tempfile
import re
from pathlib import Path
from protocol_v5 import parse_response, validate_response


def executable(name):
    p = shutil.which(name+'.exe' if os.name == 'nt' else name)
    if not p:
        raise ValueError('Cài '+name+' CLI chính thức trước (native .exe trên Windows).')
    return p


def env_for_cli():
# Do not silently switch an account login to API billing or expose ambient API secrets.
    return {k:v for k, v in os.environ.items() if not any(x in k.upper() for x in ('API_KEY', 'ACCESS_TOKEN', 'SECRET', 'PASSWORD', 'COPILOT_PROVIDER', 'GH_TOKEN', 'GITHUB_TOKEN', 'COPILOT_GITHUB_TOKEN', 'CODEX_API_KEY'))}


def login(name):
    exe = executable(name)
    kwargs = {'creationflags':subprocess.CREATE_NEW_CONSOLE} if os.name == 'nt' else {}
    with tempfile.TemporaryDirectory(prefix='studio-login-') as cwd:
        return subprocess.run([exe, 'login'], cwd=cwd, env=env_for_cli(), timeout=360, **kwargs).returncode == 0


def codex_status():
    try:
        exe = executable('codex')
    except ValueError:
        return 'missing'
    with tempfile.TemporaryDirectory(prefix='studio-auth-') as cwd:
        r = subprocess.run([exe, 'login', 'status'], cwd=cwd, env=env_for_cli(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=20)
    return 'account' if r.returncode == 0 and 'chatgpt' in (r.stdout+'\n'+r.stderr).lower() else 'other_or_unsigned'


class CodexAccount:
    def __init__(self):
        self.model = 'default'
        self.calls = 0
        self.limit = 30
        self.enabled = False

    def state(self):
        return {'enabled':self.enabled, 'provider':'codex', 'model':self.model, 'calls':self.calls, 'limit':self.limit, 'configured':True, 'auth':'account'}

    def configure(self, d):
        if codex_status() != 'account':
            raise ValueError('Codex chưa xác minh đăng nhập bằng ChatGPT. Bấm Đăng nhập trước.')
        m = str(d.get('model') or 'default').strip()
        if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}', m):
            raise ValueError('Model ID không hợp lệ.')
        self.model = m
        self.limit = max(1, min(50, int(d.get('limit', 30))))
        self.enabled = True

    def call(self, system, context):
        if not self.enabled or self.calls >= self.limit:
            raise RuntimeError('Codex chưa bật hoặc hết hạn mức Studio.')
        if codex_status() != 'account':
            raise RuntimeError('Đăng nhập ChatGPT của Codex chưa xác minh.')
        exe = executable('codex')
        self.calls += 1
        # Only feed selected context; don't set CWD to repository or allow file mutation.
        # CLI's own config/sandbox remains its responsibility. Read-only isn't a secret vault.
        with tempfile.TemporaryDirectory(prefix='studio-codex-') as cwd:
            out = Path(cwd)/'reply.json'
            args = [exe, '--ignore-user-config', '--ask-for-approval', 'never', 'exec', '--sandbox', 'read-only', '--skip-git-repo-check', '--ephemeral', '--output-last-message', str(out)]
            if self.model != 'default':
                args += ['--model', self.model]
            args += ['-']
            r = subprocess.run(args, cwd=cwd, env=env_for_cli(), input=system+'\n\n'+context+'\nReturn only requested JSON. Do not call external tools or modify files.', capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
            if r.returncode or not out.is_file():
                raise RuntimeError('Codex CLI không hoàn tất; kiểm tra phiên bản, đăng nhập và hạn mức tài khoản.')
            return validate_response(parse_response(out.read_text(encoding='utf-8')))
