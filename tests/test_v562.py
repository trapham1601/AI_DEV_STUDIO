import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from app_v5 import App
from intent_tools import intent
from quick_chat import stream_chat, route
from checkpoint import CheckpointEngine
from orchestrator import Workspace, read_config, HERE

PROMPT = 'hãy hiện thực hóa các đề xuất bạn đưa ra nãy giờ'


class V562(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = App(self.tmp.name, False)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.a.closed.set)

    def seed(self):
        root = self.a.new_project('Smarthome')
        (root/'main.py').write_text('x=1\n', encoding='utf-8')
        self.a.msg('user', 'Phân tích mã nguồn Smarthome và đưa ra đề xuất nâng cấp.')
        self.a.msg('architect', 'Đề xuất: sửa main.py, thêm kiểm tra đầu vào.')
        return root

    def test_exact_screenshot_routes_to_execution(self):
        root = self.seed()
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'source':'local', 'access':'full', 'full_confirmed':True, 'auto_push':False})
            op, req = launch.call_args.args
            self.assertEqual(op, 'run')
            self.assertEqual(req['root'], str(root))
            self.assertTrue(req['require_changes'])
            self.assertTrue(req['allow_commands'])
            self.assertIn('main.py', req['task'])
            self.assertIn('Smarthome', req['task'])
            self.assertIn(PROMPT, req['task'])
            self.assertNotIn('team_routes', req)

    def test_variants_and_non_action(self):
        for p in [PROMPT, 'Hãy hiện thực hoá phương án vừa rồi', 'Áp dụng các đề xuất trước đó', 'Làm đi', 'Implement the recommendations above']:
            self.assertEqual(intent(p, 'auto', True)[0], 'implement_followup', p)
        for p in ['Có nên áp dụng đề xuất này?', 'Không thực hiện đề xuất trước đó', 'Giải thích kế hoạch trước đó']:
            self.assertNotEqual(intent(p, 'auto', True)[0], 'implement_followup', p)
        self.assertEqual(route(PROMPT, 'chat'), 'chat')

    def test_missing_prior_does_not_invent_project(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto'})
            launch.assert_not_called()
            self.assertFalse(self.a.projects())
            self.assertIn('Chưa tìm thấy', self.a.selected()['messages'][-1]['text'])

    def test_previous_workspace_not_reused(self):
        self.seed()
        self.a.new_project('Other')
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto'})
            launch.assert_not_called()
            self.assertIn('Chưa tìm thấy', self.a.selected()['messages'][-1]['text'])

    def test_readonly_does_not_escalate(self):
        self.seed()
        with patch.object(self.a, 'launch') as launch:
            with self.assertRaises(ValueError):
                self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'access':'readonly'})
            launch.assert_not_called()

    def test_no_false_implementation_done(self):
        root = self.seed()
        job = Path(self.tmp.name)/'job'
        job.mkdir()
        model = Mock()
        model.call.return_value = {'actions':[], 'summary':'Đã hoàn thành', 'status':'done'}
        cfg = read_config(HERE/'config.json')
        cfg['steps_per_stage'] = 2
        req = {'root':str(root), 'task':'Apply plan', 'require_changes':True, 'profile':'balanced', 'rounds':1, 'meta':{}, 'auto_push':False, 'allow_commands':False}
        eng = CheckpointEngine(Workspace(root), model, cfg, job/'events.jsonl', req)
        status, _ = eng.stage_resume('coder', 'Apply plan', {})
        self.assertEqual(status, 'incomplete')
        self.assertEqual((root/'main.py').read_text(encoding='utf-8'), 'x=1\n')
        self.assertEqual(model.call.call_count, 2)

    def test_continuation_keeps_prior_and_role_stops(self):
        def packet(s, r):
            return io.BytesIO((json.dumps({'message':{'content':s}, 'done':True, 'done_reason':r})+'\n').encode())
        with patch('urllib.request.build_opener') as op:
            op.return_value.open.side_effect = [packet('Part 1', 'length'), packet('Part 2', 'stop')]
            stream_chat(1234, 'gemma3:4b', 'Explain the plan', [{'role':'user', 'content':'Smarthome context'}], 'vi', False, lambda x:None)
            data = json.loads(op.return_value.open.call_args.args[0].data)
            self.assertIn('Smarthome context', str(data['messages']))
            self.assertIn('Never invent a new user request', data['messages'][0]['content'])
            self.assertIn('<|im_start|>user', data['options']['stop'])

    def test_followup_real_file_and_actual_test_execution(self):
        import contextlib
        from worker import main
        root = self.seed()
        (root/'test_main.py').write_text('import unittest\nimport main\nclass TestMain(unittest.TestCase):\n    def test_upgrade(self): self.assertEqual(main.x, 2)\n', encoding='utf-8')
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'source':'local', 'access':'workspace', 'terminal':True})
            op, req = launch.call_args.args
            self.assertEqual(op, 'run')
        job = Path(self.tmp.name)/'job'
        req.update(op=op, home=str(job), rounds=1)
        class Fake:
            def __init__(self):
                self.wrote = False
            def preflight(self):
                pass
            def call(self, role, system, context):
                if role == 'coder' and not self.wrote:
                    self.wrote = True
                    assert 'main.py' in json.loads(context)['task']
                    return {'actions':[{'op':'replace', 'path':'main.py', 'old':'x=1', 'new':'x=2'}], 'summary':'', 'status':'continue'}
                return {'actions':[], 'summary':'Đã xử lý', 'status':'done'}
        with patch('worker.local_server', return_value=contextlib.nullcontext((None, 12345, {}))), patch('worker.Model', return_value=Fake()), contextlib.redirect_stdout(io.StringIO()):
            main(req)
        report = json.loads((job/'report.json').read_text(encoding='utf-8'))
        self.assertEqual(report['status'], 'verified')
        self.assertIn('main.py', report['changes']['modified'])
        self.assertEqual(report['test']['exit_code'], 0)
        self.assertEqual((root/'main.py').read_text(encoding='utf-8'), 'x=2\n')

    def test_chat_mode_explains_no_execution_without_model(self):
        self.seed()
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'chat', 'source':'local'})
            launch.assert_not_called()
            self.assertIn('chế độ Trao đổi', self.a.selected()['messages'][-1]['text'])

    def test_repeated_followup_skips_old_irrelevant_answer(self):
        self.seed()
        self.a.msg('user', PROMPT)
        self.a.msg('architect', 'Ví dụ không liên quan: tạo chương trình tính trung bình.')
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'source':'local', 'access':'workspace'})
            req = launch.call_args.args[1]
            self.assertIn('main.py', req['task'])
            self.assertNotIn('tính trung bình', req['task'])
