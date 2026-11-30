import unittest
import tempfile
import json
import urllib.request
import urllib.error
import contextlib
import io
from pathlib import Path
from unittest.mock import patch
from app_v5 import App, server
from protocol_v5 import normalize_action, validate_response, parse_response, language_instruction
from orchestrator import Workspace, Model, read_config, HERE
from auto_test import detect
from worker import main


class V5(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.app = App(self.root, False)

    def test_new_idea_without_project(self):
        self.assertIsNone(self.app.selected()['root'])
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'Viết ứng dụng nhỏ', 'mode':'build', 'access':'workspace'})
            req = launch.call_args.args[1]
            self.assertTrue(req['require_output'])
            self.assertTrue(Path(req['root']).is_dir())
            self.assertEqual(req['language'], 'vi')
            self.assertEqual(req['task'], 'Viết ứng dụng nhỏ')
            self.assertEqual(self.app.selected()['messages'][0]['role'], 'user')

    def test_discussion_no_project(self):
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'Ý tưởng', 'mode':'chat'})
            self.assertIsNone(self.app.selected()['root'])
            self.assertEqual(launch.call_args.args[0], 'chat')
            self.app.msg('architect', 'Dùng Python')
            self.app.dispatch('send', {'prompt':'tiếp tục', 'mode':'chat'})
            self.assertEqual(launch.call_args.args[1]['history'][1]['content'], 'Dùng Python')

    def test_build_uses_prior_context(self):
        self.app.msg('user', 'Làm app ghi âm')
        self.app.msg('architect', 'Python')
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'Làm đi', 'mode':'build', 'access':'workspace'})
            self.assertIn('Làm app ghi âm', launch.call_args.args[1]['task'])

    def test_permissions(self):
        self.app.new_project('example')
        with self.assertRaises(ValueError):
            self.app.request({'access':'full'})
        req = self.app.request({'access':'full', 'full_confirmed':True})
        self.assertTrue(req['research'])
        self.assertTrue(req['allow_commands'])
        self.assertTrue(req['auto_test'])
        ro = self.app.request({'access':'readonly', 'terminal':True, 'auto_push':True})
        self.assertFalse(ro['allow_commands'])
        self.assertFalse(ro['auto_push'])

    def test_readonly_research_from_idea(self):
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'Tra cứu Python', 'mode':'build', 'access':'readonly', 'research':True})
            req = launch.call_args.args[1]
            self.assertFalse(req['require_output'])
            self.assertFalse(req['allow_commands'])

    def test_separate_channels(self):
        job = self.root/'jobs'/'job'
        job.mkdir()
        self.app.selected()['jobs'].append('job')
        self.app.event({'kind':'chat_summary', 'role':'coder', 'text':'Xin chào'}, job)
        self.app.event({'kind':'terminal_begin', 'argv':['python', '-V']}, job)
        self.app.event({'kind':'terminal_chunk', 'text':'Python output'}, job)
        self.app.event({'kind':'terminal_end', 'exit_code':0}, job)
        self.app.event({'kind':'diagnostic', 'text':'Invalid model JSON'}, job)
        s = self.app.state()
        self.assertEqual(len(s['session']['messages']), 1)
        self.assertIn('Python output', s['logs']['terminal'])
        self.assertNotIn('Invalid model JSON', s['logs']['terminal'])
        self.assertIn('Invalid model JSON', s['logs']['diagnostics'])

    def test_invalid_action_and_alias(self):
        self.assertEqual(normalize_action({'op':'add', 'path':'new.py', 'content':'x=1'})['op'], 'write')
        with self.assertRaises(ValueError):
            normalize_action({'op':'add', 'path':'new.py'})
        with self.assertRaises(ValueError):
            validate_response({'actions':None, 'status':'done', 'summary':'bad'})
        self.assertEqual(parse_response('```json\n{"a":1}\n```'), {'a':1})

    def test_language_persistence(self):
        self.app.dispatch('settings', {'language':'ja'})
        a = App(self.root, False)
        self.assertEqual(a.settings['language'], 'ja')
        self.assertIn('Japanese', language_instruction('ja'))

    def test_schema_by_role(self):
        m = Model(read_config(HERE/'config.json'), 1234)
        with patch('orchestrator.http', return_value={'message':{'content':'{"actions":[],"status":"done","summary":"ok"}'}}) as call:
            from orchestrator import ROLE, PROTOCOL
            m.call('architect', ROLE['architect']+'\n'+PROTOCOL, 'x')
            fmt = call.call_args.args[2]['format']
            self.assertIsInstance(fmt, dict)
            self.assertNotIn('write', fmt['properties']['actions']['items']['properties']['op']['enum'])

    def test_auto_test_detection(self):
        p = self.app.new_project('new')
        self.assertIsNone(detect(p))
        (p/'test_app.py').write_text('def test_it(): assert 1==1', encoding="utf-8")
        self.assertEqual(detect(p), ['python', '-m', 'pytest', '-q'])
        (p/'test_app.py').write_text('import unittest', encoding="utf-8")
        self.assertIn('unittest', detect(p))
        (p/'platformio.ini').touch()
        self.assertEqual(detect(p), ['pio', 'run'])

    def test_real_terminal_stream(self):
        p = self.app.new_project('terminal')
        events = []
        r = Workspace(p, True, 10, stream=lambda k, **d:events.append((k, d))).command(['python', '-c', 'print("stream-test")'])
        self.assertEqual(r['exit_code'], 0)
        self.assertEqual(events[0][0], 'terminal_begin')
        self.assertTrue(any(k == 'terminal_chunk' and 'stream-test' in d['text'] for k, d in events))
        self.assertEqual(events[-1][0], 'terminal_end')

    def test_http_access_token(self):
        srv, url = server(self.app)
        try:
            self.assertIn(b'AI Dev Studio', urllib.request.urlopen(url).read())
            base = url.split('?')[0]
            token = url.split('key=')[1]
            data = json.dumps({'action':'state'}).encode()
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(urllib.request.Request(base+'api', data=data))
            self.assertEqual(e.exception.code, 403)
            r = urllib.request.Request(base+'api', data=data, headers={'X-Studio-Key':token, 'Content-Type':'application/json'})
            self.assertTrue(json.load(urllib.request.urlopen(r))['ok'])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_save_file_guard(self):
        p = self.app.new_project('edit')
        (p/'a.py').write_text('x=1', encoding="utf-8")
        self.app.dispatch('save_file', {'path':'a.py', 'content':'x=2', 'confirmed':True})
        self.assertEqual((p/'a.py').read_text(encoding="utf-8"), 'x=2')
        with self.assertRaises(ValueError):
            self.app.dispatch('save_file', {'path':'../outside', 'content':'x', 'confirmed':True})

    def test_schedule_no_project(self):
        from automation import now
        self.app.dispatch('schedule', {'name':'New chain', 'steps':['one', 'two'], 'due':now().isoformat(), 'repeat':'once', 'access':'workspace'})
        self.assertEqual(len(self.app.store.items), 1)
        self.assertIsNotNone(self.app.selected()['root'])

    def test_empty_project_end_to_end_mock(self):
        p = self.app.new_project('empty')
        job = self.root/'jobs'/'workflow'
        calls = {}
        class Fake:
            def preflight(self):
                pass
            def call(self, role, system, context):
                self_role = 'verifier' if system.startswith('Local final') else role
                calls[self_role] = calls.get(self_role, 0)+1
                if self_role == 'coder' and calls[self_role] == 1:
                    return {'actions':[{'op':'add', 'path':'app.py', 'content':'print("hello")'}, {'op':'write', 'path':'test_app.py', 'content':'import unittest\nclass TestApp(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1+1,2)\n'}], 'summary':'Tạo file', 'status':'continue'}
                return {'actions':[], 'summary':'Đã xử lý', 'status':'done'}
        req = {'op':'run', 'home':str(job), 'profile':'balanced', 'root':str(p), 'task':'Tạo app', 'language':'vi', 'rounds':1, 'allow_commands':True, 'auto_test':True, 'require_output':True, 'test':None}
        with patch('worker.local_server', return_value=contextlib.nullcontext(('ollama', 12345, {}))), patch('worker.Model', return_value=Fake()), contextlib.redirect_stdout(io.StringIO()) as out:
            main(req)
        report = json.loads((job/'report.json').read_text(encoding="utf-8"))
        self.assertEqual(report['status'], 'verified')
        self.assertTrue((p/'app.py').is_file())
        self.assertIn('unittest', report['test_argv'])
        self.assertIn('terminal_chunk', out.getvalue())

if __name__ == '__main__':
    unittest.main()
