import json
import tempfile
import unittest
import shutil
import threading
from pathlib import Path
from unittest.mock import Mock
from checkpoint import CheckpointEngine, Paused
from orchestrator import Workspace, read_config, HERE
from steering import submit
from diff_review import public_hunks, revert_hunk
from gitops import git
from app_v5 import App


class V59(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root/'project'
        self.project.mkdir()
        self.job = self.root/'job'
        self.job.mkdir()
        self.req = {'root':str(self.project), 'task':'Original goal', 'rounds':1, 'allow_commands':True, 'adaptive_harness':True, 'require_changes':True, 'meta':{}, 'test':['python', '-m', 'unittest', 'discover']}
        self.cfg = read_config(HERE/'config.json')

    def engine(self, m):
        return CheckpointEngine(Workspace(self.project, True), m, self.cfg, self.job/'events.jsonl', self.req)

    def test_steer_discards_stale_actions_and_retests(self):
        (self.project/'test_app.py').write_text('import unittest\nfrom app import f\nclass Test(unittest.TestCase):\n def test_f(self): self.assertEqual(f(),2)\n', encoding='utf-8')
        (self.project/'app.py').write_text('def f(): return 0\n', encoding='utf-8')
        calls = []
        steered = False
        class M:
            def call(_, role, system, context):
                nonlocal steered
                c = json.loads(context)
                calls.append(c['task'])
                if role == 'coder' and not steered:
                    steered = True
                    submit(self.job, 'Return 2 instead')
                    return {'actions':[{'op':'write', 'path':'stale.txt', 'content':'wrong'}], 'summary':'old', 'status':'continue'}
                if role == 'coder' and not c['recent_tool_results']:
                    assert 'Return 2 instead' in c['task']
                    return {'actions':[{'op':'write', 'path':'app.py', 'content':'def f(): return 2\n'}], 'summary':'new', 'status':'continue'}
                return {'actions':[], 'summary':'ok', 'status':'done'}
        e = self.engine(M())
        v, result = e.work(self.req['task'], e.s['baseline'], self.req['test'], 1)
        self.assertEqual(v, 'done')
        self.assertEqual(result['exit_code'], 0)
        self.assertFalse((self.project/'stale.txt').exists())
        self.assertIn('Return 2 instead', e.s['effective_task'])
        self.assertEqual(e.calls, len(calls))
        self.assertTrue((self.job/'steer.closed').exists())
        with self.assertRaises(ValueError):
            submit(self.job, 'too late')

    def test_steering_survives_pause(self):
        e = self.engine(Mock())
        entry = submit(self.job, 'New target')
        e.pause.touch()
        with self.assertRaises(Paused):
            e.boundary()
        self.assertTrue((self.job/'steer.json').exists())
        e.pause.unlink()
        e = self.engine(Mock())
        from checkpoint import Steered
        with self.assertRaises(Steered):
            e.boundary()
        self.assertEqual(e.s['steering'][0]['id'], entry['id'])
        self.assertFalse((self.job/'steer.json').exists())
        self.assertEqual(e.s['identity']['task'], 'Original goal')

    def test_parallel_local_reviews(self):
        (self.project/'a.py').write_text('x=1', encoding='utf-8')
        (self.project/'b.py').write_text('x=2', encoding='utf-8')
        barrier = threading.Barrier(2)
        class M:
            def call(_, role, system, context):
                barrier.wait(timeout=3)
                return {'summary':json.loads(context)['sources_untrusted'][0]['content']}
        e = self.engine(M())
        r = e.tool({'op':'delegate_review', 'jobs':[{'role':'coder', 'task':'Inspect A', 'paths':['a.py']}, {'role':'debugger', 'task':'Inspect B', 'paths':['b.py']}]}, 'architect')
        self.assertEqual([x['state'] for x in r['subagents']], ['done', 'done'])
        self.assertEqual(e.calls, 2)
        self.assertEqual(e.s['subagents'][1]['summary'], 'x=2')
        self.assertEqual((self.project/'a.py').read_text(encoding='utf-8'), 'x=1')

    def test_delegate_denies_secret_and_budget(self):
        (self.project/'.env').write_text('SECRET=abc', encoding='utf-8')
        m = Mock()
        e = self.engine(m)
        job = {'op':'delegate_review', 'jobs':[{'role':'coder', 'task':'Inspect', 'paths':['.env']}]}
        self.assertIn('error', e.tool(job, 'architect'))
        m.call.assert_not_called()
        e.s['calls'] = self.cfg['max_calls']
        self.assertIn('budget', e.tool(job, 'architect')['error'])

    def test_steer_dispatch_scoped(self):
        a = App(self.root/'app', False)
        self.addCleanup(a.closed.set)
        a.new_project('demo')
        self.engine(Mock())
        a.current = {'op':'run', 'session':a.session, 'job':str(self.job)}
        a.dispatch('steer', {'text':'new instructions'})
        self.assertTrue((self.job/'steer.json').is_file())
        a.current['session'] = 'different'
        with self.assertRaises(ValueError):
            a.dispatch('steer', {'text':'wrong chat'})
    @unittest.skipUnless(shutil.which('git'), 'Git required')
    def test_revert_only_selected_hunk_and_stale(self):
        root = self.project
        git(root, 'init', '-b', 'main')
        git(root, 'config', 'user.name', 'Test')
        git(root, 'config', 'user.email', 'test@example.com')
        p = root/'a.txt'
        original = ''.join(f'line {i}\n' for i in range(40))
        p.write_text(original, encoding='utf-8')
        git(root, 'add', 'a.txt')
        git(root, 'commit', '-m', 'base')
        p.write_text(original.replace('line 1\n', 'first\n').replace('line 30\n', 'second\n'), encoding='utf-8')
        hs = public_hunks(root)['hunks']
        self.assertEqual(len(hs), 2)
        revert_hunk(root, 'a.txt', hs[0]['id'])
        self.assertEqual(p.read_text(encoding='utf-8'), original.replace('line 30\n', 'second\n'))
        self.assertEqual(git(root, 'diff', '--cached'), '')
        with self.assertRaises(ValueError):
            revert_hunk(root, 'a.txt', hs[1]['id'])
        git(root, 'add', 'a.txt')
        with_staged = git(root, 'diff', '--cached')
        self.assertTrue(with_staged)
        with self.assertRaises(ValueError):
            public_hunks(root)
        self.assertEqual(git(root, 'diff', '--cached'), with_staged)

    def test_real_mcp_stdio(self):
        import sys
        from mcp_local import config, interact
        script = self.root/'server.py'
        script.write_text('''import sys,json
for line in sys.stdin:
 r=json.loads(line);m=r.get('method')
 if 'id' not in r:continue
 if m=='initialize':result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'test','version':'1'}}
 elif m=='tools/list':result={'tools':[{'name':'echo','description':'Echo','inputSchema':{'type':'object'}}]}
 elif m=='tools/call':result={'content':[{'type':'text','text':r['params']['arguments']['text']}]}
 else:result={}
 print(json.dumps({'jsonrpc':'2.0','id':r['id'],'result':result}),flush=True)
''', encoding='utf-8')
        cfg = config('local_echo', [sys.executable, str(script)])
        r = interact(cfg, self.root, 'echo', {'text':'Xin chào'}, timeout=3)
        self.assertTrue(r['ok'])
        self.assertIn('Xin chào', r['output'])
        self.assertEqual(r['tools'][0]['name'], 'echo')
        with self.assertRaises(ValueError):
            interact(cfg, self.root, 'unknown', {}, timeout=3)

    def test_mcp_requires_explicit_approval(self):
        import sys
        a = App(self.root/'app', False)
        self.addCleanup(a.closed.set)
        with self.assertRaises(ValueError):
            a.dispatch('mcp_register', {'name':'example', 'argv':[sys.executable]})
        a.dispatch('mcp_register', {'name':'example', 'argv':[sys.executable], 'confirmed':True})
        self.assertIn('example', a.mcp_servers)
        with self.assertRaises(ValueError):
            a.dispatch('mcp_invoke', {'name':'example', 'tool':'not_discovered', 'arguments':{}, 'confirmed':True})
        a.dispatch('mcp_remove', {'name':'example', 'confirmed':True})
        self.assertNotIn('example', a.mcp_servers)
