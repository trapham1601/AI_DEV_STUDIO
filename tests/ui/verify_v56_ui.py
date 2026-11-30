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
out = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', str(ROOT / 'ui-test-output' / 'v56_preview')))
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
            html = (web/'index.html').read_text(encoding='utf-8')
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding='utf-8')+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding='utf-8'))
            page.locator('[data-page=models]').click()
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('.connection-card')
            assert page.locator('.connection-grid .connection-card').count() == 8
            assert page.locator('#cloud-advanced').count() == 0
            page.locator('[data-act="plus-api-provider:gemini"]').click()
            page.locator('#team-model').fill('test-gemini')
            page.locator('#team-key').fill('key-test')
            page.locator('#team-consent').check()
            page.locator('[data-act="plus-team-save"]').click()
            page.wait_for_function("!document.getElementById('cloud-advanced')")
            assert a.team.clients['gemini'].enabled
            assert page.locator('#chat-provider option[value=gemini]').count() == 1
            page.locator('[data-act="plus-api-provider:deepseek"]').click()
            assert page.locator('#team-provider').input_value() == 'deepseek'
            assert page.locator('#team-model').input_value() == ''
            page.locator('[data-act="plus-api-close"]').click()
            assert page.locator('#cloud-advanced').count() == 0
            page.screenshot(path=str(out/'CLOUD.png'))
            print('Cloud provider configuration closes, no duplicate panels, provider appears in chat: OK')
            page.locator('[data-page=chat]').click()
            page.locator('#chat-provider').select_option('gemini')
            page.locator('#mode').select_option('chat')
            page.locator('#prompt').fill('Python là gì?')
            with patch.object(a.team, 'infer', return_value={'actions':[], 'summary':'Phản hồi Gemini kiểm thử', 'status':'done'}):
                page.locator('#send').click()
                page.get_by_text('Phản hồi Gemini kiểm thử', exact=True).wait_for(timeout=8000)
            page.screenshot(path=str(out/'CHAT.png'))
            print('Direct cloud chat using connected team provider: OK (mock inference)')
            page.locator('[data-page=models]').click()
            page.wait_for_selector('[data-act="plus-media-auto"]')
            assert page.locator('[data-act="page:media"]').count() == 0
            page.locator('[data-act="plus-media-auto"]').scroll_into_view_if_needed()
            page.screenshot(path=str(out/'MODELS.png'))
            print('Native media in Models, no Media tab: OK')
            page.set_viewport_size({'width':1000, 'height':800})
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('.connection-card')
            assert page.locator('#content-page').evaluate('e=>e.scrollWidth<=e.clientWidth+3')
            assert page.locator('.hub-tabs').evaluate('e=>getComputedStyle(e).position') == 'static'
            assert not errors, errors
            print('Responsive layout and no overlapping sticky navigation; Chromium errors: 0')
            b.close()
    finally:
        a.closed.set()
        a.companion.disable()
