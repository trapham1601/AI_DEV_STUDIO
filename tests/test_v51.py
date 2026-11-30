import contextlib
import io
import json
import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import patch
from app_v5 import App
from quick_chat import route, stream_chat
from model_hub import local_name, Links, better
from orchestrator import Model
from gitops import auto_prepare, git
from worker import main


class V51(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = App(Path(self.tmp.name), False)

    def test_auto_routing(self):
        self.assertEqual(route('Python là gì?', 'auto'), 'chat')
        self.assertEqual(route('Hãy tạo app mới', 'auto'), 'build')
        self.assertEqual(route('đã sẵn sàng đối đáp chưa', 'auto'), 'chat')
        self.assertEqual(route('Làm đi', 'auto'), 'build')
        self.assertEqual(route('Tạo app', 'chat'), 'chat')
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'Python là gì?', 'mode':'auto', 'test_text':'invalid'})
            self.assertEqual(launch.call_args.args[0], 'chat')
            self.assertIsNone(self.app.selected()['root'])

    def test_fast_status_while_busy(self):
        self.app.proc = object()
        self.app.current = {'op':'run'}
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'đã sẵn sàng đối đáp chưa', 'mode':'build'})
            launch.assert_not_called()
        self.assertIn('sẵn sàng', self.app.selected()['messages'][-1]['text'])

    def test_github_status_not_ai(self):
        self.app.new_project('new')
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'đã up lên github chưa', 'mode':'auto'})
            launch.assert_not_called()
        self.assertIn('Chưa push', self.app.selected()['messages'][-1]['text'])

    def test_auto_push_no_remote_or_test(self):
        self.app.new_project('fresh')
        r = self.app.request({'auto_push':True, 'access':'workspace'})
        self.assertTrue(r['allow_commands'])
        self.assertTrue(r['auto_test'])
        self.assertTrue(r['auto_prepare'])
        self.assertIsNone(r['test'])
        self.assertIsNone(r['meta']['remote'])

    def test_dynamic_model(self):
        self.app.dispatch('model_assign', {'role':'coder', 'name':'someone/new-coder:8b'})
        self.assertEqual(self.app.model_config()['models']['coder'], 'someone/new-coder:8b')
        Model(self.app.model_config(), 11434)
        with self.assertRaises(ValueError):
            self.app.dispatch('model_assign', {'role':'coder', 'name':'new-coder:cloud'})
        self.assertEqual(App(self.app.home, False).model_config()['models']['coder'], 'someone/new-coder:8b')
        self.assertEqual(local_name('hf.co/user/model:Q4_K_M'), 'hf.co/user/model:Q4_K_M')

    def test_catalog_parser(self):
        p = Links()
        p.feed('<a href="/library/newmodel">x</a><a href="/library/newmodel:cloud">bad</a><a href="https://evil.invalid/library/evil">bad</a>')
        self.assertEqual(p.names, {'newmodel:latest'})
        self.assertFalse(better({'score':4, 'seconds':5}, {'score':3, 'seconds':1}))
        self.assertTrue(better({'score':4, 'seconds':5}, {'score':4, 'seconds':3}))

    def test_stream_chat(self):
        response = io.BytesIO(b'{"message":{"thinking":"hidden","content":"Xin "},"done":false}\n{"message":{"content":"chao"},"done":true}\n')
        chunks = []
        with patch('urllib.request.build_opener') as op:
            op.return_value.open.return_value = response
            self.assertEqual(stream_chat(12345, 'gemma3:4b', 'hi', [], 'vi', False, chunks.append), 'Xin chao')
            req = op.return_value.open.call_args.args[0]
            self.assertTrue(json.loads(req.data)['stream'])
            self.assertEqual(json.loads(req.data)['options']['num_ctx'], 8192)
        self.assertEqual(chunks, ['Xin ', 'chao'])

    def test_streaming_state(self):
        job = self.app.home/'jobs'/'j'
        job.mkdir()
        self.app.event({'kind':'chat_delta', 'text':'A', 'role':'architect'}, job)
        self.app.event({'kind':'chat_delta', 'text':'B', 'role':'architect'}, job)
        self.assertEqual(self.app.state()['session']['messages'][-1]['text'], 'AB')
        self.assertFalse(self.app.selected()['messages'])
        self.app.event({'kind':'chat_summary', 'text':'AB', 'role':'architect'}, job)
        self.assertEqual(len(self.app.state()['session']['messages']), 1)

    def test_verified_learning_and_model_upgrade(self):
        root = self.app.new_project('learn')
        job = self.app.home/'jobs'/'j'
        job.mkdir()
        (job/'request.json').write_text(json.dumps({'root':str(root), 'task':'test'}), encoding="utf-8")
        self.app.learn(job, {'status':'incomplete'})
        self.assertFalse(self.app.learning)
        self.app.learn(job, {'status':'verified', 'changes':{'added':['a']}, 'test_argv':['python', '-m', 'unittest']})
        self.assertEqual(len(self.app.learning[str(root)]), 1)
        self.app.event({'kind':'benchmark', 'role':'coder', 'old':{'name':'qwen2.5-coder:7b'}, 'new':{'name':'newcoder:7b'}, 'auto':True, 'better':True}, job)
        self.assertEqual(self.app.model_config()['models']['coder'], 'newcoder:7b')

    def test_private_repo_preparation_real_git_mock_gh(self):
        root = self.app.new_project('myapp')
        (root/'main.py').write_text('print(1)', encoding="utf-8")
        calls = []
        real_run = subprocess.run
        def run(argv, **kw):
            if argv[0] != 'gh':
                return real_run(argv, **kw)
            calls.append(argv)
            out = ''
            if argv[1] == 'api':
                out = json.dumps({'login':'example-user', 'id':123})
            if argv[1:3] == ['repo', 'view']:
                out = json.dumps({'url':'https://github.com/'+argv[3], 'isPrivate':True})
            return subprocess.CompletedProcess(argv, 0, out, '')
        import shutil
        real_which = shutil.which
        with patch('gitops.shutil.which', side_effect=lambda n:'gh' if n == 'gh' else real_which(n)), patch('gitops.subprocess.run', side_effect=run):
            m = auto_prepare(root, {'remote':None})
            self.assertTrue(m['branch'].startswith('ai/studio-'))
            self.assertIn('--private', next(x for x in calls if x[1:3] == ['repo', 'create']))
            self.assertEqual(git(root, 'remote', 'get-url', 'origin').strip(), m['remote'])
            self.assertEqual((root/'main.py').read_text(encoding="utf-8"), 'print(1)')

    def test_auto_push_verified_worker(self):
        root = self.app.new_project('auto')
        (root/'test_app.py').write_text('import unittest\nclass T(unittest.TestCase):\n def test_one(self): self.assertEqual(1,1)\n', encoding="utf-8")
        job = self.app.home/'jobs'/'work'
        class Fake:
            def preflight(self):
                pass
            def call(self, *args):
                return {'actions':[], 'status':'done', 'summary':'ok'}
        req = {**self.app.request({'auto_push':True}), 'op':'run', 'home':str(job), 'task':'test', 'rounds':1}
        with patch('worker.local_server', return_value=contextlib.nullcontext(('ollama', 12345, {}))), patch('worker.Model', return_value=Fake()), patch('worker.auto_prepare', return_value={'remote':'https://github.com/a/b'}) as prepare, patch('worker.commit', return_value='ok'), patch('worker.verified_branch_push', return_value={'target':'ai/studio-test', 'commit':'a'*40, 'remote_verified':True}) as push, contextlib.redirect_stdout(io.StringIO()):
            main(req)
        prepare.assert_called_once()
        push.assert_called_once()
        report = json.loads((job/'report.json').read_text(encoding="utf-8"))
        self.assertEqual(report['sync'], 'pushed')
        self.assertEqual(report['status'], 'verified')
if __name__ == '__main__':
    unittest.main()
