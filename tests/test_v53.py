import json
import tempfile
import time
import unittest
import urllib.request
import urllib.error
from unittest.mock import patch, MagicMock
from app_v5 import App, WEB, server
from studio_plus import Cloud, references, validate_import


class V53(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.app = App(self.t.name, False)

    def tearDown(self):
        self.app.closed.set()
        self.app.companion.disable()
        self.t.cleanup()

    def test_agents_independent(self):
        self.app.dispatch('model_assign', {'role':'auditor', 'name':'qwen3:4b'})
        self.assertEqual(self.app.agent_models()['auditor'], 'qwen3:4b')
        self.assertEqual(self.app.agent_models()['debugger'], 'deepseek-r1:7b')
        self.assertEqual(self.app.agent_models()['researcher'], 'gemma3:4b')

    def test_agent_metric(self):
        job = self.app.home/'jobs'/'test'
        job.mkdir()
        self.app.count_agent_results(job, {'status':'verified', 'stages':[{'role':'researcher', 'status':'done'}]})
        self.assertEqual(self.app.agent_metrics['researcher|gemma3:4b']['verified_jobs'], 1)

    def test_cache_retrieval(self):
        d = {'topic':'python unittest', 'url':'https://docs.python.org/3/library/unittest.html', 'title':'Tests', 'text':'unittest test discovery\nOther', 'checked':time.time()}
        self.assertEqual(references({'a':d}, 'python unittest')[0]['url'], d['url'])
        self.assertEqual(references({'a':d}, 'camera'), [])
        d['checked'] = 0
        self.assertEqual(references({'a':d}, 'python'), [])

    def test_idle_study(self):
        d = {'topic':'python', 'url':'https://docs.python.org/', 'title':'Docs', 'text':'example', 'checked':time.time()}
        with patch('app_v5.collect', return_value=d) as f:
            self.app.start_study()
            deadline = time.monotonic()+3
            while self.app.study_busy and time.monotonic()<deadline:
                time.sleep(.01)
            self.assertEqual(self.app.study_public()['count'], 1)
            self.assertTrue((self.app.home/'study-v53.json').exists())
            self.app.start_study()
            f.assert_called_once()

    def test_cloud_disabled_and_key_not_persisted(self):
        with self.assertRaises(ValueError):
            self.app.dispatch('cloud_chat', {'prompt':'hello'})
        self.app.dispatch('cloud_config', {'enabled':True, 'provider':'openai', 'model':'test-model', 'key':'test-secret-xyz', 'consent':True})
        self.assertNotIn('test-secret-xyz', json.dumps(self.app.state()))
        self.assertNotIn('test-secret-xyz', ''.join(p.read_text(encoding="utf-8") for p in self.app.home.glob('*.json')))
        self.app.dispatch('cloud_config', {'enabled':False})
        self.assertFalse(self.app.cloud.key)

    def test_cloud_only_explicit_history(self):
        self.app.msg('user', 'old secret')
        self.app.cloud.configure({'enabled':True, 'provider':'openai', 'model':'gpt-test', 'key':'test-key', 'consent':True})
        with patch.object(self.app.cloud, 'ask', return_value=('reply', False)) as ask:
            self.app.dispatch('cloud_chat', {'prompt':'new question'})
            deadline = time.monotonic()+2
            while self.app.current and time.monotonic()<deadline:
                time.sleep(.01)
            ask.assert_called_once_with('new question', [], 'vi')
            self.assertEqual(self.app.selected()['messages'][-1]['provider'], 'openai')

    def test_cloud_no_redirect_and_budget(self):
        c = Cloud()
        c.configure({'enabled':True, 'provider':'anthropic', 'model':'claude-test', 'key':'test-key', 'consent':True, 'limit':1})
        opener = MagicMock()
        r = opener.open.return_value.__enter__.return_value
        r.read.return_value = json.dumps({'content':[{'type':'text', 'text':'OK'}], 'stop_reason':'end_turn', 'usage':{'output_tokens':2}}).encode()
        with patch('studio_plus.urllib.request.build_opener', return_value=opener):
            self.assertEqual(c.ask('hi', [], 'vi'), ('OK', False))
            req = opener.open.call_args.args[0]
            self.assertEqual(req.full_url, 'https://api.anthropic.com/v1/messages')
            self.assertEqual(json.loads(req.data)['max_tokens'], 2048)
            with self.assertRaises(ValueError):
                c.ask('again', [], 'vi')

    def test_import_local(self):
        self.app.dispatch('import_conversation', {'title':'Imported', 'messages':[{'role':'user', 'text':'hello'}, {'role':'assistant', 'text':'world'}]})
        self.assertEqual(self.app.selected()['title'], 'Imported')
        self.assertIsNone(self.app.selected()['root'])
        self.assertEqual(len(self.app.selected()['messages']), 2)
        with self.assertRaises(ValueError):
            validate_import({'messages':[{'role':'system', 'text':'bad'}]})

    def test_companion_private_monitor(self):
        self.app.msg('user', 'PRIVATE_TEXT')
        self.app.companion.enable()
        c = self.app.companion
        port = c.info()['port']
        url =f'http://127.0.0.1:{port}'
        self.assertEqual(c.srv.server_address[0], '127.0.0.1')
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(url+'/status')
            self.assertEqual(err.exception.code, 401)
        req = urllib.request.Request(url+'/status', headers={'Authorization':'Bearer '+c.token})
        raw = urllib.request.urlopen(req).read().decode()
        self.assertNotIn('PRIVATE_TEXT', raw)
        self.assertIn('researcher', json.loads(raw)['agents'])
        self.assertIn('Dev Studio Companion', urllib.request.urlopen(url).read().decode())
        self.assertIn('standalone', urllib.request.urlopen(url+'/phone.webmanifest').read().decode())
        self.assertEqual(urllib.request.urlopen(url+'/phone-icon-192.png').status, 200)
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(urllib.request.Request(url+'/api', data=b'{}', headers={'Authorization':'Bearer '+c.token}))

    def test_companion_checkpoint_pause_only(self):
        self.app.companion.enable()
        c = self.app.companion
        u =f'http://127.0.0.1:{c.info()["port"]}/pause'
        req = urllib.request.Request(u, data=b'', headers={'Authorization':'Bearer '+c.token}, method='POST')
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(req)
        self.app.current = {'op':'run'}
        with patch.object(self.app, 'stop') as stop:
            self.assertEqual(urllib.request.urlopen(req).status, 200)
            stop.assert_called_once_with(False)

    def test_web_assets(self):
        srv, url = server(self.app)
        try:
            self.assertIn('translate="no"', urllib.request.urlopen(url).read().decode())
            self.assertEqual(urllib.request.urlopen(url.split('/?')[0]+'/plus.js').status, 200)
            self.assertIn('studio-dialog', urllib.request.urlopen(url).read().decode())
        finally:
            srv.shutdown()
            srv.server_close()

    def test_no_native_browser_dialog_calls(self):
        import re
        self.assertIsNone(re.search(r'\b(?:confirm|prompt|alert)\s*\(', (WEB/'app.js').read_text(encoding="utf-8")))
if __name__ == '__main__':
    unittest.main()
