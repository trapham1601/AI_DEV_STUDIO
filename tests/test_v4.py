import datetime as dt
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from automation import Store, create, now, parse
from integrations import inventory, pull, github_status


class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'jobs.json'
        self.s = Store(self.path)
        self.t = now()
        self.x = create('Chain', ['one', 'two'], {'test':['python', '-V'], 'auto_push':False}, self.t.isoformat())
        self.s.add(self.x)

    def test_order_and_persistence(self):
        self.assertEqual(self.s.due(self.t)['index'], 0)
        self.s.start(self.x, 'job1')
        self.assertIsNone(self.s.due(self.t))
        self.s.finish(self.x, {'status':'verified'}, True, self.t)
        self.assertEqual(Store(self.path).items[0]['index'], 1)
        self.s.start(self.x, 'job2')
        self.s.finish(self.x, {'status':'verified'}, True, self.t)
        self.assertEqual(self.x['state'], 'done')

    def test_failed_step_stops(self):
        self.s.start(self.x, 'job1')
        self.s.finish(self.x, {'status':'incomplete'}, True, self.t)
        self.assertEqual(self.x['state'], 'blocked')
        self.assertEqual(self.x['index'], 0)
        self.assertIsNone(self.s.due(self.t))

    def test_crash_no_replay(self):
        self.s.start(self.x, 'job1')
        re = Store(self.path)
        re.recover()
        self.assertEqual(re.items[0]['state'], 'blocked')
        self.assertEqual(re.items[0]['job'], 'job1')
        self.assertIsNone(re.due(self.t))

    def test_push_failure_stops(self):
        self.x['request']['auto_push'] = True
        self.s.start(self.x, 'job1')
        self.s.finish(self.x, {'status':'verified', 'sync':'failed'}, True, self.t)
        self.assertEqual(self.x['state'], 'blocked')

    def test_review_without_test(self):
        self.x['request']['test'] = None
        self.s.start(self.x, 'job1')
        self.s.finish(self.x, {'status':'reviewed_unverified'}, True, self.t)
        self.assertEqual(self.x['index'], 1)

    def test_recurring(self):
        self.x['repeat'] = 'daily'
        self.x['cycle_due'] = self.x['due']
        self.x['steps'] = ['one']
        self.s.start(self.x, 'job1')
        self.s.finish(self.x, {'status':'verified'}, True, self.t+dt.timedelta(days=2, hours=1))
        self.assertEqual(self.x['index'], 0)
        self.assertGreater(parse(self.x['due']), self.t+dt.timedelta(days=2, hours=1))

    def test_future_not_due(self):
        self.x['due'] = (self.t+dt.timedelta(hours=1)).isoformat()
        self.assertIsNone(self.s.due(self.t))


class IntegrationTests(unittest.TestCase):
    def test_inventory_missing_installed_remote(self):
        tags = {'models':[{'name':'a', 'size':100}, {'name':'b', 'size':100, 'remote_host':'example.invalid'}]}
        with patch('integrations.http', side_effect=[tags, {}, {}]):
            d = inventory(1234, ['a', 'b', 'c'])
            self.assertEqual([d[k]['state'] for k in 'abc'], ['installed', 'blocked', 'missing'])

    def test_pull_progress(self):
        stream = io.BytesIO(b'{"status":"pulling","total":100,"completed":25}\n{"status":"success"}\n')
        opener = MagicMock()
        opener.open.return_value = stream
        events = []
        with patch('integrations.urllib.request.build_opener', return_value=opener):
            pull(1234, 'gemma3:4b', lambda **x:events.append(x))
        self.assertEqual(events[0]['completed'], 25)
        self.assertEqual(events[-1]['status'], 'success')

    def test_cloud_pull_blocked(self):
        with self.assertRaises(ValueError):
            pull(1234, 'bad:cloud', lambda **x:None)

    def test_auth_verified(self):
        with patch('integrations.shutil.which', return_value='gh'), patch('integrations.subprocess.run', return_value=MagicMock(returncode=0, stdout='demo\n', stderr='')):
            self.assertEqual(github_status()['label'], 'Đã đăng nhập: @demo')

    def test_auth_unknown_vs_signed_out(self):
        with patch('integrations.shutil.which', return_value='gh'), patch('integrations.subprocess.run', return_value=MagicMock(returncode=1, stdout='', stderr='network error')):
            self.assertEqual(github_status()['state'], 'unknown')
        with patch('integrations.shutil.which', return_value='gh'), patch('integrations.subprocess.run', return_value=MagicMock(returncode=1, stdout='', stderr='HTTP 401')):
            self.assertEqual(github_status()['state'], 'signed_out')
if __name__ == '__main__':
    unittest.main()
