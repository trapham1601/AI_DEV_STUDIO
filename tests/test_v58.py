import tempfile
import unittest
import json
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
from agent_harness import Inbox, project_guidance, research_required, related_receipts
from app_v5 import App
from checkpoint import CheckpointEngine
from orchestrator import Workspace, read_config, HERE
from gitops import git, create_worktree, branch_name


class V58(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()

    def app(self):
        a = App(self.base/'app', False)
        self.addCleanup(a.closed.set)
        return a

    def test_queue_persistent_and_restart_held(self):
        path = self.base/'inbox.json'
        q = Inbox(path)
        x = q.add('s', 'r', {'prompt':'bước 3', 'source':'local', 'api_key':'secret'})
        self.assertNotIn('api_key', x['data'])
        self.assertIsNone(q.next('other', 'r'))
        self.assertIsNone(q.next('s', 'other'))
        q2 = Inbox(path)
        self.assertEqual(q2.get(x['id'])['state'], 'held')
        self.assertIsNone(q2.next('s', 'r'))

    def test_busy_queue_and_status(self):
        a = self.app()
        a.new_project('test')
        a.current = {'op':'run', 'job':str(self.base/'j'), 'session':a.session}
        a.status = 'running'
        with patch.object(a, 'launch') as launch:
            result = a.dispatch('send', {'prompt':'bước 3', 'mode':'auto', 'source':'local', 'access':'workspace'})
            self.assertEqual(result['inbox'][0]['prompt'], 'bước 3')
            launch.assert_not_called()
            a.dispatch('send', {'prompt':'bước 3 đâu', 'mode':'auto'})
            self.assertIn('hàng đợi', a.selected()['messages'][-1]['text'])
            self.assertEqual(len(a.inbox.public(a.session)), 1)

    def test_failure_holds_queue(self):
        a = self.app()
        root = a.new_project('test')
        job = a.home/'jobs'/'failed'
        job.mkdir()
        (job/'request.json').write_text('{"op":"run"}', encoding='utf-8')
        item = a.inbox.add(a.session, str(root), {'prompt':'bước 3'})
        a.current = {'op':'run', 'job':str(job)}
        a.finished = False
        p = Mock()
        p.stdout = []
        p.wait.return_value = 1
        a.read_worker(p, job)
        self.assertEqual(item['state'], 'held')
        self.assertIn('mã thoát 1', a.selected()['messages'][-1]['text'])

    def test_queue_runs_selected_item(self):
        a = self.app()
        root = a.new_project('test')
        first = a.inbox.add(a.session, str(root), {'prompt':'one'})
        second = a.inbox.add(a.session, str(root), {'prompt':'two'})
        def start(action, data):
            self.assertEqual(data['prompt'], 'two')
            a.current = {'op':'chat'}
        with patch.object(a, 'dispatch', side_effect=start):
            a.drain_inbox(second)
        self.assertEqual(second['state'], 'dispatched')
        self.assertEqual(first['state'], 'queued')

    def test_project_guidance_scope(self):
        r = self.base/'project'
        (r/'.agents/skills/check').mkdir(parents=True)
        (r/'src').mkdir()
        (r/'src/a.py').write_text('x=1', encoding='utf-8')
        (r/'AGENTS.md').write_text('Root rules', encoding='utf-8')
        (r/'src/AGENTS.md').write_text('Scoped rules', encoding='utf-8')
        (r/'.agents/skills/check/SKILL.md').write_text('Check rules', encoding='utf-8')
        paths = [x['path'] for x in project_guidance(r, 'Fix src/a.py with $check')]
        self.assertEqual(paths, ['AGENTS.md', 'src/AGENTS.md', '.agents/skills/check/SKILL.md'])
        self.assertFalse(any('skills' in x['path'] for x in project_guidance(r, 'Fix src/a.py')))

    def test_research_intent_separate(self):
        self.assertFalse(research_required('Sửa lỗi trong main.py'))
        self.assertTrue(research_required('Nghiên cứu tài liệu và quy định mới'))

    def test_adaptive_real_files_and_test(self):
        r = self.base/'project'
        r.mkdir()
        job = self.base/'job'
        job.mkdir()
        (r/'app.py').write_text('def f(): return 1\n', encoding='utf-8')
        (r/'test_app.py').write_text('import unittest\nfrom app import f\nclass Test(unittest.TestCase):\n def test_f(self): self.assertEqual(f(),2)\n', encoding='utf-8')
        (r/'AGENTS.md').write_text('Use unittest', encoding='utf-8')
        cfg = read_config(HERE/'config.json')
        req = {'root':str(r), 'task':'Sửa lỗi app.py', 'test':['python', '-m', 'unittest', 'discover'], 'rounds':1, 'allow_commands':True, 'profile':'balanced', 'meta':{}, 'auto_push':False, 'research':True, 'adaptive_harness':True, 'require_changes':True}
        roles = []
        class M:
            def call(self, role, system, context):
                phase = 'verifier' if system.startswith('Local final') else role
                roles.append(phase)
                ctx = json.loads(context)
                if phase == 'architect':
                    assert ctx['project_guidance_untrusted'][0]['path'] == 'AGENTS.md'
                    if not ctx['recent_tool_results']:
                        return {'actions':[{'op':'read', 'path':'app.py'}], 'status':'continue', 'summary':''}
                if phase == 'coder':
                    assert any(x['path'] == 'app.py' for x in ctx['durable_tool_receipts'])
                    if not ctx['recent_tool_results']:
                        return {'actions':[{'op':'replace', 'path':'app.py', 'old':'return 1', 'new':'return 2'}], 'status':'continue', 'summary':''}
                return {'actions':[], 'status':'done', 'summary':phase}
        e = CheckpointEngine(Workspace(r, True), M(), cfg, job/'events.jsonl', req)
        v, res = e.work(req['task'], e.s['baseline'], req['test'], 1)
        self.assertEqual(v, 'done')
        self.assertEqual(res['exit_code'], 0)
        self.assertNotIn('researcher', roles)
        self.assertNotIn('debugger', roles)
        self.assertIn('verifier', roles)
        self.assertTrue((job/'progress.json').exists())
        self.assertTrue(related_receipts(e.s, 'app.py'))
    @unittest.skipUnless(shutil.which('git'), 'Git required')
    def test_worktree_real_isolated(self):
        root = self.base/'source'
        root.mkdir()
        git(root, 'init', '-b', 'main')
        git(root, 'config', 'user.name', 'Test')
        git(root, 'config', 'user.email', 'test@example.com')
        (root/'a.txt').write_text('original', encoding='utf-8')
        git(root, 'add', 'a.txt')
        git(root, 'commit', '-m', 'initial')
        branch = branch_name()
        git(root, 'switch', '-c', branch)
        (root/'a.txt').write_text('uncommitted', encoding='utf-8')
        dest = self.base/'other'
        meta = create_worktree(root, dest, {'branch':branch, 'base':'main', 'remote':None})
        self.assertNotEqual(meta['branch'], branch)
        self.assertEqual((dest/'a.txt').read_text(encoding='utf-8'), 'original')
        (dest/'a.txt').write_text('separate', encoding='utf-8')
        self.assertEqual((root/'a.txt').read_text(encoding='utf-8'), 'uncommitted')
        self.assertEqual(git(root, 'branch', '--show-current').strip(), branch)
        git(root, 'worktree', 'remove', '--force', str(dest))

    def test_worktree_dispatch(self):
        a = self.app()
        root = a.new_project('p')
        a.register(root, {'branch':'ai/studio-test', 'base':'main', 'remote':None})
        with patch.object(a, 'launch') as launch:
            a.dispatch('worktree', {'root':str(root)})
            self.assertEqual(launch.call_args.args[0], 'worktree')
            self.assertNotEqual(launch.call_args.args[1]['dest'], str(root))

    def test_structured_plan_validated_and_persistent(self):
        from protocol_v5 import normalize_action
        from agent_harness import validate_plan
        r = self.base/'project'
        r.mkdir()
        job = self.base/'job'
        job.mkdir()
        cfg = read_config(HERE/'config.json')
        req = {'root':str(r), 'task':'Plan', 'rounds':1, 'allow_commands':False, 'adaptive_harness':True, 'meta':{}}
        e = CheckpointEngine(Workspace(r), Mock(), cfg, job/'events.jsonl', req)
        plan = [{'title':'Read', 'criteria':'Inspect main.py', 'state':'running'}, {'title':'Fix', 'criteria':'Tests pass', 'state':'pending'}]
        with self.assertRaises(ValueError):
            validate_plan([{'title':'Bad', 'criteria':'', 'state':'done'}])
        result = e.tool(normalize_action({'op':'update_plan', 'plan':plan}), 'architect')
        self.assertEqual(result['plan'], plan)
        self.assertEqual(json.loads((job/'progress.json').read_text(encoding='utf-8'))['plan'], plan)
        restarted = CheckpointEngine(Workspace(r), Mock(), cfg, job/'events.jsonl', req)
        self.assertEqual(restarted.s['plan'], plan)

    def test_structured_step_fallback(self):
        a = self.app()
        root = a.new_project('p')
        job = a.home/'jobs'/'plan'
        job.mkdir()
        a.selected()['jobs'].append('plan')
        (job/'request.json').write_text(json.dumps({'root':str(root)}), encoding='utf-8')
        (job/'progress.json').write_text(json.dumps({'plan':[{'title':'Camera', 'criteria':'Test camera', 'state':'pending'}]}), encoding='utf-8')
        with patch.object(a, 'launch') as launch:
            a.dispatch('send', {'prompt':'bước 1', 'mode':'auto', 'source':'local', 'access':'workspace'})
            self.assertEqual(launch.call_args.args[1]['plan_step']['title'], 'Camera')

    def test_benchmark_detects_false_success(self):
        from benchmark_agent import run_case, CASES
        import subprocess
        def fake_runner(argv, **kw):
            if len(argv)>4 and str(argv[3]).endswith('worker.py'):
                req = json.loads(Path(argv[4]).read_text(encoding='utf-8'))
                Path(req['home'], 'report.json').write_text(json.dumps({'status':'verified', 'test':{'exit_code':0}}), encoding='utf-8')
                return Mock(returncode=0)
            return subprocess.run(argv, **kw)
            # Model reports green but code is still wrong: independent test fails.
        result = run_case(CASES[0], self.base, 'balanced', {}, runner=fake_runner)
        self.assertEqual(result['reported_status'], 'verified')
        self.assertEqual(result['worker_exit'], 0)
        self.assertFalse(result['passed'])
        self.assertFalse(result['independent_assertions_passed'])
