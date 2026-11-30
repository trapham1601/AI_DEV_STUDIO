"""UI test using Chromium with real App dispatch, no Copilot access."""
import json
import os
import tempfile
import threading
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from app_v5 import App
web = ROOT/'web'
with tempfile.TemporaryDirectory() as t:
    a = App(t, False)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True, args=['--no-sandbox'])
        page = b.new_page(viewport={'width':1440, 'height':900})
        errors = []
        page.on('pageerror', lambda e:errors.append(str(e)))
        def dispatch(body):
            try:
                d = json.loads(body)
                return {'ok':True, 'result':a.dispatch(d['action'], d.get('data', {}))}
            except Exception as e:
                return {'ok':False, 'error':str(e)}
        page.expose_function('testDispatch', dispatch)
        html = (web/'index.html').read_text(encoding="utf-8")
        for f in ('style.css', 'plus.css'):
            html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding="utf-8")+'</style>')
        for f in ('plus.js', 'app.js'):
            html = html.replace(f'<script defer src="/{f}"></script>', '')
        page.set_content(html)
        page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
        for f in ('plus.js', 'app.js'):
            page.add_script_tag(content=(web/f).read_text(encoding="utf-8"))
        page.wait_for_timeout(450)
        page.locator('[data-page=models]').click()
        page.locator('[data-act="page:cloud"]').click()
        page.locator('[data-act=plus-windows-connect]').click()
        page.wait_for_selector('#studio-dialog[open]')
        page.locator('[data-dialog-ok]').click()
        page.wait_for_function("document.querySelector('.team-providers').innerText.includes('manual-review')")
        page.locator('[data-act=plus-team-toggle]').click()
        page.wait_for_selector('#studio-dialog[open]')
        page.locator('[data-dialog-ok]').click()
        page.wait_for_timeout(300)
        page.locator('[data-act="page:research"]').click()
        page.locator('#route-auditor').select_option('copilot_windows')
        page.locator('[data-act="plus-route:auditor"]').click()
        page.wait_for_timeout(350)
        assert a.team.routes['auditor'] == 'copilot_windows'
        result = []
        c = a.team.clients['copilot_windows']
        th = threading.Thread(target=lambda:result.append(c.call('auditor', 'Return JSON', 'Sample source review — synthetic data')), daemon=True)
        th.start()
        try:
            page.wait_for_selector('#handoff-indicator:visible')
            page.locator('#handoff-indicator').click()
            page.wait_for_selector('#copilot-handoff[open]')
            assert 'Sample source review' in page.locator('#handoff-prompt').input_value()
            page.locator('#handoff-reply').fill('not json')
            page.locator('[data-act=plus-windows-submit]').click()
            page.wait_for_timeout(350)
            assert page.locator('#copilot-handoff').is_visible() and c.state()['pending']
            page.locator('#handoff-reply').fill(json.dumps({'actions':[], 'summary':'Đã đối chiếu nguồn mẫu.', 'status':'done'}, ensure_ascii=False))
            page.screenshot(path=os.environ.get('STUDIO_HANDOFF_PREVIEW', str(ROOT / 'ui-test-output' / 'V541_COPILOT_HANDOFF.png')))
            page.locator('[data-act=plus-windows-submit]').click()
            th.join(5)
            assert result[0]['status'] == 'done'
            page.wait_for_selector('#copilot-handoff:not([open])', state='attached')
            assert not errors, errors
            print('Provider selection, enable, role assignment, pending badge, manual prompt, invalid JSON rejection, valid submission: OK. Chromium page errors: 0')
        finally:
            c.cancel()
            a.closed.set()
            b.close()
