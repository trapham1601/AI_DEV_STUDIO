import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app_v5 import App
from quick_chat import stream_chat, IncompleteReply
from sync_policy import resolve_mode, choose_auto
from gitops import git, commit, sync_verified


class V52Chat(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        self.a = App(self.home, False)

    def test_long_message_saved_no_truncation(self):
        text = 'Tiếng Việt đầy đủ. '*4000
        job = self.home/'jobs'/'j'
        job.mkdir()
        for n in range(0, len(text), 1000):
            self.a.event({'kind':'chat_delta', 'role':'architect', 'text':text[n:n+1000]}, job)
        self.assertEqual(self.a.state()['session']['messages'][-1]['text'], text)
        self.a.event({'kind':'chat_summary', 'role':'architect', 'text':text}, job)
        self.assertEqual(App(self.home, False).selected()['messages'][-1]['text'], text)

    def test_delete_selected_and_migrate(self):
        self.a.msg('user', 'keep')
        self.a.msg('assistant', 'delete1')
        self.a.msg('user', 'delete2')
        x = self.a.selected()
        ids = [m['id'] for m in x['messages']]
        with self.assertRaises(ValueError):
            self.a.dispatch('delete_messages', {'session':'other', 'ids':[ids[0]]})
        self.a.dispatch('delete_messages', {'session':x['id'], 'ids':ids[1:]})
        self.assertEqual([m['text'] for m in App(self.home, False).selected()['messages']], ['keep'])
        # Verify deleted turns do not enter later model context.
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'Question?', 'mode':'chat'})
            self.assertEqual(launch.call_args.args[1]['history'], [{'role':'user', 'content':'keep'}])

    def test_delete_chat_keeps_project_and_jobs(self):
        root = self.a.new_project('Test')
        (root/'main.py').write_text('x=1', encoding="utf-8")
        self.a.msg('user', 'A')
        j = self.home/'jobs'/'j'
        j.mkdir()
        (j/'report.json').write_text('{}', encoding="utf-8")
        self.a.selected()['jobs'].append('j')
        old = self.a.session
        self.a.dispatch('rename_chat', {'id':old, 'title':'Different title'})
        self.assertEqual(self.a.selected()['title'], 'Different title')
        self.a.dispatch('delete_chat', {'id':old})
        self.assertNotEqual(self.a.session, old)
        self.assertTrue((root/'main.py').exists())
        self.assertTrue((j/'report.json').exists())
        self.assertEqual(len(self.a.sessions), 1)

    def test_legacy_message_id_migration(self):
        self.a.msg('user', 'legacy')
        self.a.selected()['messages'][0].pop('id')
        self.a.save()
        b = App(self.home, False)
        self.assertTrue(b.selected()['messages'][0]['id'])
        self.assertEqual(b.selected()['messages'][0]['id'], App(self.home, False).selected()['messages'][0]['id'])

    def test_delete_busy_blocked(self):
        self.a.msg('user', 'hi')
        self.a.proc = object()
        with self.assertRaises(ValueError):
            self.a.dispatch('delete_chat', {'id':self.a.session})

    def test_continue_when_length(self):
        def packet(text, reason):
            return io.BytesIO((json.dumps({'message':{'content':text}, 'done':True, 'done_reason':reason})+'\n').encode())
        chunks = []
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect = [packet('Phần 1. ', 'length'), packet('Phần 2.', 'stop')]
            result = stream_chat(1234, 'gemma3:4b', 'test', [], 'vi', False, chunks.append)
            self.assertEqual(result, 'Phần 1. Phần 2.')
            self.assertEqual(chunks, ['Phần 1. ', 'Phần 2.'])
            self.assertEqual(opener.return_value.open.call_count, 2)
            payload = json.loads(opener.return_value.open.call_args.args[0].data)
            self.assertEqual(payload['messages'][2]['content'], 'Phần 1. ')
            self.assertGreater(payload['options']['num_predict'], 512)

    def test_exhausted_continuation_explicit(self):
        def packet():
            return io.BytesIO(b'{"message":{"content":"a"},"done":true,"done_reason":"length"}\n')
        chunks = []
        with patch('urllib.request.build_opener') as op:
            op.return_value.open.side_effect = [packet(), packet()]
            with self.assertRaises(IncompleteReply):
                stream_chat(1234, 'gemma3:4b', 'test', [], 'vi', False, chunks.append, max_parts=2)
        self.assertEqual(chunks, ['a', 'a'])

    def test_manual_continue_appends_same_message(self):
        self.a.msg('user', 'Question')
        self.a.msg('architect', 'Part one ', incomplete=True)
        m = self.a.selected()['messages'][-1]
        job = self.home/'jobs'/'j'
        job.mkdir()
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'Continue response', 'mode':'chat', 'continue_id':m['id'], 'role':'architect'})
            req = launch.call_args.args[1]
            self.assertEqual(req['continue_id'], m['id'])
            self.assertIn('Question', req['prompt'])
            self.assertEqual(len(self.a.selected()['messages']), 2)
        self.a.current = {'continue_id':m['id']}
        self.a.continue_base = m['text']
        self.a.partial = {**m, 'streaming':True}
        self.a.event({'kind':'chat_delta', 'role':'architect', 'text':'Part two'}, job)
        self.assertEqual(len(self.a.state()['session']['messages']), 2)
        self.assertEqual(self.a.state()['session']['messages'][-1]['text'], 'Part one Part two')
        self.a.event({'kind':'chat_summary', 'role':'architect', 'text':'Part two'}, job)
        self.assertEqual(len(self.a.selected()['messages']), 2)
        self.assertEqual(self.a.selected()['messages'][-1]['text'], 'Part one Part two')
        self.assertFalse(self.a.selected()['messages'][-1]['incomplete'])

    def test_sync_modes_and_explicit_user_command(self):
        self.a.new_project('proj')
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'Hãy sửa lỗi rồi ghi đè lên main', 'mode':'auto', 'access':'workspace', 'sync_mode':'branch'})
            req = launch.call_args.args[1]
            self.assertEqual(req['sync_mode'], 'main')
            self.assertTrue(req['auto_push'])
            self.assertTrue(req['auto_test'])
        self.a.dispatch('sync_preference', {'mode':'auto'})
        self.assertEqual(App(self.home, False).settings['sync_mode'], 'auto')
        for text, result in [('Hãy ghi đè lên main', 'main'), ('Lưu dưới dạng rẽ nhánh', 'branch'), ('AI quyết định main hay branch', 'auto'), ('Không ghi đè main', None), ('Có nên ghi đè main?', None), ('Giải thích ghi đè main', None)]:
            self.assertEqual(resolve_mode(text), result, text)

    def test_auto_gate(self):
        report = {'status':'verified', 'test':{'exit_code':0}, 'test_argv':['python', '-m', 'unittest'], 'changes':{'modified':['main.py'], 'added':[], 'deleted':[]}}
        self.assertEqual(choose_auto(report, 'main', 'old', True, 'main'), 'main')
        self.assertEqual(choose_auto(report, 'branch', 'old', True, 'main'), 'branch')
        self.assertEqual(choose_auto(report, 'main', 'old', False, 'main'), 'branch')
        self.assertEqual(choose_auto(report, 'main', 'old', True, 'main', 'master'), 'branch')
        report['changes']['modified'] = ['.github/workflows/build.yml']
        self.assertEqual(choose_auto(report, 'main', 'old', True, 'main'), 'branch')
        report['changes']['modified'] = ['main.py']
        report['test_argv'] = ['python', '-c', 'pass']
        self.assertEqual(choose_auto(report, 'main', 'old', True, 'main'), 'branch')


class V52Git(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name).resolve()
        self.remote = self.base/'remote.git'
        self.root = self.base/'workspace'
        self.remote.mkdir()
        self.root.mkdir()
        git(self.remote, 'init', '--bare', '-b', 'main')
        git(self.root, 'init', '-b', 'main')
        git(self.root, 'config', 'user.name', 'Studio Test')
        git(self.root, 'config', 'user.email', 'test@example.invalid')
        (self.root/'main.py').write_text('old', encoding="utf-8")
        git(self.root, 'add', 'main.py')
        git(self.root, 'commit', '-m', 'old')
        self.old = git(self.root, 'rev-parse', 'HEAD').strip()
        git(self.root, 'remote', 'add', 'origin', self.remote.as_uri())
        git(self.root, 'push', 'origin', 'main')
        git(self.root, 'switch', '-c', 'ai/studio-test')
        self.meta = {'remote':self.remote.as_uri(), 'branch':'ai/studio-test', 'base':'main', 'start_commit':self.old}
        self.report = {'status':'verified', 'test':{'exit_code':0}, 'test_argv':['python', '-m', 'unittest'], 'changes':{'modified':['main.py'], 'added':[], 'deleted':[]}}
        self.guard = patch('gitops.github_url', side_effect=lambda x:x)
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def change(self):
        (self.root/'main.py').write_text('new', encoding="utf-8")
        commit(self.root, self.meta, 'new')
        return git(self.root, 'rev-parse', 'HEAD').strip()

    def test_main_backup_exact_tree_divergence(self):
        head = self.change()
        other = self.base/'other'
        git(self.base, 'clone', str(self.remote), str(other))
        git(other, 'config', 'user.name', 'Other')
        git(other, 'config', 'user.email', 'other@example.invalid')
        (other/'extra.txt').write_text('remote only', encoding="utf-8")
        git(other, 'add', 'extra.txt')
        git(other, 'commit', '-m', 'other change')
        git(other, 'push', 'origin', 'main')
        old = git(other, 'rev-parse', 'HEAD').strip()
        r = sync_verified(self.root, self.meta, 'main', self.report)
        self.assertEqual(r['target'], 'main')
        self.assertTrue(r['backup'].startswith('ai/backup-main-'))
        self.assertEqual(git(self.remote, 'rev-parse', 'refs/heads/'+r['backup']).strip(), old)
        self.assertEqual(git(self.remote, 'rev-parse', 'main^{tree}').strip(), git(self.root, 'rev-parse', head+'^{tree}').strip())
        git(self.remote, 'merge-base', '--is-ancestor', old, 'main')
        git(self.remote, 'merge-base', '--is-ancestor', head, 'main')

    def test_branch_and_auto(self):
        head = self.change()
        r = sync_verified(self.root, self.meta, 'auto', self.report, 'branch')
        self.assertEqual(r['target'], self.meta['branch'])
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)
        self.assertEqual(git(self.remote, 'rev-parse', self.meta['branch']).strip(), head)
        r = sync_verified(self.root, self.meta, 'auto', self.report, 'main')
        self.assertEqual(r['target'], 'main')
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), head)

    def test_auto_main_rejected_falls_back_to_branch(self):
        head = self.change()
        real = git
        def fail(root, *args, **kwargs):
            if args[:2] == ('push', '--atomic'):
                raise RuntimeError('Protected branch')
            return real(root, *args, **kwargs)
        with patch('gitops.git', side_effect=fail):
            r = sync_verified(self.root, self.meta, 'auto', self.report, 'main')
        self.assertEqual(r['target'], self.meta['branch'])
        self.assertIn('fallback', r)
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)
        self.assertEqual(git(self.remote, 'rev-parse', self.meta['branch']).strip(), head)

    def test_auto_unreviewed_cumulative_changes_stay_branch(self):
        self.change()
        (self.root/'extra.py').write_text('x=1', encoding="utf-8")
        commit(self.root, self.meta, 'more')
        r = sync_verified(self.root, self.meta, 'auto', self.report, 'main')
        self.assertEqual(r['target'], self.meta['branch'])
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)

    def test_failed_tests_refused(self):
        self.change()
        self.report['test']['exit_code'] = 1
        with self.assertRaises(ValueError):
            sync_verified(self.root, self.meta, 'main', self.report)
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)

    def test_concurrent_remote_update_lease_blocks(self):
        self.change()
        other = self.base/'other'
        git(self.base, 'clone', self.remote.as_uri(), str(other))
        git(other, 'config', 'user.name', 'Other')
        git(other, 'config', 'user.email', 'other@example.invalid')
        (other/'later.txt').write_text('race', encoding="utf-8")
        git(other, 'add', 'later.txt')
        git(other, 'commit', '-m', 'race')
        new = git(other, 'rev-parse', 'HEAD').strip()
        real = git
        def racing(root, *args, **kwargs):
            if args[:2] == ('push', '--atomic'):
                real(other, 'push', 'origin', 'main')
            return real(root, *args, **kwargs)
        with patch('gitops.git', side_effect=racing):
            with self.assertRaises(RuntimeError):
                sync_verified(self.root, self.meta, 'main', self.report)
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), new)
        self.assertNotIn('ai/backup-main-', git(self.remote, 'branch', '--list'))

    def test_rejected_atomic_push_leaves_main(self):
        self.change()
        real = git
        def fail(root, *args, **kwargs):
            if args[:2] == ('push', '--atomic'):
                raise RuntimeError('Protected branch rejected')
            return real(root, *args, **kwargs)
        with patch('gitops.git', side_effect=fail):
            with self.assertRaises(RuntimeError):
                sync_verified(self.root, self.meta, 'main', self.report)
        self.assertEqual(git(self.remote, 'rev-parse', 'main').strip(), self.old)

if __name__ == '__main__':
    unittest.main()
