"""Chromium UI test using real App dispatch bridge; no model calls."""
import tempfile
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from app_v5 import App
from checkpoint import atomic_json
web = ROOT/'web'
with tempfile.TemporaryDirectory() as d:
    a = App(d, False)
    try:
        root = a.new_project('Test workspace')
        job = a.home/'jobs'/'ui'
        job.mkdir()
        atomic_json(job/'progress.json', {'round':1, 'calls':3, 'stages':[{'role':'coder', 'state':'running'}], 'plan':[{'title':'Sửa lỗi kết nối', 'criteria':'Test đạt', 'state':'running'}]})
        a.current = {'op':'run', 'job':str(job), 'session':a.session}
        a.status = 'running'
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, args=['--no-sandbox'])
            page = b.new_page(viewport={'width':1440, 'height':900})
            errors = []
            page.on('pageerror', lambda e:errors.append(str(e)))
            def dispatch(body):
                try:
                    j = json.loads(body)
                    return {'ok':True, 'result':a.dispatch(j['action'], j.get('data', {}))}
                except Exception as e:
                    return {'ok':False, 'error':str(e)}
            page.expose_function('testDispatch', dispatch)
            html = (web/'index.html').read_text(encoding='utf-8')
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding='utf-8')+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding='utf-8'))
            page.locator('#harness-panel').get_by_text('Sửa lỗi kết nối', exact=False).wait_for(timeout=8000)
            page.locator('#prompt').fill('bước 3')
            page.locator('#send').click()
            page.locator('#harness-panel').get_by_text('bước 3', exact=False).wait_for(timeout=8000)
            assert len(a.inbox.public(a.session)) == 1
            page.locator('[data-act^="inbox-remove:"]').click()
            page.wait_for_function("!document.querySelector('[data-act^=\"inbox-remove:\"]')")
            assert not a.inbox.public(a.session)
            a.current = None
            a.status = 'idle'
            a.register(root, {'branch':'ai/studio-test', 'base':'main', 'remote':None})
            page.locator('[data-page=projects]').first.click()
            page.locator('[data-act^="worktree:"]').wait_for(timeout=8000)
            assert not errors, errors
            print('Chromium: plan/progress, queued send, remove queued request, Worktree button; no page errors. Real App dispatch, model not called.')
            b.close()
    finally:
        a.closed.set()
        a.companion.disable()
