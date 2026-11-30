import json
import time
import unittest
import tempfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
from app_v5 import App
from team_cloud import TeamCloud, Broker, RoutedModel
from copilot_handoff import CopilotHandoff

GOOD = {'actions':[], 'status':'done', 'summary':'Kết quả do người dùng chuyển từ Copilot.'}
P = 'copilot_windows'


def pending(c):
    for _ in range(200):
        p = c.state()['pending']
        if p:
            return p
        time.sleep(.01)
    raise AssertionError('Missing pending request')


class V541(unittest.TestCase):
    def test_manual_configuration_consent(self):
        t = TeamCloud()
        with self.assertRaises(ValueError):
            t.configure({'provider':P, 'enabled':True})
        t.configure({'provider':P, 'enabled':True, 'consent':True})
        t.assign('auditor', P)
        self.assertEqual(t.snapshot(), {})
        t.enabled = True
        self.assertEqual(t.snapshot()['auditor'], {'provider':P, 'model':'manual-review'})
        self.assertTrue(t.state()['providers'][P]['manual'])
        t.configure({'provider':P, 'enabled':False})
        self.assertEqual(t.snapshot(), {})

    def test_actual_http_manual_reply_and_schema(self):
        t = TeamCloud()
        t.configure({'provider':P, 'enabled':True, 'consent':True, 'limit':1})
        t.assign('auditor', P)
        t.enabled = True
        routes = t.snapshot()
        b = Broker(t, routes)
        local = MagicMock()
        c = t.clients[P]
        try:
            with ThreadPoolExecutor(1) as ex:
                f = ex.submit(RoutedModel(local, routes, b.srv.server_port, b.token).call, 'auditor', 'Return JSON', 'project test evidence')
                try:
                    p = pending(c)
                    self.assertIn('project test evidence', p['prompt'])
                    self.assertFalse(f.done())
                    with self.assertRaises(ValueError):
                        t.submit_handoff('wrong', json.dumps(GOOD))
                    with self.assertRaises(ValueError):
                        t.submit_handoff(p['id'], 'not JSON')
                    self.assertEqual(pending(c)['id'], p['id'])
                    t.submit_handoff(p['id'], '```json\n'+json.dumps(GOOD)+'\n```')
                    self.assertEqual(f.result(5), GOOD)
                    local.call.assert_not_called()
                    self.assertIsNone(c.state()['pending'])
                    with self.assertRaises(ValueError):
                        t.submit_handoff(p['id'], json.dumps(GOOD))
                finally:
                    c.cancel()
        finally:
            b.close()

    def test_cancel_releases_worker_without_success(self):
        c = CopilotHandoff()
        c.configure({'consent':True})
        with ThreadPoolExecutor(1) as ex:
            f = ex.submit(c.call, 'verifier', 'system', 'ctx')
            pending(c)
            c.cancel()
            with self.assertRaisesRegex(RuntimeError, 'hủy'):
                f.result(5)
        self.assertIsNone(c.state()['pending'])

    def test_no_automatic_network_or_process_and_timeout(self):
        c = CopilotHandoff()
        c.configure({'consent':True})
        with patch('copilot_handoff.WAIT_SECONDS', 0.02), patch('urllib.request.urlopen') as net, patch('subprocess.Popen') as proc:
            with self.assertRaisesRegex(RuntimeError, 'hết thời gian'):
                c.call('coder', 'system', 'ctx')
            net.assert_not_called()
            proc.assert_not_called()
            self.assertIsNone(c.state()['pending'])

    def test_desktop_submission_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            app = App(d, False)
            app.team.configure({'provider':P, 'enabled':True, 'consent':True})
            c = app.team.clients[P]
            with ThreadPoolExecutor(1) as ex:
                f = ex.submit(c.call, 'verifier', 'system', 'ctx')
                try:
                    p = pending(c)
                    with self.assertRaises(ValueError):
                        app.dispatch('copilot_handoff_submit', {'id':p['id'], 'text':json.dumps(GOOD)})
                    app.dispatch('copilot_handoff_submit', {'id':p['id'], 'text':json.dumps(GOOD), 'confirmed':True})
                    self.assertEqual(f.result(5), GOOD)
                finally:
                    c.cancel()
                    app.closed.set()
