import json
import tempfile
import time
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch
from app_v5 import App, server
from local_media import configuration, generate, status, MODELS, runtime_python, GB
from intent_tools import intent
from checkpoint import atomic_json


class V56(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.a = App(self.t.name, False)

    def tearDown(self):
        self.a.closed.set()
        self.a.companion.disable()
        self.t.cleanup()

    def connect(self, p='gemini'):
        self.a.dispatch('team_config', {'provider':p, 'model':'test-model', 'key':'test-key', 'enabled':True, 'consent':True})

    def test_direct_chat_uses_same_team_connection(self):
        self.connect()
        self.a.msg('user', 'old private message')
        with patch.object(self.a.team, 'infer', return_value={'summary':'Xin chào', 'actions':[], 'status':'done'}) as infer:
            self.a.dispatch('send', {'source':'gemini', 'mode':'chat', 'prompt':'Xin chào bạn', 'role':'architect'})
            deadline = time.monotonic()+3
            while self.a.current and time.monotonic()<deadline:
                time.sleep(.01)
            self.assertEqual(infer.call_args.args[0], {'architect':{'provider':'gemini', 'model':'test-model'}})
            self.assertTrue(infer.call_args.kwargs['direct'])
            self.assertNotIn('old private message', infer.call_args.args[3])
            self.assertEqual(self.a.selected()['messages'][-1]['provider'], 'gemini')
            self.assertFalse(self.a.cloud.enabled)

    def test_sources_local_and_hybrid_build(self):
        self.connect()
        self.a.team.assign('coder', 'gemini')
        self.a.team.enabled = True
        with patch.object(self.a, 'launch') as launch:
            for source in ['local', 'hybrid', 'gemini']:
                self.a.dispatch('send', {'source':source, 'mode':'build', 'prompt':'Tạo dự án demo', 'access':'workspace'})
                req = launch.call_args.args[1]
                self.assertEqual(req['media_config']['backend'], 'native')
                if source == 'local':
                    self.assertNotIn('team_routes', req)
                elif source == 'hybrid':
                    self.assertEqual(list(req['team_routes']), ['coder'])
                else:
                    self.assertEqual(len(req['team_routes']), 7)

    def test_unconnected_provider_rejected(self):
        with self.assertRaises(ValueError):
            self.a.dispatch('send', {'source':'gemini', 'mode':'chat', 'prompt':'Tính năng Python là gì?'})

    def test_chat_media_native_all_types(self):
        for kind, prompt in [('image', 'Tạo hình ảnh robot'), ('audio', 'Tạo âm thanh thông báo'), ('video', 'Tạo video robot')]:
            self.assertEqual(intent(prompt, 'chat'), ('media', kind))
            with patch.object(self.a, 'launch') as launch:
                self.a.dispatch('send', {'source':'local', 'mode':'chat', 'prompt':prompt})
                op, req = launch.call_args.args
                self.assertEqual(op, 'media')
                self.assertEqual(req['media_kind'], kind)
                self.assertEqual(req['media_config']['backend'], 'native')
                self.assertNotIn('graph', req['media_config'])

    def test_media_not_misrouted_app(self):
        self.assertNotEqual(intent('Tạo ứng dụng xử lý video', 'auto')[0], 'media')

    def test_download_toggle(self):
        self.a.dispatch('media_auto_download', {'enabled':False})
        self.assertFalse(self.a.media_settings()['allow_download'])
        self.assertFalse(self.a.state()['local_media']['runtime'])

    def test_native_process_dispatch_and_cache(self):
        home = Path(self.t.name)
        base = home/'media-runtime'
        base.mkdir()
        exe = runtime_python(home)
        exe.parent.mkdir()
        exe.touch()
        (base/'studio-runtime-v1.ok').touch()
        sample = {'image':b'\x89PNG\r\n\x1a\nfixturefixture', 'audio':b'RIFF\x00\x00\x00\x00WAVEfixture', 'video':b'\x00\x00\x00\x18ftypfixturefixture'}
        def fake_run(args, emit, env=None, timeout=7200):
            d = json.loads(Path(args[-1]).read_text(encoding='utf-8'))
            self.assertEqual(d['model'], MODELS[d['kind']])
            Path(d['out']).write_bytes(sample[d['kind']])
            self.assertNotIn('STUDIO_TEAM_TOKEN', env)
        with patch('local_media.run', side_effect=fake_run), patch('local_media.shutil.disk_usage', return_value=Mock(free=100*GB)):
            for kind in MODELS:
                files = generate(configuration(home), kind, 'robot', home/'output', Mock())
                self.assertEqual(files[0].read_bytes(), sample[kind])
                self.assertTrue(status(home)['models'][kind]['cached'])

    def test_native_blocks_disabled_download(self):
        with self.assertRaisesRegex(RuntimeError, 'chưa cài'):
            generate(configuration(self.t.name, False), 'image', 'robot', Path(self.t.name)/'out', Mock())

    def test_media_preview_authenticated_and_range(self):
        home = Path(self.t.name)
        folder = home/'media'/'asset'
        folder.mkdir(parents=True)
        file = folder/'test.mp4'
        file.write_bytes(b'\0\0\0\x18ftypfixturefixture')
        job = home/'jobs'/'testjob'
        job.mkdir()
        atomic_json(job/'media-result.json', {'files':[str(file)]})
        srv, url = server(self.a)
        try:
            base, key = url.split('/?')
            asset = base+'/media-output/testjob/test.mp4'
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(asset)
            with urllib.request.urlopen(urllib.request.Request(asset+'?'+key, headers={'Range':'bytes=4-7'})) as r:
                self.assertEqual(r.status, 206)
                self.assertEqual(r.read(), b'ftyp')
            outside = home/'outside.mp4'
            outside.write_bytes(b'private')
            atomic_json(job/'media-result.json', {'files':[str(outside)]})
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base+'/media-output/testjob/outside.mp4?'+key)
        finally:
            srv.shutdown()
            srv.server_close()
