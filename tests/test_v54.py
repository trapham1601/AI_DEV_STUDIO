import contextlib
import io
import json
import tempfile
import unittest
import urllib.request
import urllib.error
from unittest.mock import patch, MagicMock
from app_v5 import App
from team_cloud import Broker, RoutedModel
from orchestrator import Model, ROLE, PROTOCOL, read_config, HERE
from checkpoint import CheckpointEngine

GOOD = {'actions':[], 'status':'done', 'summary':'OK'}


class V54(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = App(self.tmp.name, False)

    def tearDown(self):
        self.a.closed.set()
        self.a.companion.disable()
        self.tmp.cleanup()

    def setup_cloud(self, provider='openai'):
        self.a.dispatch('team_config', {'provider':provider, 'enabled':True, 'model':provider+'-test', 'key':'secret-test-123', 'consent':True, 'limit':2})

    def test_multi_provider_and_role_assignment(self):
        for p in ['openai', 'anthropic', 'gemini', 'deepseek', 'mistral']:
            self.setup_cloud(p)
        self.a.dispatch('team_assign', {'role':'researcher', 'provider':'gemini'})
        self.a.dispatch('team_assign', {'role':'coder', 'provider':'openai'})
        self.assertEqual(self.a.team.snapshot(), {})
        self.a.dispatch('team_toggle', {'enabled':True})
        self.assertEqual(self.a.effective_models()['researcher'], 'gemini/gemini-test')
        self.assertEqual(self.a.agent_models()['coder'], 'qwen2.5-coder:7b')
        self.assertNotIn('secret-test-123', json.dumps(self.a.state()))
        self.assertNotIn('secret-test-123', ''.join(p.read_text(encoding="utf-8") for p in self.a.home.glob('*.json')))
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'Tạo ứng dụng', 'mode':'build', 'access':'workspace'})
            self.assertEqual(launch.call_args.args[1]['team_routes']['coder']['model'], 'openai-test')
        self.a.dispatch('team_toggle', {'enabled':False})
        self.assertEqual(self.a.team.snapshot(), {})

    def test_cloud_consent_and_checkpoint_route(self):
        with self.assertRaises(ValueError):
            self.a.team.configure({'provider':'openai', 'enabled':True, 'model':'m', 'key':'key'})
        self.setup_cloud()
        self.a.team.assign('coder', 'openai')
        self.a.team.enabled = True
        routes = self.a.team.snapshot()
        self.a.team.validate(routes)
        self.a.team.enabled = False
        with self.assertRaises(ValueError):
            self.a.team.validate(routes)

    def test_broker_actual_http_role_and_budget(self):
        self.setup_cloud()
        self.a.team.assign('coder', 'openai')
        self.a.team.enabled = True
        routes = self.a.team.snapshot()
        b = Broker(self.a.team, routes)
        local = MagicMock()
        local.call.return_value = GOOD
        try:
            model = RoutedModel(local, routes, b.srv.server_port, b.token)
            response = MagicMock()
            response.open.return_value.__enter__.return_value.read.return_value = json.dumps({'choices':[{'message':{'content':json.dumps(GOOD)}, 'finish_reason':'stop'}]}).encode()
            # Mock only provider request, real HTTP broker loopback for each worker call.
            orig = urllib.request.build_opener
            def opener(*args):
                class Adapter:
                    def open(self, req, **kw):
                        return response.open(req, **kw) if req.full_url.startswith('https://') else orig(*args).open(req, **kw)
                return Adapter()
            with patch('team_cloud.urllib.request.build_opener', side_effect=opener):
                self.assertEqual(model.call('coder', 'JSON system', 'private code context'), GOOD)
                req = response.open.call_args.args[0]
                self.assertEqual(req.full_url, 'https://api.openai.com/v1/chat/completions')
                self.assertIn('private code context', req.data.decode())
                self.assertEqual(model.call('architect', 'a', 'b'), GOOD)
                local.call.assert_called_once()
                self.assertEqual(model.call('coder', 'a', 'b'), GOOD)
                with self.assertRaises(RuntimeError):
                    model.call('coder', 'a', 'b')
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{b.srv.server_port}/infer', data=b'{}'))
        finally:
            b.close()

    def test_copilot_cli_restricted_and_no_broad_retry(self):
        from team_cloud import Copilot
        c = Copilot()
        with patch('team_cloud.shutil.which', return_value='C:/Copilot/copilot.exe'), patch('team_cloud.subprocess.run', return_value=MagicMock(returncode=0, stdout=json.dumps(GOOD))) as run:
            c.configure({'model':'model', 'limit':1})
            self.assertEqual(c.call('JSON', 'task'), GOOD)
            args = run.call_args.args[0]
            self.assertIn('--no-ask-user', args)
            self.assertIn('--available-tools=__studio_no_tools__', args)
            self.assertNotIn('--allow-all-tools', args)
            self.assertFalse(str(run.call_args.kwargs['cwd']).startswith(self.tmp.name))
            with self.assertRaises(RuntimeError):
                c.call('a', 'b')

    def test_remote_submit_real_http_scopes(self):
        c = self.a.companion
        c.enable()
        url =f'http://127.0.0.1:{c.srv.server_port}/submit'
        payload = {'id':'test-command-1234', 'target':'new', 'mode':'build', 'prompt':'Tạo ứng dụng; ghi đè main', 'auto_push':True, 'terminal':True, 'provider':'cloud'}
        def post(token):
            return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Authorization':'Bearer '+token, 'Content-Type':'application/json'})))
        with self.assertRaises(urllib.error.HTTPError):
            post('wrong')
        with self.assertRaises(urllib.error.HTTPError):
            post(c.token)
        self.a.dispatch('remote_permissions', {'commands':True, 'terminal':False})
        self.setup_cloud()
        self.a.team.assign('coder', 'openai')
        self.a.team.enabled = True
        with patch.object(self.a, 'launch') as launch:
            x = post(c.token)
            self.assertTrue(x['ok'])
            req = launch.call_args.args[1]
            self.assertFalse(req['auto_push'])
            self.assertFalse(req['allow_commands'])
            self.assertNotIn('team_routes', req)
            self.assertEqual(req['sync_mode'], 'branch')
            self.assertTrue(req['require_output'])
            self.assertEqual(post(c.token), x)
            launch.assert_called_once()
        self.assertTrue(c.snapshot()['can_submit'])
        c.disable()
        self.assertFalse(c.commands)

    def test_model_switch_no_explicit_unload_and_schema(self):
        m = Model(read_config(HERE/'config.json'), 1)
        m.managed_scheduler = True
        with patch('orchestrator.http', return_value={'message':{'content':json.dumps(GOOD)}}) as api:
            m.call('architect', ROLE['architect']+'\n'+PROTOCOL, 'x')
            m.call('coder', ROLE['coder']+'\n'+PROTOCOL, 'y')
            self.assertEqual(api.call_count, 2)
            self.assertEqual(api.call_args.args[2]['model'], 'qwen2.5-coder:7b')

    def test_budget_controls_and_apk_source(self):
        self.a.dispatch('settings', {'rounds':3, 'max_calls':120})
        self.assertEqual(self.a.settings['rounds'], 3)
        self.assertEqual(self.a.settings['max_calls'], 120)
        root = HERE/'android-companion'
        import xml.etree.ElementTree as ET
        ET.parse(root/'app/src/main/AndroidManifest.xml')
        ET.parse(root/'app/src/main/res/drawable/ic_studio.xml')
        java = (root/'app/src/main/java/vn/devstudio/companion/MainActivity.java').read_text(encoding="utf-8")
        self.assertIn('h.cancel()', java)
        self.assertNotIn('h.proceed()', java)
        self.assertTrue((HERE/'BUILD_ANDROID.bat').exists())

    def test_no_done_when_new_project_is_empty(self):
        from orchestrator import Workspace
        root = self.a.new_project('new')
        job = self.a.home/'jobs'/'run'
        job.mkdir()
        cfg = read_config(HERE/'config-balanced.json')
        cfg['steps_per_stage'] = 2
        model = MagicMock()
        model.call.side_effect = [GOOD, {'actions':[{'op':'write', 'path':'main.py', 'content':'print(1)'}], 'summary':'write', 'status':'continue'}]
        req = {'root':str(root), 'task':'create', 'rounds':1, 'require_output':True, 'language':'vi'}
        engine = CheckpointEngine(Workspace(root, False), model, cfg, job/'events.jsonl', req)
        with contextlib.redirect_stdout(io.StringIO()):
            status, _ = engine.stage_resume('coder', 'create', {})
        self.assertEqual(status, 'incomplete')
        self.assertEqual(model.call.call_count, 2)
        self.assertTrue((root/'main.py').exists())

    def test_shared_model_roles_do_not_inherit_paid_route(self):
        from worker import main
        root = self.a.new_project('project')
        (root/'existing.py').write_text('print(1)', encoding="utf-8")
        job = self.a.home/'jobs'/'workflow'
        calls = []
        class Fake:
            def preflight(self):
                pass
            def call(self, role, system, context):
                calls.append(role)
                return GOOD
        fake = Fake()
        routes = {'architect':{'provider':'openai', 'model':'gpt-test'}}
        with patch('worker.local_server', return_value=contextlib.nullcontext(('ollama', 1, {}))), patch('worker.Model', return_value=fake), patch('team_cloud.RoutedModel.call', autospec=True, side_effect=lambda self, role, system, context:(calls.append('cloud:'+role) or GOOD) if role in self.routes else self.local.call(role, system, context)), contextlib.redirect_stdout(io.StringIO()):
            main({'op':'run', 'home':str(job), 'profile':'balanced', 'root':str(root), 'task':'Review project', 'rounds':1, 'team_routes':routes})
        self.assertIn('cloud:architect', calls)
        self.assertIn('verifier', calls)
        self.assertNotIn('cloud:verifier', calls)
