import sys
import tempfile
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import os
output = Path(os.environ.get('STUDIO_UI_TEST_OUTPUT', str(ROOT/'ui-test-output')))
output.mkdir(parents=True, exist_ok=True)
from app_v5 import App, WEB
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as t:
    a = App(t, False)

    def dispatch(body):
        try:
            d = json.loads(body)
            with a.lock:
                return {'ok':True, 'result':a.dispatch(d['action'], d.get('data', {}))}
        except Exception as e:
            return {'ok':False, 'error':str(e)}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True, args=['--no-sandbox'])
        page = b.new_page(viewport={'width':1440, 'height':900}, device_scale_factor=1)
        errors = []
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.expose_function('testDispatch', dispatch)
        html = (WEB/'index.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="/style.css">', '<style>'+(WEB/'style.css').read_text(encoding="utf-8")+'</style>').replace('<link rel="stylesheet" href="/plus.css">', '<style>'+(WEB/'plus.css').read_text(encoding="utf-8")+'</style>').replace('<script defer src="/plus.js"></script>', '').replace('<script defer src="/app.js"></script>', '')
        page.set_content(html)
        page.evaluate("window.fetch=async (_,opt)=>({json:async()=>await window.testDispatch(opt.body)})")
        page.add_script_tag(content=(WEB/'plus.js').read_text(encoding="utf-8"))
        page.add_script_tag(content=(WEB/'app.js').read_text(encoding="utf-8"))
        page.wait_for_selector('.quick-card')
        assert page.locator('.quick-card').count() == 4
        assert page.locator('#mode').input_value() == 'auto'
        page.locator('#prompt').fill('đã sẵn sàng đối đáp chưa')
        page.locator('#prompt').press('Enter')
        page.wait_for_selector('.message.assistant')
        assert 'sẵn sàng' in page.locator('.message.assistant').last.inner_text()
        assert page.locator('#prompt').input_value() == ''
        page.locator('#prompt').fill('dòng một')
        page.locator('#prompt').press('Shift+Enter')
        page.locator('#prompt').type('dòng hai')
        assert page.locator('#prompt').input_value() == 'dòng một\ndòng hai'
        page.locator('#prompt').fill('')
        page.locator('#access').select_option('full')
        assert page.locator('#allow-terminal').is_checked()
        assert page.locator('#research').get_attribute('aria-pressed') == 'true'
        page.locator('#advanced').click()
        page.locator('#auto-push').check()
        assert page.locator('#allow-terminal').is_checked()
        page.locator('#advanced').click()
        page.locator('#new-chat').click()
        page.wait_for_selector('.quick-card')
        assert page.locator('#access').input_value() == 'workspace'
        print('Enter/Shift+Enter, instant status, Full Access and Auto Push OK')
        a.models = {'gemma3:4b':{'state':'installed', 'size':100}}
        page.locator('[data-page=models]').click()
        page.wait_for_selector('#hub-name')
        page.locator('#hub-name').fill('testorg/newcoder:8b')
        page.locator('#hub-role').select_option('coder')
        page.locator('[data-act=hub-assign]').click()
        page.wait_for_timeout(600)
        assert a.model_config()['models']['coder'] == 'testorg/newcoder:8b'
        page.locator('[data-act=hub-reset]').click()
        page.wait_for_timeout(600)
        assert a.model_config()['models']['coder'] == 'qwen2.5-coder:7b'
        page.locator('[data-page=chat]').click()
        page.wait_for_selector('.quick-card')
        print('Dynamic model assignment and reset OK')
        page.screenshot(path=str(output/'AI_DEV_STUDIO_V5_HOME.png'))
        print('home errors', errors)
        with a.lock:
            root = a.new_project('BIO-ACOUSTIC 2.0')
            a.models = {n:{'state':'installed', 'size':4700000000} for n in ['gemma3:4b', 'qwen2.5-coder:7b', 'deepseek-r1:7b', 'qwen3:4b']}
            a.github = {'state':'connected', 'label':'Đã đăng nhập: @demo'}
            a.device = {'name':'DEV-WORKSTATION', 'os':'Windows 11', 'ram':{'total':34359738368, 'available':21367462200, 'percent':38}, 'gpu':[{'name':'NVIDIA RTX 4060'}]}
            a.msg('user', 'Tôi muốn xây dựng hệ thống nhận diện âm thanh. Hãy nghiên cứu tài liệu, phân tích kiến trúc và đề xuất cách triển khai.')
            a.msg('architect', '### Kế hoạch triển khai\n\nTôi sẽ chia dự án thành ba lớp: thu thập âm thanh, xử lý tín hiệu và nhận diện. Các yêu cầu kiểm thử sẽ được xác định trước khi viết mã nguồn.')
            a.msg('researcher', 'Tôi sẽ kiểm tra tài liệu chính thức của Python và PyTorch trước khi lựa chọn phiên bản thư viện.\n\n```python\nfrom pathlib import Path\n\nworkspace = Path.cwd()\n```')
            a.msg('user', 'Ưu tiên chạy được trên CPU, đồng thời hỗ trợ GPU nếu thiết bị có sẵn.')
            a.msg('coder', 'Tôi sẽ thiết kế cấu hình thiết bị độc lập với mô hình, để có thể chuyển đổi CPU/GPU mà không thay đổi phần xử lý chính.')
        page.wait_for_timeout(1800)
        assert page.locator('.message.user').count() == 2
        assert page.locator('.message.assistant').count() == 3
        assert page.locator('.user').first.evaluate('(e)=>getComputedStyle(e).flexDirection') == 'row-reverse'
        page.locator('#conversation').evaluate('(e)=>e.scrollTop=0')
        page.screenshot(path=str(output/'AI_DEV_STUDIO_V5_CHAT.png'))
        print('chat errors', errors)
        page.locator('#terminal-toggle').click()
        assert page.locator('#dock').is_visible()
        page.locator('#dock-close').click()
        assert not page.locator('#dock').is_visible()
        page.get_by_role('button', name='Cài đặt', exact=True).click()
        page.wait_for_selector('.theme-swatch')
        page.locator('[data-act="theme:lavender"]').click()
        page.wait_for_timeout(700)
        assert a.settings['theme'] == 'lavender'
        page.locator('[data-page=chat]').click()
        page.wait_for_timeout(500)
        page.locator('#conversation').evaluate('(e)=>e.scrollTop=0')
        page.screenshot(path=str(output/'AI_DEV_STUDIO_V5_LAVENDER.png'))
        print('light errors', errors)
        assert not errors
        b.close()
