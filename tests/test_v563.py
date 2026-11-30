"""Regression tests for the observed misleading Auto Push status."""
import tempfile
import unittest
import json
import contextlib
import io
from pathlib import Path
from unittest.mock import patch
from app_v5 import App
from gitops import git, verified_branch_push, live_sync_status, status_text
from worker import main


class SyncRealGit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.remote = base/'remote.git'
        self.remote.mkdir()
        git(self.remote, 'init', '--bare', '-b', 'main')
        self.app = App(base/'studio', False)
        self.root = self.app.new_project('Smarthome')
        git(self.root, 'init', '-b', 'main')
        git(self.root, 'config', 'user.name', 'Test')
        git(self.root, 'config', 'user.email', 'test@example.invalid')
        (self.root/'main.py').write_text('x=1\n', encoding='utf-8')
        (self.root/'test_main.py').write_text('import unittest\nimport main\nclass T(unittest.TestCase):\n def test_value(self): self.assertEqual(main.x,2)\n', encoding='utf-8')
        git(self.root, 'add', '.')
        git(self.root, 'commit', '-m', 'base')
        self.old = git(self.root, 'rev-parse', 'HEAD').strip()
        git(self.root, 'remote', 'add', 'origin', self.remote.as_uri())
        git(self.root, 'push', 'origin', 'main')
        git(self.root, 'switch', '-c', 'ai/studio-test')
        self.meta = {'remote':self.remote.as_uri(), 'branch':'ai/studio-test', 'base':'main', 'start_commit':self.old}
        self.app.register(self.root, self.meta)
        with (self.root/'.git/info/exclude').open('a', encoding='utf-8') as f:
            f.write('\n__pycache__/\n')
        guard = patch('gitops.github_url', side_effect=lambda x:x)
        guard.start()
        self.addCleanup(guard.stop)

    def test_new_branch_without_code_is_not_new_revision(self):
        info = verified_branch_push(self.root, self.meta)
        self.assertTrue(info['remote_verified'])
        self.assertEqual(info['commit'], self.old)
        live = live_sync_status(self.root, self.meta)
        self.assertEqual(live['branch_sha'], live['main_sha'])
        self.assertIn('không có commit mới', status_text(live))
        self.assertFalse(verified_branch_push(self.root, self.meta)['ref_changed'])

    def test_success_exit_without_remote_update_is_failure(self):
        with patch('gitops.push', return_value='Success'):
            with self.assertRaisesRegex(RuntimeError, 'SHA'):
                verified_branch_push(self.root, self.meta)

    def test_dirty_workspace_never_report_fully_synced(self):
        verified_branch_push(self.root, self.meta)
        (self.root/'main.py').write_text('x=2\n', encoding='utf-8')
        self.assertIn('Còn thay đổi cục bộ', status_text(live_sync_status(self.root, self.meta)))

    def test_auto_push_worker_real_commit_and_remote(self):
        class Fake:
            wrote = False
            def preflight(self):
                pass
            def call(self, role, *args):
                if role == 'coder' and not self.wrote:
                    self.wrote = True
                    return {'actions':[{'op':'replace', 'path':'main.py', 'old':'x=1', 'new':'x=2'}], 'summary':'', 'status':'continue'}
                return {'actions':[], 'summary':'done', 'status':'done'}
        job = self.app.home/'jobs'/'auto'
        req = {**self.app.request({'auto_push':True, 'research':False, 'access':'workspace', 'test':['python', '-m', 'unittest', 'discover']}), 'op':'run', 'home':str(job), 'task':'fix x', 'rounds':1}
        with patch('worker.local_server', return_value=contextlib.nullcontext(('ollama', 12345, {}))), patch('worker.Model', return_value=Fake()), patch('worker.auto_prepare', return_value=self.meta), contextlib.redirect_stdout(io.StringIO()):
            main(req)
        report = json.loads((job/'report.json').read_text(encoding='utf-8'))
        self.assertEqual(report['status'], 'verified')
        self.assertEqual(report['sync'], 'pushed')
        self.assertEqual(report['sync_details']['task_changes'], 1)
        self.assertTrue(report['sync_details']['remote_verified'])
        self.assertEqual(git(self.remote, 'show', 'ai/studio-test:main.py').strip(), 'x=2')
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)

    def test_status_followup_does_not_launch_ai(self):
        with patch.object(self.app, 'launch') as launch:
            self.app.dispatch('send', {'prompt':'trước khi vào bước 3 thì 2 bước trên bạn đã đồng bộ lên github chưa', 'mode':'auto'})
            self.assertEqual(launch.call_args.args[0], 'git_status')
            self.app.dispatch('send', {'prompt':'đã thử lại chưa', 'mode':'auto'})
            self.assertEqual(launch.call_args.args[0], 'git_status')

    def test_legacy_receipt_cannot_claim_success(self):
        job = self.app.home/'jobs'/'old'
        job.mkdir()
        self.app.selected()['jobs'].append('old')
        (job/'request.json').write_text(json.dumps({'op':'run', 'root':str(self.root)}), encoding='utf-8')
        (job/'report.json').write_text(json.dumps({'sync':'pushed'}), encoding='utf-8')
        (job/'push-success.json').write_text('{}', encoding='utf-8')
        self.assertIn('Chưa xác nhận', self.app.answer_status('git'))

    def test_newer_failed_job_does_not_use_older_success(self):
        for j, r in [('001', {'sync':'pushed', 'sync_details':{'target':'main', 'commit':self.old, 'remote_verified':True}}), ('002', {'sync':'blocked: test failed'})]:
            job = self.app.home/'jobs'/j
            job.mkdir()
            self.app.selected()['jobs'].append(j)
            (job/'request.json').write_text(json.dumps({'op':'run', 'root':str(self.root)}), encoding='utf-8')
            (job/'report.json').write_text(json.dumps(r), encoding='utf-8')
        self.assertIn('blocked: test failed', self.app.answer_status('git'))
if __name__ == '__main__':
    unittest.main()
