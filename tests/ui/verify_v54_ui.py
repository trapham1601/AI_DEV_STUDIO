"""Actual UI DOM via Chromium and Python dispatch bridge. Remote endpoint uses real HTTP."""
import os
import tempfile
import json
import urllib.request
import urllib.error
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from app_v5 import App
out = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', str(ROOT / 'ui-test-output' / 'v54_preview')))
out.mkdir(parents=True, exist_ok=True)
web = ROOT/'web'
with tempfile.TemporaryDirectory() as t:
    a = App(t, False)
    a.models = {n:{'state':'installed', 'size':4200000000} for n in a.agent_models().values()}
    a.device = {'name':'DEV-WORKSTATION', 'os':'Windows 11', 'ram':{'total':17179869184, 'available':8589934592, 'percent':50}, 'gpu':[{'name':'NVIDIA RTX 3060'}]}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True, args=['--no-sandbox'])
            page = browser.new_page(viewport={'width':1440, 'height':900})
            errors = []
            page.on('pageerror', lambda e:errors.append(str(e)))
            def desktop(body):
                try:
                    d = json.loads(body)
                    return {'ok':True, 'result':a.dispatch(d['action'], d.get('data', {}))}
                except Exception as e:
                    return {'ok':False, 'error':str(e)}
            page.expose_function('testDispatch', desktop)
            html = (web/'index.html').read_text(encoding="utf-8")
            for f in ('style.css', 'plus.css'):
                html = html.replace(f'<link rel="stylesheet" href="/{f}">', '<style>'+(web/f).read_text(encoding="utf-8")+'</style>')
            for f in ('plus.js', 'app.js'):
                html = html.replace(f'<script defer src="/{f}"></script>', '')
            page.set_content(html)
            page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
            for f in ('plus.js', 'app.js'):
                page.add_script_tag(content=(web/f).read_text(encoding="utf-8"))
            page.wait_for_selector('[data-page=models]')
            page.wait_for_timeout(400)
            assert page.locator('[data-page=research], [data-page=cloud]').count() == 0
            page.evaluate("window.pywebview={api:{minimize:async()=>{},maximize:async()=>{},close:async()=>true}};window.dispatchEvent(new Event('pywebviewready'))")
            assert page.locator('#native-controls').is_visible()
            assert page.locator('.window-buttons svg').count() == 3
            page.locator('[data-page=models]').click()
            page.wait_for_selector('.hub-tabs')
            page.locator('[data-act="page:research"]').click()
            page.wait_for_selector('#ai-rounds')
            assert page.locator('.agent-profile').count() == 7
            assert page.locator('[data-page=models]').evaluate("e=>e.classList.contains('active')")
            page.locator('#ai-rounds').fill('3')
            page.locator('#ai-calls').fill('120')
            page.locator('[data-act=plus-budget]').click()
            page.wait_for_timeout(350)
            assert a.settings['rounds'] == 3 and a.settings['max_calls'] == 120
            page.screenshot(path=str(out/'AI_HUB.png'), full_page=True)
            print('Unified AI Hub navigation, colored titlebar controls, AI limits and descriptions: OK')
            page.locator('[data-act="page:cloud"]').click()
            page.wait_for_selector('#team-provider')
            page.locator('#team-model').fill('gpt-test')
            page.locator('#team-key').fill('test-key')
            page.locator('#team-consent').check()
            page.locator('[data-act=plus-team-save]').click()
            page.wait_for_function("document.querySelector('.team-providers').innerText.includes('gpt-test')")
            assert a.team.clients['openai'].key == 'test-key'
            page.locator('[data-act=plus-team-toggle]').click()
            page.wait_for_selector('#studio-dialog[open]')
            page.locator('[data-dialog-ok]').click()
            page.wait_for_timeout(350)
            assert a.team.enabled
            page.screenshot(path=str(out/'CLOUD_TEAM.png'))
            page.locator('[data-act="page:research"]').click()
            page.locator('#route-coder').select_option('openai')
            page.locator('[data-act="plus-route:coder"]').click()
            page.wait_for_timeout(350)
            assert a.team.routes['coder'] == 'openai'
            assert 'openai/gpt-test' in page.locator('.agent-profile').nth(1).inner_text()
            page.screenshot(path=str(out/'AGENTS.png'))
            print('Cloud Team consent, independent provider assignment and actual state label: OK')
            page.locator('[data-page=remote]').click()
            page.locator('[data-act=plus-remote-toggle]').click()
            page.wait_for_selector('#pair-token')
            token = page.locator('#pair-token').input_value()
            page.locator('#remote-command').check()
            page.locator('[data-act=plus-remote-permissions]').click()
            page.wait_for_selector('#studio-dialog[open]')
            page.locator('[data-dialog-ok]').click()
            page.wait_for_timeout(300)
            assert a.companion.commands and not a.companion.terminal
            page.screenshot(path=str(out/'REMOTE.png'))
            phone = browser.new_page(viewport={'width':390, 'height':844}, is_mobile=True, has_touch=True)
            phone.on('pageerror', lambda e:errors.append(str(e)))
            def mobile(path, method, auth, body):
                req = urllib.request.Request(f'http://127.0.0.1:{a.companion.info()["port"]}'+path, headers={'Authorization':auth, 'Content-Type':'application/json'}, method=method, data=body.encode() if body else None)
                try:
                    with urllib.request.urlopen(req) as r:
                        return {'ok':True, 'status':r.status, 'data':json.loads(r.read())}
                except urllib.error.HTTPError as e:
                    try:
                        data = json.loads(e.read())
                    except Exception:
                        data = {}
                    return {'ok':False, 'status':e.code, 'data':data}
            phone.expose_function('phoneDispatch', mobile)
            html = (web/'phone.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="/phone.css">', '<style>'+(web/'phone.css').read_text(encoding="utf-8")+'</style>').replace('<script defer src="/phone.js"></script>', '')
            phone.set_content(html)
            phone.evaluate("()=>{window.fetch=async (path,opt)=>{const r=await window.phoneDispatch(path,opt.method,opt.headers.Authorization,opt.body||'');return {...r,json:async()=>r.data}}}")
            phone.add_script_tag(content=(web/'phone.js').read_text(encoding="utf-8"))
            phone.locator('#token').fill(token)
            phone.locator('#connect').click()
            phone.wait_for_selector('#command-card:not([hidden])')
            phone.locator('#target').select_option('new')
            phone.locator('#mode').select_option('build')
            phone.locator('#command').fill('Tạo app quản lý thiết bị ESP32')
            phone.screenshot(path=str(out/'PHONE.png'), full_page=True)
            with patch.object(a, 'launch') as launch:
                phone.locator('#submit-command').click()
                phone.wait_for_function("document.querySelector('#receipt').textContent.includes('Đã giao')")
                req = launch.call_args.args[1]
                assert req['require_output'] and not req['auto_push'] and 'team_routes' not in req
            assert not errors, errors
            print('Phone task form, real authenticated POST, new workspace, cloud and Git disabled: OK')
            print('Chromium page errors: 0')
            browser.close()
    finally:
        a.closed.set()
        a.companion.disable()
