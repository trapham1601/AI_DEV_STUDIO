"""Chromium UI checks via intercepted requests to real Python dispatch; loopback HTTP tested separately."""
import os
import tempfile
import json
import time
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from app_v5 import App, server
out = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', str(ROOT / 'ui-test-output' / 'v53_preview')))
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as t:
    a = App(t, False)
    a.msg('user', 'Kiểm tra dự án giúp tôi.')
    a.msg('assistant', 'Tôi sẽ phân tích mã nguồn và chạy kiểm thử.')
    a.models = {n:{'state':'installed', 'size':4200000000} for n in a.agent_models().values()}
    a.device = {'name':'DEV-WORKSTATION', 'os':'Windows 11', 'ram':{'total':17179869184, 'available':8589934592, 'percent':50}, 'gpu':[{'name':'NVIDIA RTX 3060'}]}
    a.study = {'https://docs.python.org/3/library/unittest.html':{'title':'unittest — Unit testing framework', 'url':'https://docs.python.org/3/library/unittest.html', 'topic':'python unittest', 'text':'test discovery', 'checked':time.time()}}
    a.github = {'state':'connected', 'label':'Đã đăng nhập: @demo'}
    srv, url = server(a)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True, args=['--no-sandbox'])
            page = browser.new_page(viewport={'width':1440, 'height':900})
            errors = []
            dialogs = []
            page.on('pageerror', lambda e:errors.append(str(e)))
            page.on('dialog', lambda d:(dialogs.append(d.message), d.dismiss()))
            def desktop_dispatch(body):
                try:
                    data = json.loads(body)
                    return {'ok':True, 'result':a.dispatch(data['action'], data.get('data', {}))}
                except Exception as e:
                    return {'ok':False, 'error':str(e)}
            page.expose_function('testDispatch', desktop_dispatch)
            web = ROOT/'web'
            html = (web/'index.html').read_text(encoding="utf-8")
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding="utf-8")+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding="utf-8"))
            page.wait_for_selector('.message.assistant')
            page.locator('#select-messages').click()
            page.locator('.message-check').first.check()
            page.locator('#delete-selected').click()
            page.wait_for_selector('#studio-dialog[open]')
            assert page.locator('#studio-dialog h2').inner_text() == 'AI Dev Studio'
            r = page.locator('#studio-dialog').bounding_box()
            assert abs(r['x']+r['width']/2-720)<3 and abs(r['y']+r['height']/2-450)<3
            page.screenshot(path=str(out/'DIALOG.png'))
            page.locator('[data-dialog-cancel]').click()
            assert len(a.selected()['messages']) == 2
            page.locator('#delete-selected').click()
            page.locator('[data-dialog-ok]').click()
            page.wait_for_function("document.querySelectorAll('.message').length===1")
            assert len(a.selected()['messages']) == 1
            assert not dialogs
            print('Centered app-owned confirmation, cancel/confirm deletion; no browser dialog: OK')
            page.locator('[data-page=models]').click()
            page.locator('[data-act="page:research"]').click()
            page.wait_for_selector('#agent-auditor')
            assert page.locator('.agent-profile').count() == 7
            page.locator('#agent-auditor').select_option('qwen3:4b')
            page.locator('[data-act="plus-agent:auditor"]').click()
            page.wait_for_timeout(500)
            assert a.agent_models()['auditor'] == 'qwen3:4b'
            assert a.agent_models()['debugger'] == 'deepseek-r1:7b'
            page.screenshot(path=str(out/'RESEARCH.png'))
            print('Seven agent profiles and independent model assignment: OK')
            page.locator('[data-page=remote]').click()
            page.locator('[data-act=plus-remote-toggle]').click()
            page.wait_for_selector('#pair-token')
            token = page.locator('#pair-token').input_value()
            assert token == a.companion.token
            page.screenshot(path=str(out/'COMPANION_SETUP.png'))
            phone = browser.new_page(viewport={'width':390, 'height':844}, is_mobile=True, has_touch=True)
            phone.on('pageerror', lambda e:errors.append(str(e)))
            def phone_dispatch(path, method, authorization):
                import urllib.request
                try:
                    r = urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{a.companion.info()["port"]}'+path, headers={'Authorization':authorization}, method=method))
                    return {'ok':True, 'status':r.status, 'data':json.loads(r.read())}
                except Exception:
                    return {'ok':False, 'status':403, 'data':{}}
            phone.expose_function('phoneDispatch', phone_dispatch)
            html = (web/'phone.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="/phone.css">', '<style>'+(web/'phone.css').read_text(encoding="utf-8")+'</style>').replace('<script defer src="/phone.js"></script>', '')
            phone.set_content(html)
            phone.evaluate("()=>{window.fetch=async (path,opt)=>{const r=await window.phoneDispatch(path,opt.method,opt.headers.Authorization);return {...r,json:async()=>r.data}}}")
            phone.add_script_tag(content=(web/'phone.js').read_text(encoding="utf-8"))
            phone.locator('#token').fill(token)
            phone.locator('#connect').click()
            phone.wait_for_selector('#dashboard:not([hidden])')
            assert phone.locator('#agents .line').count() == 7
            phone.screenshot(path=str(out/'PHONE.png'), full_page=True)
            phone.close()
            page.locator('[data-act=plus-remote-toggle]').click()
            page.wait_for_function("!document.querySelector('#pair-token')")
            assert not a.companion.token
            print('HTTP companion via browser interception on mobile viewport; token revocation: OK')
            page.locator('[data-page=models]').click()
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('#cloud-key')
            page.locator('#cloud-model').fill('gpt-test')
            page.locator('#cloud-key').fill('test-key')
            page.locator('#cloud-consent').check()
            page.locator('[data-act=plus-cloud-save]').click()
            page.wait_for_function("document.querySelector('#chat-provider option[value=cloud]').disabled===false")
            assert a.cloud.enabled and a.cloud.key == 'test-key'
            assert page.locator('#cloud-key').input_value() == ''
            page.screenshot(path=str(out/'CLOUD.png'))
            with patch.object(a.cloud, 'ask', return_value=('Phản hồi cloud thử nghiệm.', False)) as ask:
                page.locator('[data-page=chat]').click()
                page.locator('#chat-provider').select_option('cloud')
                page.locator('#prompt').fill('Hỏi đáp thử')
                page.locator('#prompt').press('Enter')
                page.wait_for_selector('#studio-dialog[open]')
                page.locator('[data-dialog-ok]').click()
                page.wait_for_function("document.querySelector('#messages').innerText.includes('Phản hồi cloud thử nghiệm.')")
                assert ask.call_args.args[1] == []
                assert 'OPENAI' in page.locator('#messages').inner_text()
            page.locator('[data-page=models]').click()
            page.locator('[data-act="page:cloud"]').click()
            page.locator('[data-act=plus-cloud-off]').click()
            page.wait_for_function("document.querySelector('#chat-provider option[value=cloud]').disabled")
            assert not a.cloud.key
            print('Explicit cloud chat, no implicit history, provider label, disable: OK')
            export = Path(t)/'export.json'
            export.write_text(json.dumps([{'title':'Tài khoản xuất', 'current_node':'b', 'mapping':{'a':{'parent':None, 'message':{'author':{'role':'user'}, 'content':{'parts':['hello']}}}, 'b':{'parent':'a', 'message':{'author':{'role':'assistant'}, 'content':{'parts':['world']}}}}}]), encoding="utf-8")
            page.locator('#export-file').set_input_files(str(export))
            page.locator('[data-act=plus-import-read]').click()
            page.wait_for_selector('#export-pick option[value="0"]', state='attached')
            page.locator('[data-act=plus-import]').click()
            page.locator('[data-dialog-ok]').click()
            page.wait_for_function("document.querySelector('#messages').innerText.includes('world')")
            assert a.selected()['title'] == 'Tài khoản xuất'
            print('Local ChatGPT export text import: OK')
            # Native title bar markup can be tested in Chromium; the actual Windows host is untested.
            page.evaluate("window.pywebview={api:{minimize:async()=>{},maximize:async()=>{},close:async()=>true}};window.dispatchEvent(new Event('pywebviewready'))")
            assert page.locator('#native-controls').is_visible()
            page.screenshot(path=str(out/'DESKTOP.png'))
            assert not errors, errors
            print('Chromium page errors: 0')
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
        a.companion.disable()
        a.closed.set()
