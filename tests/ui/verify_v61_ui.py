"""Chromium interaction tests against real App dispatcher. No model calls."""
import json
import os
import tempfile
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from app_v5 import App
web = ROOT/'web'
with tempfile.TemporaryDirectory() as d:
    app = App(d, False)
    try:
        app.msg('user', 'Xin chào. Đây là câu lệnh tiếng Việt để kiểm tra sao chép.')
        app.msg('assistant', 'Đây là phản hồi tiếng Việt đầy đủ.\n\n```python\nprint("Tiếng Việt")\n```')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width':1440, 'height':900}, permissions=['clipboard-read', 'clipboard-write'])
            page = ctx.new_page()
            errors = []
            calls = []
            page.on('pageerror', lambda e:errors.append(str(e)))
            def dispatch(body):
                try:
                    j = json.loads(body)
                    calls.append(j['action'])
                    return {'ok':True, 'result':app.dispatch(j['action'], j.get('data', {}))}
                except Exception as e:
                    return {'ok':False, 'error':str(e)}
            page.expose_function('testDispatch', dispatch)
            html = (web/'index.html').read_text(encoding='utf-8')
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding='utf-8')+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate('''window.copiedText=''; document.addEventListener('copy', e=>{const a=document.activeElement;window.copiedText=a?.tagName==='TEXTAREA'?a.value.slice(a.selectionStart,a.selectionEnd):getSelection().toString()});''')
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding='utf-8'))
            page.locator('.message.user .bubble').wait_for(timeout=8000)
            assert page.locator('.message.user .bubble').evaluate('e=>getComputedStyle(e).userSelect') == 'text'
            p = page.locator('.message.assistant .bubble p').first
            r = p.bounding_box()
            page.mouse.move(r['x']+2, r['y']+8)
            page.mouse.down()
            page.mouse.move(r['x']+min(150, r['width']-3), r['y']+8, steps=10)
            page.mouse.up()
            selected = page.evaluate('getSelection().toString()')
            assert selected.strip(), repr(selected)
            app.msg('assistant', 'Nội dung mới đang cập nhật.')
            page.wait_for_timeout(1800)
            assert page.evaluate('getSelection().toString()') == selected
            page.keyboard.press('Control+c')
            page.wait_for_timeout(150)
            assert page.evaluate('window.copiedText') == selected
            page.evaluate('getSelection().removeAllRanges()')
            page.get_by_text('Nội dung mới đang cập nhật.', exact=True).wait_for(timeout=5000)
            page.locator('.message.user .copy-message').click()
            page.wait_for_function("document.querySelector('#toast').textContent.includes('Đã sao chép')")
            assert page.evaluate('window.copiedText') == app.selected()['messages'][0]['text']
            page.locator('.message.assistant .copy-message').first.click()
            page.wait_for_timeout(150)
            assert page.evaluate('window.copiedText') == app.selected()['messages'][1]['text']
            page.locator('.codebar button').first.click()
            page.wait_for_timeout(150)
            assert page.evaluate('window.copiedText') == 'print("Tiếng Việt")'
            page.locator('#copy-conversation').click()
            page.wait_for_timeout(150)
            assert all(m['text'] in page.evaluate('window.copiedText') for m in app.selected()['messages'])
            page.locator('.guide-nav').click()
            page.locator('#guide-query').wait_for()
            page.locator('#guide-query').fill('muc tieu')
            assert page.locator('.guide-item:visible').count()>0
            page.locator('#guide-query').fill('xyz_not_found')
            assert page.locator('#guide-empty').is_visible()
            page.locator('#guide-query').fill('/goal pause')
            assert page.locator('.guide-item:visible').count() >= 1
            n = calls.count('send')
            page.locator('[data-guide-insert="1:2"]').click()
            assert page.locator('#prompt').input_value() == '/goal pause'
            assert calls.count('send') == n
            page.locator('#prompt').fill('/help')
            page.locator('#prompt').press('Enter')
            page.locator('#guide-query').wait_for()
            assert calls.count('send') == n
            page.locator('#guide-query').fill('')
            page.screenshot(path=os.environ.get('V61_PREVIEW', str(ROOT / 'ui-test-output' / 'AI_DEV_STUDIO_V6_1_GUIDE.png')))
            page.locator('[data-page="chat"]').first.click()
            page.keyboard.press('F1')
            page.locator('#guide-query').wait_for()
            page.set_viewport_size({'width':850, 'height':720})
            assert page.locator('#content-page').evaluate('e=>e.scrollWidth<=e.clientWidth+2')
            assert not errors, errors
            print('PASS: mouse selection, Ctrl+C copy event, selection persists on new message, user/AI/code/full chat copy, help search, insert without send, /help, F1, narrow layout, no JS errors. Chromium + real App dispatch; no model inference.')
            browser.close()
    finally:
        app.closed.set()
        app.companion.disable()
