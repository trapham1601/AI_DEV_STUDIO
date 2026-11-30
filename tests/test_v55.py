import unittest
import tempfile
import json
import os
import subprocess
import threading
from pathlib import Path
from unittest.mock import patch, Mock
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import intent_tools
import repo_tools
import gitops
import media_studio
import account_cli
from app_v5 import App
G = {'1':{'class_type':'TestNode', 'inputs':{'text':'{{PROMPT}}'}}}


class V55(unittest.TestCase):
    def test_github_routes(self):
        self.assertEqual(intent_tools.intent('lấy dữ liệu từ github về')[0], 'repo_missing')
        self.assertEqual(intent_tools.intent('https://github.com/example/repo', 'chat')[0], 'repo_import')
        self.assertEqual(intent_tools.intent('hãy sửa mã nguồn https://github.com/example/repo')[1]['follow'], 'build')
        self.assertEqual(intent_tools.intent('đọc mã nguồn dự án', 'chat', True)[0], 'repo_query')
        self.assertEqual(intent_tools.intent('đọc mã nguồn dự án', 'auto', True)[0], 'repo_query')

    def test_reject_nested(self):
        with self.assertRaises(ValueError):
            intent_tools.intent('https://github.com/a/b/blob/main/a.py')

    def test_media_routing(self):
        for k, p in [('image', 'Tạo hình ảnh robot'), ('audio', 'Tạo âm thanh chuông'), ('video', 'Tạo video giới thiệu')]:
            self.assertEqual(intent_tools.intent(p), ('media', k))
        self.assertNotEqual(intent_tools.intent('Tạo ứng dụng xử lý hình ảnh')[0], 'media')

    def test_real_git_clone_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root/'source'
            src.mkdir()
            gitops.git(src, 'init', '-b', 'main')
            gitops.git(src, 'config', 'user.name', 'Test')
            gitops.git(src, 'config', 'user.email', 'test@example.invalid')
            (src/'main.py').write_text('ANSWER = 42\n', encoding="utf-8")
            gitops.git(src, 'add', 'main.py')
            gitops.git(src, 'commit', '-m', 'initial')
            original = gitops.git
            def fixture(cwd, *args, **kw):
                return original(cwd, *[str(src) if a == 'https://github.com/example/repo' else a for a in args], **kw)
            with patch('gitops.git', side_effect=fixture):
                meta = gitops.prepare('https://github.com/example/repo', root/'clone')
            text = repo_tools.summary(root/'clone', meta)
            self.assertIn('main.py', text)
            self.assertIn(original(src, 'rev-parse', 'HEAD').strip(), text)
            self.assertEqual((root/'clone/main.py').read_text(encoding="utf-8"), 'ANSWER = 42\n')

    def test_actual_source_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'main.py').write_text('ANSWER = 42\n', encoding="utf-8")
            model = Mock()
            model.call.side_effect = [{'actions':[{'op':'read', 'path':'main.py', 'start':1, 'lines':10}], 'summary':'reading', 'status':'continue'}, {'actions':[], 'summary':'ANSWER = 42', 'status':'done'}]
            text, bad = repo_tools.answer(p, 'đọc mã nguồn', 'architect', model, 'vi', Mock())
            self.assertFalse(bad)
            self.assertIn('main.py', text)
            self.assertIn('ANSWER = 42', model.call.call_args.args[2])

    def test_no_false_read_success(self):
        with tempfile.TemporaryDirectory() as d:
            model = Mock()
            model.call.return_value = {'actions':[], 'summary':'Done', 'status':'done'}
            text, bad = repo_tools.answer(Path(d), 'read', 'architect', model, 'vi', Mock(), steps=2)
            self.assertTrue(bad)

    def test_import_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            a = App(d, False)
            try:
                with patch.object(a, 'launch') as launch:
                    a.dispatch('send', {'prompt':'lấy dữ liệu từ github về', 'mode':'auto'})
                    launch.assert_not_called()
                    a.dispatch('send', {'prompt':'https://github.com/example/repo', 'mode':'chat'})
                    self.assertEqual(launch.call_args.args[0], 'repo_import')
            finally:
                a.closed.set()
                a.companion.disable()

    def test_workflow_consent(self):
        with self.assertRaises(ValueError):
            media_studio.configure({}, dict(kind='image', workflow=json.dumps(G), confirmed=False))
        cfg = media_studio.configure({}, dict(kind='image', workflow=json.dumps(G), confirmed=True))
        self.assertEqual(media_studio.workflow_for(cfg, 'image')['graph'], G)

    def test_media_real_http_all_formats(self):
        samples = {'image':('a.png', b'\x89PNG\r\n\x1a\nfixture'), 'audio':('a.wav', b'RIFF\x00\x00\x00\x00WAVEfixture'), 'video':('a.mp4', b'\x00\x00\x00\x18ftypfixture')}
        state = {}
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass
            def reply(self, data):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(data)
            def do_POST(self):
                state['request'] = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                self.reply(b'{"prompt_id":"test-id"}')
            def do_GET(self):
                if self.path.startswith('/history'):
                    self.reply(json.dumps({'test-id':{'status':{'completed':True}, 'outputs':{'1':{'files':[{'filename':state['name'], 'type':'output'}]}}}}).encode())
                elif self.path.startswith('/view?'):
                    self.reply(state['bytes'])
        server = ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as d:
                for k, (name, data) in samples.items():
                    state.update(name=name, bytes=data)
                    files = media_studio.generate({'port':server.server_port, 'graph':G}, k, 'test prompt', Path(d)/k, Mock())
                    self.assertEqual(files[0].read_bytes(), data)
                    self.assertEqual(state['request']['prompt']['1']['inputs']['text'], 'test prompt')
                state.update(name='a.png', bytes=b'not image')
                self.assertRaises(RuntimeError, media_studio.generate, {'port':server.server_port, 'graph':G}, 'image', 'x', Path(d)/'bad', Mock())
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_account_and_output(self):
        def run(args, **kwargs):
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps({'actions':[], 'summary':'ok', 'status':'done'}), encoding="utf-8")
            self.assertIn('--ignore-user-config', args)
            self.assertIn('read-only', args)
            return subprocess.CompletedProcess(args, 0, '', '')
        with patch('account_cli.codex_status', return_value='account'), patch('account_cli.executable', return_value='codex'), patch('account_cli.subprocess.run', side_effect=run), patch.dict(os.environ, {'OPENAI_API_KEY':'secret'}):
            c = account_cli.CodexAccount()
            c.configure({})
            self.assertEqual(c.call('system', 'task')['summary'], 'ok')
            self.assertNotIn('OPENAI_API_KEY', account_cli.env_for_cli())

    def test_cli_reject_non_account(self):
        with patch('account_cli.codex_status', return_value='other_or_unsigned'):
            with self.assertRaises(ValueError):
                account_cli.CodexAccount().configure({})
