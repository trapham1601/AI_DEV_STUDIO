"""Optional Chromium integration checks using real App dispatch and mocked inference only."""
import json
import os
import tempfile
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from app_v5 import App, WEB
from playwright.sync_api import sync_playwright
out = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', 'ui-v52-output'))
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as t:
    a = App(t, False)
    a.new_project('SmartHome')
    a.msg('user', 'Hãy phân tích dự án')
    a.msg('architect', '## 1. Phân tích\n\n**Cấu trúc hiện tại**\n- ESP32-CAM\n- ESP8266\n\n`main.py` và các thành phần.\n\n```python\nprint("hello")\n```')
    a.msg('assistant', 'Câu trả lời chưa xong', incomplete=True)
    a.new_session(a.selected()['root'], 'SmartHome')
    a.msg('user', 'Phiên thứ hai')
    a.msg('assistant', 'Bản tóm tắt **đầy đủ**.')

    def dispatch(body):
        try:
            d = json.loads(body)
            with a.lock:
                return {'ok':True, 'result':a.dispatch(d['action'], d.get('data', {}))}
        except Exception as e:
            return {'ok':False, 'error':str(e)}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1440, 'height':900})
        errors = []
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.on('dialog', lambda d:d.accept('SmartHome - thử nghiệm') if d.type == 'prompt' else d.accept())
        page.expose_function('testDispatch', dispatch)
        html = (WEB/'index.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="/style.css">', '<style>'+(WEB/'style.css').read_text(encoding="utf-8")+'</style>').replace('<link rel="stylesheet" href="/plus.css">', '<style>'+(WEB/'plus.css').read_text(encoding="utf-8")+'</style>').replace('<script defer src="/plus.js"></script>', '').replace('<script defer src="/app.js"></script>', '')
        page.set_content(html)
        page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
        page.add_script_tag(content=(WEB/'plus.js').read_text(encoding="utf-8"))
        page.add_script_tag(content=(WEB/'app.js').read_text(encoding="utf-8"))
        page.wait_for_selector('.recent-row')
        assert page.locator('.recent-row').count() == 2
        page.locator('.recent-open').last.click()
        page.wait_for_selector('.bubble h3')
        assert page.locator('.bubble h3').count() == 2
        assert page.locator('.bubble ul li').count() == 2
        assert page.locator('.bubble .codeblock pre').inner_text() == 'print("hello")'
        assert '**' not in page.locator('.bubble').nth(1).inner_text()
        assert page.locator('.continuation').is_visible()
        print('Markdown heading/list/inline-code/code-block and continuation button OK')
        page.locator('#select-messages').click()
        page.wait_for_selector('.message-check')
        page.locator('.message-check').first.check()
        page.locator('.message-check').last.check()
        assert page.locator('#selection-count').inner_text() == '2'
        page.screenshot(path=str(out/'V5_2_SELECTION.png'))
        page.locator('#delete-selected').click()
        page.locator('[data-dialog-ok]').click()
        page.wait_for_function("document.querySelectorAll('.message').length===1")
        assert len(a.selected()['messages']) == 1
        print('Multi-message deletion and persistent state OK')
        page.locator('#advanced').click()
        page.locator('#auto-push').check()
        page.locator('#sync-mode').select_option('main')
        page.locator('[data-dialog-ok]').click()
        page.wait_for_timeout(500)
        assert a.settings['sync_mode'] == 'main'
        page.screenshot(path=str(out/'V5_2_SYNC.png'))
        page.locator('#sync-mode').select_option('auto')
        page.wait_for_timeout(500)
        assert a.settings['sync_mode'] == 'auto'
        page.locator('#sync-mode').select_option('branch')
        page.wait_for_timeout(500)
        assert a.settings['sync_mode'] == 'branch'
        print('Three real sync controls and persistence OK')
        page.locator('.recent-row').last.locator('.recent-action').first.click()
        page.locator('#studio-dialog input').fill('SmartHome - thử nghiệm')
        page.locator('[data-dialog-ok]').click()
        page.wait_for_timeout(500)
        assert any(x['title'] == 'SmartHome - thử nghiệm' for x in a.sessions)
        page.locator('.recent-row').last.locator('.recent-action').last.click()
        page.locator('[data-dialog-ok]').click()
        page.wait_for_function("document.querySelectorAll('.recent-row').length===1")
        assert len(a.sessions) == 1
        assert a.projects()
        print('Session rename/delete without deleting workspace OK')
        assert not errors, errors
        print('Chromium page errors: 0')
        browser.close()
