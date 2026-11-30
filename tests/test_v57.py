import tempfile
import unittest
import time
from unittest.mock import patch, Mock
from app_v5 import App
from task_context import numbered_request, find_step, task_report


class V57(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a = App(self.tmp.name, False)
        self.addCleanup(self.a.closed.set)
        self.root = self.a.new_project('Smarthome')
        self.a.msg('user', 'Lập kế hoạch Smarthome')
        self.a.msg('architect', '## Bước 1: Mạng\nTạo kết nối.\n## Bước 2: Camera\nKiểm tra camera.\n## Bước 3: Module An ninh và Cảnh báo\nThêm cảnh báo chuyển động vào main.py.')
        self.a.msg('user', 'đã push chưa')
        self.a.msg('assistant', 'Chưa xác minh GitHub.')

    def test_numbered_build(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'bước 3', 'mode':'auto', 'source':'local', 'access':'full', 'full_confirmed':True})
            op, req = launch.call_args.args
            self.assertEqual(op, 'run')
            self.assertEqual(req['root'], str(self.root))
            self.assertTrue(req['require_changes'])
            self.assertEqual(req['plan_step']['number'], 3)
            self.assertIn('cảnh báo chuyển động', req['task'])
            self.assertNotIn('team_routes', req)

    def test_numbered_status_no_model(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'bước 3 đâu', 'mode':'auto'})
            launch.assert_not_called()
            self.assertIn('Chưa có kết quả', self.a.selected()['messages'][-1]['text'])

    def test_missing_step(self):
        with patch.object(self.a, 'launch') as launch:
            self.a.dispatch('send', {'prompt':'bước 19', 'mode':'auto'})
            launch.assert_not_called()
            self.assertIn('Chưa tìm thấy', self.a.selected()['messages'][-1]['text'])

    def test_other_workspace(self):
        self.a.new_project('Other')
        self.assertIsNone(find_step(self.a.selected()['messages'], self.a.selected()['root'], 3))

    def test_worker_error_visible(self):
        job = self.a.home/'jobs'/'failed'
        job.mkdir()
        (job/'request.json').write_text('{"op":"chat"}', encoding='utf-8')
        self.a.current = {'op':'chat', 'job':str(job)}
        self.a.finished = False
        p = Mock()
        p.stdout = []
        p.wait.return_value = 1
        self.a.read_worker(p, job)
        self.assertIn('mã thoát 1', self.a.selected()['messages'][-1]['text'])
        self.assertIsNone(self.a.current)

    def test_success_empty_visible(self):
        job = self.a.home/'jobs'/'empty'
        job.mkdir()
        (job/'request.json').write_text('{"op":"chat"}', encoding='utf-8')
        self.a.current = {'op':'chat', 'job':str(job)}
        self.a.finished = True
        p = Mock()
        p.stdout = []
        p.wait.return_value = 0
        self.a.read_worker(p, job)
        self.assertIn('không có phản hồi hợp lệ', self.a.selected()['messages'][-1]['text'])

    def test_cloud_failure_visible(self):
        self.a.cloud.enabled = True
        self.a.cloud.key = 'fake'
        with patch.object(self.a.cloud, 'ask', side_effect=RuntimeError('not a real credential')):
            self.a.cloud_chat('báo cáo', [])
            for _ in range(100):
                if not self.a.current:
                    break
                time.sleep(.01)
            self.assertIn('Không hoàn thành yêu cầu Cloud', self.a.selected()['messages'][-1]['text'])
            self.assertNotIn('not a real credential', self.a.selected()['messages'][-1]['text'])

    def test_receipt_no_false_claim(self):
        result = task_report({'status':'incomplete', 'changes':{}, 'sync':'pushed', 'sync_details':{'remote_verified':True, 'commit':'abc', 'target':'branch'}})
        self.assertIn('không có thay đổi mới', result)
        self.assertIn('Chưa hoàn thành', result)

    def test_no_step_query_to_mutation(self):
        self.assertEqual(numbered_request('bước 3 đâu'), (3, 'status'))
        self.assertIsNone(numbered_request('bước 3 có cần sửa code không'))

    def test_launch_failure_visible(self):
        with patch.object(self.a, 'launch', side_effect=RuntimeError('bad')):
            self.a.dispatch('send', {'prompt':'bước 3', 'mode':'auto', 'source':'local', 'access':'workspace'})
            self.assertIn('Không khởi chạy', self.a.selected()['messages'][-1]['text'])
