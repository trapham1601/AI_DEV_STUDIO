import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import Mock, patch
from intent_tools import intent
from app_v5 import App
from review_fast import review
from orchestrator import Model, read_config, HERE
PROMPT = 'tôi muốn bạn cùng xem code toàn bộ dự án này và đưa ra 1 báo cáo xem xét tính khả quan và cần nâng cấp điều gì'


class V561(unittest.TestCase):
    def test_exact_report_request(self):
        self.assertEqual(intent(PROMPT, 'auto', True)[0], 'repo_review')
        self.assertEqual(intent('Hãy nâng cấp mã nguồn dự án và báo cáo kết quả', 'auto', True)[0], 'build')
        self.assertNotEqual(intent('Review the project; then fix the errors', 'auto', True)[0], 'repo_review')

    def test_dispatch_read_only_even_with_full_and_push(self):
        with tempfile.TemporaryDirectory() as d:
            app = App(d, False)
            try:
                app.new_project('demo')
                with patch.object(app, 'launch') as launch:
                    app.dispatch('send', {'prompt':PROMPT, 'mode':'auto', 'source':'local', 'access':'full', 'full_confirmed':True, 'auto_push':True, 'research':True})
                    op, req = launch.call_args.args
                    self.assertEqual(op, 'repo_query')
                    self.assertTrue(req['review_all'])
                    self.assertNotIn('auto_push', req)
                    self.assertNotIn('allow_commands', req)
            finally:
                app.closed.set()
                app.companion.disable()

    def test_scan_unique_actual_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            root = p/'src'
            root.mkdir()
            home = p/'job'
            home.mkdir()
            (root/'a.py').write_text('x = 42\n'*600, encoding='utf-8')
            (root/'b.ino').write_text('void setup(){}\n', encoding='utf-8')
            (root/'.env').write_text('SECRET=1', encoding='utf-8')
            model = Mock()
            model.call.return_value = {'actions':[], 'status':'done', 'summary':'Findings'}
            emit = Mock()
            text, bad = review(root, PROMPT, 'architect', model, 'vi', emit, home)
            self.assertFalse(bad)
            self.assertIn('2/2', text)
            state = json.loads((home/'review-progress.json').read_text(encoding='utf-8'))
            self.assertEqual(state['covered']['a.py']['lines'], 600)
            slices = [x for c in model.call.call_args_list for x in json.loads(c.args[2])['source_slices']]
            a = [x for x in slices if x['path'] == 'a.py']
            self.assertEqual(sum(x['end']-x['start']+1 for x in a), 600)
            self.assertNotIn('SECRET', str(slices))
            self.assertEqual((root/'a.py').read_text(encoding='utf-8'), 'x = 42\n'*600)

    def test_partial_on_timeout_or_bad_response(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            root = p/'src'
            root.mkdir()
            home = p/'job'
            home.mkdir()
            (root/'a.py').write_text('x = 42\n'*1800, encoding='utf-8')
            model = Mock()
            model.call.side_effect = [{'actions':[], 'status':'done', 'summary':'First actual findings'}, TimeoutError('timeout')]
            text, bad = review(root, PROMPT, 'architect', model, 'vi', Mock(), home)
            self.assertTrue(bad)
            self.assertIn('First actual findings', text)
            self.assertIn('0/1', text)
            self.assertEqual(model.call.call_count, 2)

    def test_budget_and_no_tools(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            root = p/'src'
            root.mkdir()
            home = p/'job'
            home.mkdir()
            (root/'a.py').write_text('x = 42\n'*1800, encoding='utf-8')
            model = Mock()
            model.call.return_value = {'actions':[], 'status':'done', 'summary':'Partial'}
            text, bad = review(root, PROMPT, 'architect', model, 'vi', Mock(), home, max_batches=1)
            self.assertTrue(bad)
            self.assertEqual(model.call.call_count, 1)
            model.call.return_value = {'actions':[{'op':'write', 'path':'evil.py', 'content':'bad'}], 'status':'done', 'summary':'Done'}
            text, bad = review(root, PROMPT, 'architect', model, 'vi', Mock(), home)
            self.assertTrue(bad)
            self.assertFalse((root/'evil.py').exists())

    def test_local_inference_timeout(self):
        m = Model(read_config(HERE/'config.json'), 1234)
        with patch('orchestrator.http', return_value={'message':{'content':'{"actions":[],"status":"done","summary":"ok"}'}}) as api:
            m.call('architect', 'STUDIO_BOUNDED_REVIEW {"actions":[],"status":"done"}', '{}')
            self.assertEqual(api.call_args.kwargs['timeout'], 120)

    def test_repeated_read_only_stage_stops(self):
        from checkpoint import CheckpointEngine
        from orchestrator import Workspace
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            root = p/'src'
            root.mkdir()
            home = p/'job'
            home.mkdir()
            (root/'a.py').write_text('x=1', encoding='utf-8')
            model = Mock()
            model.call.return_value = {'actions':[{'op':'read', 'path':'a.py'}], 'status':'continue', 'summary':''}
            cfg = read_config(HERE/'config.json')
            req = {'root':str(root), 'task':'review', 'profile':'balanced', 'allow_commands':False, 'rounds':1, 'meta':{}, 'auto_push':False}
            eng = CheckpointEngine(Workspace(root), model, cfg, home/'events.jsonl', req)
            with patch.object(eng.ws, 'action', wraps=eng.ws.action) as act:
                status, summary = eng.stage_resume('architect', 'review', {})
                self.assertEqual(status, 'incomplete')
                self.assertIn('repeatedly', summary)
                self.assertEqual(act.call_count, 1)
                self.assertEqual(model.call.call_count, 4)
