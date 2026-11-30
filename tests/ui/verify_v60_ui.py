"""Real App dispatcher + Chromium browser bridge, no model inference."""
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
web = ROOT/'web'
with tempfile.TemporaryDirectory() as d:
    a = App(d, False)
    try:
        root = Path(a.new_project('Goal demo'))
        (root/'test_demo.py').write_text('import unittest\n', encoding='utf-8')
        a.dispatch('send', {'prompt':'/goal Repair connection and pass tests', 'source':'local', 'access':'workspace', 'terminal':True, 'auto_push':False, 'test':['python', '-m', 'unittest', 'discover']})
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
            page.locator('#harness-panel').get_by_text('Repair connection and pass tests').wait_for(timeout=8000)
            assert 'Goal · active' in page.locator('#harness-panel').inner_text()
            page.locator('#prompt').fill('/goal pause')
            page.locator('#prompt').press('Enter')
            page.wait_for_function("document.querySelector('#harness-panel').innerText.includes('Goal · paused')")
            page.locator('#prompt').fill('/goal resume')
            page.locator('#prompt').press('Enter')
            page.wait_for_function("document.querySelector('#harness-panel').innerText.includes('Goal · active')")
            assert a.goals.get(a.session)['state'] == 'active'
            assert not errors, errors
            print('Chromium: Goal objective + status visible, Enter sends /goal pause and /goal resume, real App dispatch, no JS errors. No inference.')
            browser.close()
    finally:
        a.closed.set()
        a.companion.disable()
