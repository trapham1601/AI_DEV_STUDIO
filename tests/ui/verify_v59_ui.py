"""Chromium checks using real local App dispatch, without model inference."""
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
from gitops import git
web = ROOT/'web'
with tempfile.TemporaryDirectory() as d:
    a = App(d, False)
    try:
        root = a.new_project('Demo')
        git(root, 'init', '-b', 'main')
        git(root, 'config', 'user.name', 'Test')
        git(root, 'config', 'user.email', 'test@example.com')
        p = root/'a.txt'
        original = ''.join(f'line {i}\n' for i in range(40))
        p.write_text(original, encoding='utf-8')
        git(root, 'add', 'a.txt')
        git(root, 'commit', '-m', 'base')
        p.write_text(original.replace('line 1\n', 'first\n').replace('line 30\n', 'second\n'), encoding='utf-8')
        a.register(root, {'branch':'main', 'base':'main', 'remote':None})
        job = a.home/'jobs'/'ui'
        job.mkdir()
        atomic_json(job/'progress.json', {'round':1, 'calls':3, 'stages':[{'role':'coder', 'state':'running'}], 'plan':[{'title':'Sửa lỗi kết nối', 'criteria':'Test đạt', 'state':'running'}]})
        atomic_json(job/'checkpoint.json', {'identity':{'adaptive_harness':True}, 'done':False})
        a.current = {'op':'run', 'job':str(job), 'session':a.session}
        a.status = 'running'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, args=['--no-sandbox'])
            page = browser.new_page(viewport={'width':1440, 'height':900})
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
            page.locator('[data-act=steer]').wait_for(timeout=8000)
            page.locator('#prompt').fill('Change goal')
            page.locator('[data-act=steer]').click()
            page.locator('#studio-dialog [data-dialog-ok]').click()
            page.wait_for_function("document.querySelector('#prompt').value === ''")
            assert json.loads((job/'steer.json').read_text(encoding='utf-8'))['text'] == 'Change goal'
            a.current = None
            a.status = 'idle'
            page.locator('[data-page=github]').first.click()
            page.locator('[data-act=review-hunks]').click()
            page.get_by_role('button', name='Hoàn tác vùng này').first.wait_for(timeout=8000)
            assert page.get_by_role('button', name='Hoàn tác vùng này').count() == 2
            page.get_by_role('button', name='Hoàn tác vùng này').first.click()
            page.locator('#studio-dialog [data-dialog-ok]').click()
            page.wait_for_function("!document.querySelector('#modal').open")
            assert p.read_text(encoding='utf-8') == original.replace('line 30\n', 'second\n')
            page.locator('[data-page=settings]').first.click()
            page.locator('[data-act=mcp-panel]').click()
            page.get_by_role('button', name='Đăng ký server').wait_for(timeout=8000)
            assert page.locator('#modal-title').inner_text() == 'MCP · Công cụ cục bộ'
            assert not errors, errors
            print('Chromium: steering confirmation + durable mailbox, single hunk revert on real Git, MCP panel; no page errors. Model not called.')
            browser.close()
    finally:
        a.closed.set()
        a.companion.disable()
