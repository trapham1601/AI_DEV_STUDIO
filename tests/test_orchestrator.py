import tempfile
import unittest
import sys
from unittest.mock import patch
from orchestrator import Model, http
from pathlib import Path
from orchestrator import Workspace, Engine, copy_project, hashes, diff, safe, read_config, HERE


class MockModel:
    def __init__(self):
        self.count = {}

    def call(self, role, system, context):
        name = 'verifier' if system.startswith('Local final') else role
        n = self.count.get(name, 0)
        self.count[name] = n+1
        action={
          'architect':{'op':'read','path':'main.py'},
          'coder':{'op':'replace','path':'main.py','old':'return 1','new':'return 2'},
          'debugger':{'op':'read','path':'main.py'},
          'tester':{'op':'run','argv':['python','verify.py']},
          'verifier':{'op':'read','path':'main.py'},
        }[name]
        return {'actions':[action] if n == 0 else [], 'status':'continue' if n == 0 else 'done', 'summary':name}


class Tests(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base/'src'
            src.mkdir()
            dst = base/'copy'
            (src/'main.py').write_text('def answer():\n    return 1\n', encoding="utf-8")
            (src/'verify.py').write_text('from main import answer\nassert answer()==2\n', encoding="utf-8")
            (src/'.env').write_text('SECRET=xyz', encoding="utf-8")
            copy_project(src, dst)
            self.assertFalse((dst/'.env').exists())
            before = hashes(dst)
            eng = Engine(Workspace(dst, True), MockModel(), read_config(HERE/'config.json'), base/'log.jsonl')
            verdict, test = eng.work('fix answer', before, ['python', 'verify.py'], 2)
            self.assertEqual(verdict, 'done')
            self.assertEqual(test['exit_code'], 0, test['output'])
            self.assertEqual(diff(before, hashes(dst))['modified'], ['main.py'])
            self.assertIn('return 1', (src/'main.py').read_text(encoding="utf-8"))
            self.assertEqual(eng.calls, 10)

    def test_workspace_path_alias(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            root = base/'workspace'
            root.mkdir()
            (root/'nested').mkdir()
            (root/'main.py').write_text('x=1', encoding='utf-8')
            alias = root/'nested'/'..'
            ws = Workspace(alias, True)
            self.assertEqual(ws.root, root)
            self.assertEqual(safe(alias, 'main.py'), root/'main.py')
            self.assertEqual(ws.action({'op':'read', 'path':'main.py'}, 'architect')['content'], 'x=1')
            ws.action({'op':'replace', 'path':'main.py', 'old':'x=1', 'new':'x=2'}, 'coder')
            result = ws.command(['python', '-c', 'from main import x; assert x==2'])
            self.assertEqual(result['exit_code'], 0, result['output'])
            with self.assertRaises(ValueError):
                safe(alias, '../outside.py')
    @unittest.skipUnless(sys.platform == 'win32', 'Windows 8.3 alias test')
    def test_windows_short_path(self):
        import ctypes
        with tempfile.TemporaryDirectory(prefix='Studio long name ') as td:
            root = Path(td).resolve()
            (root/'main.py').write_text('x=1', encoding='utf-8')
            buf = ctypes.create_unicode_buffer(32768)
            n = ctypes.windll.kernel32.GetShortPathNameW(str(root), buf, len(buf))
            if not n or n >= len(buf) or Path(buf.value) == root:
                self.skipTest('8.3 aliases not available on this volume')
            ws = Workspace(Path(buf.value))
            self.assertEqual(ws.root, root)
            self.assertEqual(ws.action({'op':'read', 'path':'main.py'}, 'architect')['content'], 'x=1')
            ws.action({'op':'replace', 'path':'main.py', 'old':'x=1', 'new':'x=2'}, 'coder')
            self.assertEqual((root/'main.py').read_text(encoding='utf-8'), 'x=2')

    def test_limits(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            ws = Workspace(root)
            for p in ['../outside', '.env', '/tmp/no', 'file:ads']:
                with self.assertRaises(ValueError):
                    safe(root, p)
            with self.assertRaises(PermissionError):
                ws.action({'op':'write', 'path':'x', 'content':'a'}, 'architect')
            with self.assertRaises(PermissionError):
                ws.action({'op':'run', 'argv':['python', '-V']}, 'tester')
            ws.action({'op':'write', 'path':'x', 'content':'aa aa'}, 'coder')
            with self.assertRaises(ValueError):
                ws.action({'op':'replace', 'path':'x', 'old':'aa', 'new':'b'}, 'coder')

    def test_failed_test(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            ws = Workspace(root, True)
            self.assertEqual(ws.command(['python', '-c', 'raise SystemExit(3)'])['exit_code'], 3)

    def test_cloud_model_rejected(self):
        cfg = read_config(HERE/'config.json')
        cfg['models']['coder'] = 'kimi-k3.1-pro:cloud'
        with self.assertRaises(ValueError):
            Model(cfg, 11434)

    def test_local_protocol_and_switch(self):
        cfg = read_config(HERE/'config.json')
        cfg['cpu_only'] = True
        model = Model(cfg, 11434)
        with patch('orchestrator.http', return_value={'message':{'content':'{"ok":true}'}}) as call:
            self.assertTrue(model.call('architect', 'sys', 'user')['ok'])
            model.call('coder', 'sys', 'user')
            self.assertEqual(call.call_count, 3)
            self.assertEqual(call.call_args_list[1].args[2]['keep_alive'], 0)
            self.assertEqual(call.call_args.args[:2], (11434, '/api/chat'))
            self.assertEqual(call.call_args.args[2]['options']['num_gpu'], 0)
            self.assertEqual(call.call_args.args[2]['format'], 'json')

    def test_missing_or_remote_model(self):
        cfg = read_config(HERE/'config.json')
        model = Model(cfg, 11434)
        with patch('orchestrator.http', return_value={'models':[]}):
            with self.assertRaises(RuntimeError):
                model.preflight()
        tags = {'models':[{'name':n, 'size':100} for n in cfg['models'].values()]}
        with patch('orchestrator.http', side_effect=[tags, {'remote_host':'example.com'}]):
            with self.assertRaises(RuntimeError):
                model.preflight()

    def test_invalid_endpoint(self):
        with self.assertRaises(ValueError):
            http(11434, 'https://example.com')
        with self.assertRaises(ValueError):
            http(0, '/api/chat')
if __name__ == '__main__':
    unittest.main()
