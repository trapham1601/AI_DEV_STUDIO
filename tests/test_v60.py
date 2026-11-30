import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch, Mock
from goals import Goals
from orchestrator import hashes, Workspace, HERE, read_config
from checkpoint import CheckpointEngine
from context_index import Index
from app_v5 import App


class V60(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base/'project'
        self.root.mkdir()
        (self.root/'app.py').write_text('def f(): return 0\n', encoding='utf-8')
        (self.root/'test_app.py').write_text('import unittest\nfrom app import f\nclass T(unittest.TestCase):\n def test_f(self): self.assertEqual(f(),2)\n', encoding='utf-8')
        self.req = {'root':str(self.root), 'access_mode':'workspace', 'allow_commands':True, 'test':['python', '-m', 'unittest', 'discover'], 'max_calls':40, 'rounds':1, 'meta':{}, 'profile':'balanced', 'auto_push':False}
        self.goals = Goals(self.base/'goals.json')
        self.g = self.goals.create('s', 'Return two', self.req)

    def attempt(self, value):
        job = self.base/('job'+str(self.g['attempts']+1))
        job.mkdir()
        req = self.goals.reserve('s', str(self.root), job)
        class M:
            def call(_, role, system, context):
                c = json.loads(context)
                if role == 'coder' and not c['recent_tool_results']:
                    return {'actions':[{'op':'write', 'path':'app.py', 'content':f'def f(): return {value}\n'}], 'summary':'implementation', 'status':'continue'}
                return {'actions':[], 'summary':'done', 'status':'done'}
        cfg = read_config(HERE/'config.json')
        cfg['max_calls'] = req['max_calls']
        e = CheckpointEngine(Workspace(self.root, True), M(), cfg, job/'events.jsonl', req)
        v, test = e.work(req['task'], e.s['baseline'], req['test'], 1)
        report = {'workspace':str(self.root), 'calls':e.calls, 'test_argv':req['test'], 'test':test, 'status':'verified' if v == 'done' and test['exit_code'] == 0 else 'incomplete'}
        return job, report, e.s

    def test_two_attempts_real_tests(self):
        j, r, s = self.attempt(1)
        g = self.goals.finish('s', j, r, s, True)
        self.assertEqual(g['state'], 'active')
        self.assertNotEqual(r['test']['exit_code'], 0)
        j, r, s = self.attempt(2)
        g = self.goals.finish('s', j, r, s, True)
        self.assertEqual(g['state'], 'completed')
        self.assertEqual(g['attempts'], 2)
        self.assertGreater(g['calls'], 0)
        self.assertEqual(r['test']['exit_code'], 0)

    def test_wrong_tree_blocks_verified(self):
        j, r, s = self.attempt(2)
        (self.root/'app.py').write_text('def f(): return 5', encoding='utf-8')
        self.assertEqual(self.goals.finish('s', j, r, s, True)['state'], 'blocked')

    def test_test_file_protected(self):
        job = self.base/'j'
        job.mkdir()
        req = self.goals.reserve('s', str(self.root), job)
        e = CheckpointEngine(Workspace(self.root, True), Mock(), read_config(HERE/'config.json'), job/'events.jsonl', req)
        self.assertIn('protected', e.tool({'op':'write', 'path':'test_app.py', 'content':'pass'}, 'coder')['error'])
        self.assertEqual(hashes(self.root)['test_app.py'], self.g['protected']['test_app.py'])

    def test_no_replay_on_restart(self):
        self.goals.reserve('s', str(self.root), self.base/'j')
        g = Goals(self.base/'goals.json')
        self.assertEqual(g.get('s')['state'], 'interrupted')
        self.assertIsNone(g.reserve('s', str(self.root), self.base/'new'))
        g.clear('s')
        self.assertIsNone(g.get('s'))

    def test_no_progress_blocks(self):
        j, r, s = self.attempt(0)
        self.assertEqual(self.goals.finish('s', j, r, s, True)['state'], 'blocked')

    def test_budget_limit(self):
        self.g['max_attempts'] = 1
        j, r, s = self.attempt(1)
        self.assertEqual(self.goals.finish('s', j, r, s, True)['state'], 'budget')

    def test_scope_external_change(self):
        self.assertIsNone(self.goals.reserve('other', str(self.root), self.base/'wrong'))
        self.assertIsNone(self.goals.reserve('s', str(self.base), self.base/'wrong'))
        (self.root/'external.txt').write_text('new', encoding='utf-8')
        self.assertIsNone(self.goals.reserve('s', str(self.root), self.base/'j'))
        self.assertEqual(self.g['state'], 'blocked')

    def test_goal_commands_and_idle_launch(self):
        a = App(self.base/'app', False)
        self.addCleanup(a.closed.set)
        r = Path(a.new_project('test'))
        (r/'test_x.py').write_text('import unittest', encoding='utf-8')
        a.dispatch('send', {'prompt':'/goal Build app', 'source':'local', 'access':'workspace', 'terminal':True, 'auto_push':False, 'test':self.req['test']})
        self.assertEqual(a.state()['goal']['state'], 'active')
        a.dispatch('send', {'prompt':'/goal pause'})
        self.assertFalse(a.goal_tick())
        a.dispatch('send', {'prompt':'/goal resume'})
        with patch.object(a, 'launch') as launch:
            self.assertTrue(a.goal_tick())
            self.assertEqual(launch.call_args.args[0], 'run')
            self.assertFalse(launch.call_args.args[1]['auto_push'])

    def test_context_rank_and_invalidation(self):
        (self.root/'camera.py').write_text('def camera_init():\n return "camera init resolution"\n', encoding='utf-8')
        (self.root/'.env').write_text('camera init secret', encoding='utf-8')
        idx = Index(self.root)
        r = idx.search('camera init', hashes(self.root))
        self.assertEqual(r['matches'][0]['path'], 'camera.py')
        self.assertNotIn('.env', str(r))
        (self.root/'camera.py').write_text('def changed(): pass', encoding='utf-8')
        r = idx.search('changed', hashes(self.root))
        self.assertIn('changed', r['matches'][0]['text'])
        self.assertNotIn('resolution', str(r))

    def test_context_tool_available(self):
        job = self.base/'j'
        job.mkdir()
        req = {**self.req, 'adaptive_harness':True, 'task':'inspect'}
        e = CheckpointEngine(Workspace(self.root), Mock(), read_config(HERE/'config.json'), job/'events.jsonl', req)
        r = e.tool({'op':'search_context', 'query':'test_f'}, 'architect')
        self.assertTrue(r['matches'])
        self.assertIn('snapshot_sha256', r['matches'][0])

    def test_worker_report_and_dispatch_finish(self):
        import contextlib, io
        import worker
        from checkpoint import atomic_json
        a = App(self.base/'desktop', False)
        self.addCleanup(a.closed.set)
        root = Path(a.new_project('integration'))
        (root/'app.py').write_text('def f(): return 0\n', encoding='utf-8')
        (root/'test_app.py').write_text('import unittest\nfrom app import f\nclass T(unittest.TestCase):\n def test_f(self): self.assertEqual(f(),2)\n', encoding='utf-8')
        a.dispatch('send', {'prompt':'/goal Return 2', 'source':'local', 'access':'workspace', 'terminal':True, 'auto_push':False, 'test':self.req['test']})
        job = a.home/'jobs'/'goal_integration'
        job.mkdir()
        req = a.goals.reserve(a.session, str(root), job)
        req.update(op='run', home=str(job), server_port=1)
        class M:
            def preflight(self):
                pass
            def call(self, role, system, context):
                c = json.loads(context)
                if role == 'coder' and not c['recent_tool_results']:
                    return {'actions':[{'op':'write', 'path':'app.py', 'content':'def f(): return 2\n'}], 'summary':'implementation', 'status':'continue'}
                return {'actions':[], 'summary':'done', 'status':'done'}
        atomic_json(job/'request.json', req)
        out = io.StringIO()
        with patch.object(worker, 'Model', return_value=M()), contextlib.redirect_stdout(out):
            worker.main(req)
        report = json.loads((job/'report.json').read_text(encoding='utf-8'))
        self.assertEqual(report['status'], 'verified')
        a.current = {'op':'run', 'job':str(job), 'session':a.session}
        a.finished = True
        p = Mock()
        p.stdout = out.getvalue().splitlines()
        p.wait.return_value = 0
        a.read_worker(p, job)
        self.assertEqual(a.goals.get(a.session)['state'], 'completed')
        self.assertIn('completed', a.selected()['messages'][-1]['text'])
