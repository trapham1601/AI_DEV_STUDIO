import tempfile
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from app_v5 import App
web = ROOT/'web'
out = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', str(ROOT / 'ui-test-output' / 'v55_preview')))
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    a = App(d, False)
    try:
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
            html = (web/'index.html').read_text(encoding="utf-8")
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding="utf-8")+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding="utf-8"))
            page.locator('[data-page=models]').click()
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('.connection-card')
            assert page.locator('.connection-grid .connection-card').count() == 8
            assert not page.locator('#cloud-advanced').evaluate('e=>e.open')
            page.screenshot(path=str(out/'CLOUD.png'))
            page.locator('[data-act="plus-api-provider:anthropic"]').click()
            page.wait_for_selector('#team-provider')
            assert page.locator('#team-provider').input_value() == 'anthropic'
            assert page.locator('#team-consent').evaluate('e=>e.getBoundingClientRect().width') <= 24
            page.locator('#cloud-advanced summary').click()
            print('Cloud cards and collapsed API settings, provider selection, checkbox: OK')
            with patch('account_cli.executable', return_value='codex'), patch('account_cli.codex_status', return_value='account'):
                page.locator('[data-act="plus-account:codex"]').click()
                page.wait_for_selector('#studio-dialog[open]')
                page.locator('[data-dialog-ok]').click()
                page.wait_for_function("document.querySelector('.connection-card').classList.contains('connected')")
                assert a.team.clients['codex'].enabled
            print('Account sign-in UI to backend with mocked CLI authentication: OK')
            page.locator('[data-act="page:media"]').click()
            page.wait_for_selector('#media-graph')
            page.locator('#media-graph').fill(json.dumps({'1':{'class_type':'Test', 'inputs':{'text':'{{PROMPT}}'}}}))
            page.locator('[data-act=plus-media-save]').click()
            page.wait_for_selector('#studio-dialog[open]')
            page.locator('[data-dialog-ok]').click()
            page.wait_for_timeout(600)
            assert a.settings['media']['workflows']['image']
            page.screenshot(path=str(out/'MEDIA.png'))
            print('Media configuration consent and persistence: OK')
            page.set_viewport_size({'width':1000, 'height':800})
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('.connection-card')
            assert page.locator('#content-page').evaluate('e=>e.scrollWidth<=e.clientWidth+3')
            print('Cloud responsive layout: OK')
            assert not errors, errors
            print('Chromium page errors: 0')
            b.close()
    finally:
        a.closed.set()
        a.companion.disable()
