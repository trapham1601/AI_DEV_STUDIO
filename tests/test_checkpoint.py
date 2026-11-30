import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from checkpoint import CheckpointEngine, Paused, RecoveryRequired, workspace_lock
from orchestrator import Workspace, read_config, HERE


class Script:
    def __init__(self):
        self.calls = []

    def call(self, role, system, context):
        phase = 'verifier' if system.startswith('Local final') else role
        ctx = json.loads(context)
        self.calls.append(phase)
        if phase == 'coder' and not ctx['recent_tool_results']:
            return {'actions':[{'op':'replace', 'path':'main.py', 'old':'x=1', 'new':'x=2'}, {'op':'write', 'path':'second.py', 'content':'y=3'}], 'status':'continue', 'summary':'two edits'}
        return {'actions':[], 'status':'done', 'summary':phase}


class Crash(BaseException):
    pass


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name).resolve()
        self.root = self.base/'project'
        self.root.mkdir()
        (self.root/'main.py').write_text('x=1\n', encoding="utf-8")
        self.job = self.base/'job'
        self.job.mkdir()
        self.cfg = read_config(HERE/'config.json')
        self.req = {'root':str(self.root), 'task':'change', 'test':None, 'rounds':1, 'allow_commands':True, 'profile':'balanced', 'meta':{}, 'auto_push':False}

    def engine(self, retry=False):
        return CheckpointEngine(Workspace(self.root, True), Script(), self.cfg, self.job/'events.jsonl', self.req, retry)

    def run_engine(self, e):
        return e.work(self.req['task'], e.s['baseline'], self.req['test'], 1)

    def test_pause_mid_batch_no_replay(self):
        e = self.engine()
        real = e.tool
        def stop_after(a, role, official=False):
            result = real(a, role, official)
            if a.get('op') == 'replace':
                e.pause.touch()
            return result
        with patch.object(e, 'tool', side_effect=stop_after):
            with self.assertRaises(Paused):
                self.run_engine(e)
        self.assertEqual(e.s['phase'], 'coder')
        self.assertEqual(e.s['action_index'], 1)
        e.pause.unlink()
        r = self.engine()
        self.assertEqual(self.run_engine(r)[0], 'done')
        self.assertNotIn('architect', r.model.calls)
        self.assertEqual(r.model.calls.count('coder'), 1)
        self.assertEqual((self.root/'second.py').read_text(encoding="utf-8"), 'y=3')
        self.assertEqual(r.calls, 6)

    def test_crash_after_atomic_replace(self):
        e = self.engine()
        real = e.apply_file
        def crash(p):
            real(p)
            raise Crash()
        with patch.object(e, 'apply_file', side_effect=crash):
            with self.assertRaises(Crash):
                self.run_engine(e)
        self.assertIn('x=2', (self.root/'main.py').read_text(encoding="utf-8"))
        r = self.engine()
        self.assertEqual(r.s['pending']['kind'], 'file')
        self.assertEqual(self.run_engine(r)[0], 'done')
        self.assertNotIn('architect', r.model.calls)

    def test_crash_before_atomic_replace(self):
        e = self.engine()
        with patch.object(e, 'apply_file', side_effect=Crash):
            with self.assertRaises(Crash):
                self.run_engine(e)
        self.assertIn('x=1', (self.root/'main.py').read_text(encoding="utf-8"))
        r = self.engine()
        self.assertEqual(self.run_engine(r)[0], 'done')
        self.assertIn('x=2', (self.root/'main.py').read_text(encoding="utf-8"))

    def test_external_change_blocks(self):
        e = self.engine()
        (self.root/'main.py').write_text('external', encoding="utf-8")
        with self.assertRaises(RecoveryRequired):
            self.engine()

    def test_request_change_blocks(self):
        self.engine()
        self.req['task'] = 'other'
        with self.assertRaises(RecoveryRequired):
            self.engine()

    def test_uncertain_command_requires_consent(self):
        self.req['test'] = ['python', '-c', 'print(123)']
        e = self.engine()
        with patch.object(e.ws, 'command', side_effect=Crash):
            with self.assertRaises(Crash):
                self.run_engine(e)
        self.assertEqual(e.s['phase'], 'official_test')
        with self.assertRaises(RecoveryRequired):
            self.engine()
        r = self.engine(True)
        self.assertEqual(self.run_engine(r)[1]['exit_code'], 0)
        self.assertEqual(r.model.calls, ['verifier'])

    def test_completed_command_not_repeated(self):
        self.req['test'] = ['python', '-c', 'print(123)']
        e = self.engine()
        real = e.ws.command
        def cmd(a):
            result = real(a)
            e.pause.touch()
            return result
        with patch.object(e.ws, 'command', side_effect=cmd):
            with self.assertRaises(Paused):
                self.run_engine(e)
        self.assertEqual(e.s['phase'], 'verifier')
        e.pause.unlink()
        r = self.engine()
        with patch.object(r.ws, 'command', side_effect=AssertionError('repeated command')):
            self.assertEqual(self.run_engine(r)[1]['exit_code'], 0)

    def test_completed_state_not_repeated(self):
        e = self.engine()
        self.run_engine(e)
        r = self.engine()
        self.assertEqual(self.run_engine(r)[0], 'done')
        self.assertFalse(r.model.calls)

    def test_lock(self):
        p = self.base/'lock'
        with workspace_lock(p):
            with self.assertRaises(RecoveryRequired):
                with workspace_lock(p):
                    pass

if __name__ == '__main__':
    unittest.main()
