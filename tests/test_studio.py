import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from gitops import git, prepare, commit, push, review, github_url
from worker import main
from tests.test_orchestrator import MockModel


class GitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.src = self.base/'src'
        self.src.mkdir()
        git(self.src, 'init', '-b', 'main')
        git(self.src, 'config', 'user.name', 'Studio test')
        git(self.src, 'config', 'user.email', 'studio@example.invalid')
        (self.src/'main.py').write_text('return 1\n', encoding="utf-8")
        git(self.src, 'add', 'main.py')
        git(self.src, 'commit', '-m', 'initial')
        git(self.src, 'remote', 'add', 'origin', 'https://github.com/example/demo.git')

    def workspace(self):
        dest = self.base/'workspace'
        meta = prepare(str(self.src), dest)
        git(dest, 'config', 'user.name', 'Studio test')
        git(dest, 'config', 'user.email', 'studio@example.invalid')
        return dest, meta

    def test_isolated_commit(self):
        dest, meta = self.workspace()
        (dest/'main.py').write_text('return 2\n', encoding="utf-8")
        (dest/'new.py').write_text('x=2\n', encoding="utf-8")
        self.assertIn('new.py', review(dest))
        commit(dest, meta, 'update')
        self.assertEqual(git(dest, 'status', '--porcelain'), '')
        self.assertEqual(git(self.src, 'branch', '--show-current').strip(), 'main')
        self.assertEqual((self.src/'main.py').read_text(encoding="utf-8"), 'return 1\n')
        self.assertTrue(meta['branch'].startswith('ai/studio-'))

    def test_dirty_source_refused(self):
        (self.src/'main.py').write_text('changed', encoding="utf-8")
        with self.assertRaises(ValueError):
            prepare(str(self.src), self.base/'workspace')

    def test_branch_guard(self):
        dest, meta = self.workspace()
        git(dest, 'switch', 'main')
        with self.assertRaises(ValueError):
            commit(dest, meta, 'bad')

    def test_remote_guard(self):
        dest, meta = self.workspace()
        git(dest, 'remote', 'set-url', '--push', 'origin', 'https://github.com/example/other.git')
        with self.assertRaises(ValueError):
            push(dest, meta)

    def test_secret_guard(self):
        dest, meta = self.workspace()
        (dest/'secret.txt').write_text('-----BEGIN PRIVATE KEY-----', encoding="utf-8")
        with self.assertRaises(ValueError):
            commit(dest, meta, 'bad')
        self.assertEqual(git(dest, 'diff', '--cached', '--name-only'), '')

    def test_url_guard(self):
        for u in ['https://token@github.com/a/b', 'https://evil.com/a/b', 'file:///tmp/a']:
            with self.assertRaises(ValueError):
                github_url(u)

    def test_push_refspec(self):
        dest, meta = self.workspace()
        import gitops
        real = gitops.git
        calls = []
        def fake(root, *args, **kwargs):
            if args[0] == 'push':
                calls.append(args)
                return 'OK'
            return real(root, *args, **kwargs)
        with patch('gitops.git', side_effect=fake):
            self.assertEqual(push(dest, meta), 'OK')
        self.assertEqual(calls[0][-1], 'HEAD:refs/heads/'+meta['branch'])
        self.assertNotIn('--force', calls[0])

    def test_delete_commit(self):
        dest, meta = self.workspace()
        (dest/'main.py').unlink()
        commit(dest, meta, 'delete')
        self.assertEqual(git(dest, 'status', '--porcelain'), '')


class WorkerTests(unittest.TestCase):
    def test_verified_and_auto_push(self):
        from contextlib import nullcontext
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)/'project'
            root.mkdir()
            (root/'main.py').write_text('def answer():\n    return 1\n', encoding="utf-8")
            (root/'verify.py').write_text('from main import answer\nassert answer()==2\n', encoding="utf-8")
            job = Path(td)/'job'
            model = MockModel()
            model.preflight = lambda:None
            req = {'op':'run', 'home':str(job), 'profile':'balanced', 'root':str(root), 'task':'fix answer', 'rounds':1, 'test':['python', 'verify.py'], 'allow_commands':True, 'auto_push':True, 'meta':{}}
            with patch('worker.local_server', return_value=nullcontext(('ollama', 12345, {}))), patch('worker.Model', return_value=model), patch('worker.commit') as c, patch('worker.verified_branch_push', return_value={'target':'ai/studio-test', 'commit':'a'*40, 'remote_verified':True}) as p:
                main(req)
                c.assert_called_once()
                p.assert_called_once()
            self.assertEqual(json.loads((job/'report.json').read_text(encoding="utf-8"))['status'], 'verified')

    def test_no_test_no_auto_push(self):
        from contextlib import nullcontext
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)/'project'
            root.mkdir()
            (root/'main.py').write_text('def answer():\n    return 1\n', encoding="utf-8")
            (root/'verify.py').write_text('from main import answer\nassert answer()==2\n', encoding="utf-8")
            job = Path(td)/'job'
            model = MockModel()
            model.preflight = lambda:None
            req = {'op':'run', 'home':str(job), 'profile':'balanced', 'root':str(root), 'task':'fix answer', 'rounds':1, 'test':None, 'allow_commands':True, 'auto_push':True, 'meta':{}}
            with patch('worker.local_server', return_value=nullcontext(('ollama', 12345, {}))), patch('worker.Model', return_value=model), patch('worker.verified_branch_push', return_value={'target':'ai/studio-test', 'commit':'a'*40, 'remote_verified':True}) as p:
                main(req)
                p.assert_not_called()
            self.assertEqual(json.loads((job/'report.json').read_text(encoding="utf-8"))['status'], 'reviewed_unverified')

if __name__ == '__main__':
    unittest.main()
