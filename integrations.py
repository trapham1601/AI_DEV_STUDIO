"""Local Ollama inventory and streaming download; GitHub CLI status without tokens."""
import json
import subprocess
import os
import shutil
import urllib.request
from orchestrator import http, NoRedirect


def inventory(port, names):
    tags = http(port, '/api/tags', timeout=10).get('models', [])
    by = {x.get('name', x.get('model')):x for x in tags}
    result = {}
    for name in names:
        x = by.get(name)
        state = 'missing'
        size = 0
        if x:
            size = x.get('size', 0)
            try:
                show = http(port, '/api/show', {'model':name}, timeout=15)
                state = 'installed' if size and not any(v.get('remote_host') or v.get('remote_model') for v in (x, show)) else 'blocked'
            except Exception:
                state = 'unknown'
        result[name] = {'state':state, 'size':size}
    return result


def pull(port, name, notify):
    from model_hub import local_name
    name = local_name(name)
    req = urllib.request.Request(f'http://127.0.0.1:{port}/api/pull', data=json.dumps({'model':name, 'stream':True}).encode(), headers={'Content-Type':'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    success = False
    with opener.open(req, timeout=180) as res:
        for line in res:
            x = json.loads(line)
            if x.get('error'):
                raise RuntimeError(x['error'])
            notify(name=name, status=x.get('status', ''), total=x.get('total', 0), completed=x.get('completed', 0), digest=x.get('digest', ''))
            success = x.get('status') == 'success'
    if not success:
        raise RuntimeError('Tải model chưa hoàn tất')


def github_status():
    if not shutil.which('gh'):
        return {'state':'missing', 'label':'Chưa cài GitHub CLI'}
    env = os.environ.copy()
    env['GH_PROMPT_DISABLED'] = '1'
    flags = {'creationflags':subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    try:
        p = subprocess.run(['gh', 'api', '--hostname', 'github.com', 'user', '--jq', '.login'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15, env=env, **flags)
        if p.returncode == 0 and p.stdout.strip():
            return {'state':'connected', 'label':'Đã đăng nhập: @'+p.stdout.strip()}
        err = p.stderr.lower()
        if any(s in err for s in ('not logged', 'gh auth login', 'http 401', 'bad credentials', 'authentication required')):
            return {'state':'signed_out', 'label':'Chưa đăng nhập / token hết hạn'}
        return {'state':'unknown', 'label':'Chưa xác minh — kiểm tra mạng hoặc gh auth status'}
    except (OSError, subprocess.TimeoutExpired):
        return {'state':'unknown', 'label':'Không xác minh được GitHub'}
