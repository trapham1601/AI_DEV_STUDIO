import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import research
from permissions import mode
from checkpoint import CheckpointEngine, RecoveryRequired
from orchestrator import Workspace, read_config, HERE

FULL = {'access_mode':'full', 'research':True, 'allow_commands':True}
URL = 'https://docs.example.com/data.csv'


class PermissionTests(unittest.TestCase):
    def test_full_requires_research_terminal(self):
        for d in ({'access_mode':'full'}, dict(FULL, research=False), dict(FULL, allow_commands=False)):
            with self.assertRaises(ValueError):
                research.permissions(d)
        self.assertTrue(research.permissions(FULL)['full'])

    def test_readonly_invalid_flags(self):
        for k, v in [('allow_commands', True), ('auto_push', True), ('test', ['python', '-V']), ('research_packages', ['x==1'])]:
            with self.assertRaises(ValueError):
                mode({'access_mode':'readonly', k:v})

    def test_legacy_policy_unchanged(self):
        self.assertEqual(research.permissions({'research':True}), {'enabled':True, 'packages':[], 'artifacts':[]})

    def test_full_data_no_manual_allowlist(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = b'hello'
            policy = research.permissions(FULL)
            with patch('research.get', return_value=(URL, 'text/csv', data)):
                result = research.artifact(root, {'url':URL, 'path':'data/source.csv'}, policy)
                self.assertEqual((root/'data/source.csv').read_bytes(), data)
                self.assertFalse(result['hash_matched'])
                self.assertEqual(result['sha256'], hashlib.sha256(data).hexdigest())
                with self.assertRaises(ValueError):
                    research.artifact(root, {'url':URL, 'path':'data/source.csv'}, policy)

    def test_full_hash_and_path_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            policy = research.permissions(FULL)
            with patch('research.get', return_value=(URL, 'text/csv', b'ok')) as g:
                with self.assertRaises(ValueError):
                    research.artifact(root, {'url':URL, 'path':'../x.csv'}, policy)
                with self.assertRaises(PermissionError):
                    research.artifact(root, {'url':URL, 'path':'run.exe'}, policy)
                g.assert_not_called()
                with self.assertRaises(ValueError):
                    research.artifact(root, {'url':URL, 'path':'data.csv', 'sha256':'0'*64}, policy)
                self.assertFalse((root/'data.csv').exists())

    def test_full_install_exact_wheel_no_allowlist(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            exe = root/'.venv'/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            exe.parent.mkdir(parents=True)
            exe.touch()
            metadata = {'urls':[{'packagetype':'bdist_wheel', 'digests':{'sha256':'a'*64}}]}
            ws = MagicMock()
            ws.command.return_value = {'exit_code':0, 'output':''}
            with patch('research.get', return_value=(URL, 'application/json', json.dumps(metadata).encode())):
                self.assertEqual(research.pip_install(root, 'demo==1.0', research.permissions(FULL), ws)['exit_code'], 0)
            self.assertIn('--require-hashes', ws.command.call_args.args[0])
            self.assertIn('--no-deps', ws.command.call_args.args[0])
            self.assertIn('--only-binary=:all:', ws.command.call_args.args[0])
            with self.assertRaises(ValueError):
                research.pip_install(root, 'demo>=1', research.permissions(FULL), ws)

    def engine(self, td, req):
        root = Path(td)/'project'
        root.mkdir(exist_ok=True)
        (root/'main.py').touch(exist_ok=True)
        job = Path(td)/'job'
        job.mkdir(exist_ok=True)
        return CheckpointEngine(Workspace(root, req.get('allow_commands', False)), MagicMock(), read_config(HERE/'config.json'), job/'events.jsonl', dict(root=str(root), task='test', **req))

    def test_readonly_engine_blocks_writes_and_commands(self):
        with tempfile.TemporaryDirectory() as td:
            e = self.engine(td, {'access_mode':'readonly', 'research':True})
            for action in ({'op':'write', 'path':'main.py', 'content':'bad'}, {'op':'delete', 'path':'main.py'}, {'op':'run', 'argv':['python', '-V']}, {'op':'download_file', 'url':URL, 'path':'data.csv'}):
                self.assertIn('Read-only', e.tool(action, 'tester')['error'])
            self.assertEqual((e.ws.root/'main.py').read_text(encoding="utf-8"), '')

    def test_full_tester_tool_allowed_checkpointed(self):
        with tempfile.TemporaryDirectory() as td:
            e = self.engine(td, FULL)
            with patch('research.pip_install', return_value={'exit_code':0}) as pip:
                a = {'op':'install_package', 'package':'demo==1.0'}
                self.assertIn('Only tester', e.tool(a, 'coder')['error'])
                pip.assert_not_called()
                self.assertEqual(e.tool(a, 'tester')['exit_code'], 0)
                self.assertEqual(e.s['pending']['kind'], 'command')
                pip.assert_called_once()
                e.finish_tool({'exit_code':0})
                e.save()
            self.assertTrue(self.engine(td, FULL).policy['full'])
            with self.assertRaises(RecoveryRequired):
                self.engine(td, {'research':True, 'allow_commands':True})
if __name__ == '__main__':
    unittest.main()
