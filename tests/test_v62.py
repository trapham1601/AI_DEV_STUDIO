import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app_v5 import App
from verify_project import verification_intent, discover, execute, render
from worker import main

PROMPT = 'tự thử nghiệm build và test mã nguồn này'


class V62(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        self.a = App(self.home/'app', False)
        self.addCleanup(self.a.closed.set)
        self.root = self.a.new_project('Smarthome')

    def test_exact_prompt_routes_to_real_verification(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'source':'hybrid', 'access':'full', 'full_confirmed':True, 'auto_push':True})
            op, req = launch.call_args.args
            self.assertEqual(op, 'verify_project')
            self.assertEqual(req['root'], str(self.root))
            self.assertEqual(req['verification_mode'], 'both')
            self.assertNotIn('auto_push', req)
            self.assertNotIn('team_routes', req)

    def test_intent_no_edit_or_question(self):
        for s in ('hãy sửa code rồi build và test', 'build xong chưa?', 'không build', 'giải thích cách build', 'build và sửa lỗi'):
            self.assertIsNone(verification_intent(s), s)
        self.assertEqual(verification_intent(PROMPT), 'both')
        self.assertEqual(verification_intent('/test'), 'test')

    def test_permission_no_escalation(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'access':'workspace', 'auto_push':True})
            launch.assert_not_called()
            self.assertIn('Terminal', self.a.selected()['messages'][-1]['text'])

    def test_no_fake_react_arduino_missing_board(self):
        p = self.root/'esp32cam'
        p.mkdir()
        (p/'esp32cam.ino').write_text('void setup() {}\nvoid loop() {}\n', encoding='utf-8')
        spec, b = discover(self.root, 'both')
        self.assertFalse(spec)
        self.assertIn('FQBN', str(b))
        self.assertNotIn('npm', str(spec))

    def test_real_worker_test_no_model(self):
        (self.root/'test_real.py').write_text('import unittest\nclass TestReal(unittest.TestCase):\n def test_real(self): self.assertEqual(2+2,4)\n', encoding='utf-8')
        home = self.home/'job'
        with patch('worker.Model', side_effect=AssertionError('Model must not run')), patch('worker.local_server', side_effect=AssertionError('Ollama must not start')), contextlib.redirect_stdout(io.StringIO()):
            main({'op':'verify_project', 'root':str(self.root), 'home':str(home), 'verification_mode':'test', 'allow_commands':True})
        r = json.loads((home/'report.json').read_text(encoding='utf-8'))
        self.assertEqual(r['status'], 'verified')
        self.assertEqual(r['calls'], 0)
        self.assertIn('Ran 1 test', r['test']['output'])
        self.assertIsNone(r['sync'])

    def test_real_failure_not_success(self):
        (self.root/'test_real.py').write_text('import unittest\nclass TestReal(unittest.TestCase):\n def test_real(self): self.assertEqual(2+2,5)\n', encoding='utf-8')
        r = execute(self.root, self.home/'job', 'test', True, lambda *a, **k:None)
        self.assertEqual(r['status'], 'incomplete')
        self.assertNotEqual(r['test']['exit_code'], 0)
        self.assertIn('chưa hoàn thành', render(r))

    def test_actual_timeout_not_success(self):
        r = execute(self.root, self.home/'job', 'test', True, lambda *a, **k:None, ['python', '-c', 'import time;time.sleep(2)'], timeout=.1)
        self.assertEqual(r['status'], 'incomplete')
        self.assertEqual(r['checks'][0]['status'], 'timeout')
        self.assertIsNone(r['test']['exit_code'])

    def test_build_and_test_requires_both(self):
        (self.root/'test_real.py').write_text('import unittest\nclass TestReal(unittest.TestCase):\n def test_real(self): pass\n', encoding='utf-8')
        r = execute(self.root, self.home/'job', 'both', True, lambda *a, **k:None)
        self.assertEqual(r['status'], 'incomplete')
        self.assertEqual(r['test']['status'], 'passed')
        self.assertTrue(r['blockers'])
        self.assertTrue(any(x['kind'] == 'syntax' for x in r['checks']))

    def test_status_no_model(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'đã build và test xong chưa?', 'mode':'auto'})
            launch.assert_not_called()
        self.assertIn('Chưa tìm thấy', self.a.selected()['messages'][-1]['text'])

    def test_syntax_real_and_no_execution(self):
        (self.root/'main.py').write_text('raise RuntimeError(\"should not execute\")\n', encoding='utf-8')
        r = execute(self.root, self.home/'job', 'build', True, lambda *a, **k:None)
        self.assertEqual(r['checks'][0]['status'], 'passed')
        self.assertEqual(r['status'], 'incomplete')

    def test_receipt_not_extendable(self):
        self.a.msg('user', PROMPT)
        self.a.msg('assistant', '**Kết quả thực thi: Đã dừng / cần tiếp tục**\n- Trở ngại: timed out', kind='execution_receipt', incomplete=True)
        m = self.a.selected()['messages'][-1].copy()
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'Continue response', 'mode':'chat', 'continue_id':m['id']})
            launch.assert_not_called()
        self.assertEqual(self.a.selected()['messages'][-2], m)
        self.assertIn('/verify', self.a.selected()['messages'][-1]['text'])

    def test_retry_stays_in_actual_workspace(self):
        j = self.a.home/'jobs'/'prior'
        j.mkdir()
        (j/'request.json').write_text(json.dumps({'op':'verify_project', 'root':str(self.root), 'verification_mode':'test'}), encoding='utf-8')
        self.a.selected()['jobs'].append(j.name)
        self.a.msg('user', '/test')
        self.a.msg('assistant', 'timeout', kind='execution_receipt', job=j.name)
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'tiếp tục', 'mode':'auto', 'access':'workspace', 'terminal':True})
            op, req = launch.call_args.args
            self.assertEqual(op, 'verify_project')
            self.assertEqual(req['verification_mode'], 'test')
            self.assertEqual(req['root'], str(self.root))

    def test_restore_corrupted_receipt_from_disk(self):
        j = self.a.home/'jobs'/'prior'
        j.mkdir()
        (j/'request.json').write_text(json.dumps({'op':'run', 'root':str(self.root)}), encoding='utf-8')
        (j/'report.json').write_text(json.dumps({'status':'paused', 'error':'timed out', 'changes':{}}), encoding='utf-8')
        self.a.selected()['jobs'].append(j.name)
        self.a.msg('assistant', '**Kết quả thực thi: Đã dừng / cần tiếp tục**\ndemo-app PASS', kind='execution_receipt', job=j.name)
        b = App(self.a.home, False)
        m = b.selected()['messages'][-1]
        self.assertNotIn('demo-app', m['text'])
        self.assertIn('demo-app', m['legacy_receipt_text'])
        self.assertIn('timed out', m['text'])

    def test_unverified_model_summary_not_in_chat(self):
        job = self.home/'job'
        job.mkdir()
        self.a.current = {'op':'run'}
        self.a.event({'kind':'chat_summary', 'text':'demo-app tests passed', 'role':'tester'}, job)
        self.assertFalse(self.a.selected()['messages'])
        self.assertIn('UNVERIFIED MODEL SUMMARY', (job/'diagnostics.txt').read_text(encoding='utf-8'))
if __name__ == '__main__':
    unittest.main()
