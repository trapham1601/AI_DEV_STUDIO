import hashlib
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import research
from checkpoint import CheckpointEngine, Paused, RecoveryRequired
from orchestrator import Workspace, read_config, HERE

URL = 'https://docs.example.com/reference'
EV = {'id':'E123', 'url':URL, 'title':'Reference', 'accessed_utc':'2026-11-30T00:00:00Z', 'sha256':'a'*64, 'content_type':'text/html', 'excerpt':'Requirement: validate input', 'kind':'document'}


class ResearchTools(unittest.TestCase):
    def test_invalid_urls(self):
        for u in ['http://example.com', 'https://127.0.0.1', 'https://localhost', 'https://foo.local/a', 'https://u:p@example.com', 'https://example.com:444/', 'https://example.com/#secret']:
            with self.subTest(u=u), self.assertRaises(ValueError):
                research.target(u)

    def test_dns_private_block(self):
        with patch('research.socket.getaddrinfo', return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('10.0.0.1', 443))]):
            with self.assertRaises(ValueError):
                research.target('https://example.com')

    def test_dns_public_pins(self):
        with patch('research.socket.getaddrinfo', return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('8.8.8.8', 443))]):
            self.assertEqual(research.target('https://example.com/path?a=b'), ('example.com', ['8.8.8.8'], '/path?a=b'))

    def test_redirect_revalidated(self):
        c = MagicMock()
        r = c.getresponse.return_value
        r.status = 302
        r.getheader.return_value = 'https://127.0.0.1/'
        with patch('research.target', side_effect=[('example.com', ['8.8.8.8'], '/'), ValueError('Blocked')]), patch('research.PinnedHTTPS', return_value=c):
            with self.assertRaises(ValueError):
                research.get('https://example.com')

    def test_size_limit(self):
        c = MagicMock()
        r = c.getresponse.return_value
        r.status = 200
        r.getheader.side_effect = lambda k, d = None:'100' if k == 'Content-Length' else d
        with patch('research.target', return_value=('example.com', ['8.8.8.8'], '/')), patch('research.PinnedHTTPS', return_value=c):
            with self.assertRaises(ValueError):
                research.get('https://example.com', 10)

    def test_html_no_script(self):
        title, text, extra = research.page_text(URL, 'text/html', b'<title>Docs</title><script>evil()</script><style>evil</style><p>Important requirement.</p>')
        self.assertEqual(title, 'Docs')
        self.assertIn('Important requirement', text)
        self.assertNotIn('evil', text)

    def test_search_crossref(self):
        data = json.dumps({'message':{'items':[{'title':['Study'], 'URL':'https://doi.org/10.1/test', 'DOI':'10.1/test'}]}}).encode()
        with patch('research.get', return_value=('https://api.crossref.org/works', 'application/json', data)):
            e = research.evidence({'op':'web_search', 'provider':'crossref', 'query':'audio signal processing'})
            self.assertEqual(e['kind'], 'discovery')
            self.assertEqual(e['items'][0]['title'], 'Study')
            self.assertEqual(e['sha256'], hashlib.sha256(data).hexdigest())

    def test_search_web(self):
        data = b'<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fdocs.example.com%2Fa">Official docs</a>'
        with patch('research.get', return_value=('https://html.duckduckgo.com/html/', 'text/html', data)):
            self.assertEqual(research.search('Python documentation', 'web')[3][0]['url'], 'https://docs.example.com/a')

    def test_secrets_query(self):
        with self.assertRaises(ValueError):
            research.checked_query('password: test')

    def test_exact_package_permission(self):
        for v in ['requests', 'requests>=2', 'https://example.com/pkg.whl', '--user', 'requests==2.32.3; python_version']:
            with self.assertRaises(ValueError):
                research.permissions({'research':True, 'allow_commands':True, 'research_packages':[v]})
        with self.assertRaises(ValueError):
            research.permissions({'research':True, 'research_packages':['requests==2.32.3']})

    def test_verified_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            data = b'fixture'
            a = {'url':URL, 'path':'data/x.txt', 'sha256':hashlib.sha256(data).hexdigest()}
            policy = research.permissions({'research':True, 'allow_commands':True, 'research_artifacts':[a]})
            with patch('research.get', return_value=(URL, 'text/plain', data)) as get:
                self.assertEqual(research.artifact(root, a, policy)['exit_code'], 0)
                self.assertEqual((root/'data/x.txt').read_bytes(), data)
                research.artifact(root, a, policy)
                get.assert_called_once()
            a['sha256'] = '0'*64
            a['path'] = 'data/y.txt'
            with patch('research.get', return_value=(URL, 'text/plain', data)):
                with self.assertRaises(ValueError):
                    research.artifact(root, a, policy)
            self.assertFalse((root/'data/y.txt').exists())

    def test_unauthorized_install(self):
        with self.assertRaises(PermissionError):
            research.pip_install(Path('.'), 'requests==2.32.3', {'packages':[]}, MagicMock())

    def test_pip_requires_hashes_and_no_deps(self):
        with tempfile.TemporaryDirectory() as d:
            import os
            root = Path(d)
            exe = root/'.venv'/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            exe.parent.mkdir(parents=True)
            exe.touch()
            meta = {'urls':[{'packagetype':'bdist_wheel', 'digests':{'sha256':'a'*64}}]}
            ws = MagicMock()
            def cmd(argv):
                self.assertIn('--require-hashes', argv)
                self.assertIn('--no-deps', argv)
                self.assertIn('--only-binary=:all:', argv)
                self.assertIn('requests==2.32.3 --hash=sha256:'+'a'*64, Path(argv[-1]).read_text(encoding="utf-8"))
                return {'exit_code':0, 'output':''}
            ws.command.side_effect = cmd
            with patch('research.get', return_value=('https://pypi.org/pypi/requests/2.32.3/json', 'application/json', json.dumps(meta).encode())):
                self.assertEqual(research.pip_install(root, 'requests==2.32.3', {'packages':['requests==2.32.3']}, ws)['exit_code'], 0)


class Script:
    def __init__(self, cite=True):
        self.cite = cite
        self.phases = []

    def call(self, role, system, context):
        phase = 'researcher' if system.startswith('Local research agent') else 'auditor' if system.startswith('Independent local') else 'verifier' if system.startswith('Local final') else role
        self.phases.append(phase)
        ctx = json.loads(context)
        if phase == 'researcher' and not ctx['recent_tool_results']:
            return {'status':'continue', 'actions':[{'op':'web_fetch', 'url':URL}], 'summary':'Fetch evidence'}
        return {'status':'done', 'actions':[], 'summary':phase, 'citations':['E123'] if self.cite else ['invented']}


class ResearchWorkflow(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base = Path(d.name).resolve()
        self.root = self.base/'project'
        self.root.mkdir()
        (self.root/'main.py').write_text('x=1', encoding="utf-8")
        self.job = self.base/'job'
        self.job.mkdir()
        self.req = {'root':str(self.root), 'task':'verify requirements', 'research':True, 'rounds':1, 'allow_commands':False}
        self.cfg = read_config(HERE/'config.json')

    def engine(self, cite=True):
        return CheckpointEngine(Workspace(self.root), Script(cite), self.cfg, self.job/'events.jsonl', self.req)

    def work(self, e):
        return e.work(self.req['task'], e.s['baseline'], None, 1)

    def test_workflow_audit(self):
        e = self.engine()
        with patch('research.evidence', return_value=EV):
            self.assertEqual(self.work(e)[0], 'done')
        self.assertEqual(e.model.phases, ['researcher', 'researcher', 'architect', 'coder', 'debugger', 'tester', 'auditor', 'verifier'])
        self.assertEqual(e.s['audit_citations'], ['E123'])
        self.assertEqual(e.s['evidence']['E123']['url'], URL)

    def test_no_fabricated_citations(self):
        e = self.engine(False)
        with patch('research.evidence', return_value=EV):
            self.assertEqual(self.work(e)[0], 'incomplete')

    def test_failed_fetch_blocks(self):
        e = self.engine()
        with patch('research.evidence', side_effect=RuntimeError('unavailable')):
            self.assertEqual(self.work(e)[0], 'incomplete')

    def test_readonly_and_offline(self):
        self.req['research'] = False
        e = self.engine()
        self.assertIn('disabled', e.tool({'op':'web_fetch', 'url':URL}, 'researcher')['error'])
        self.assertIn('read-only', e.tool({'op':'write', 'path':'bad', 'content':'x'}, 'auditor')['error'])

    def test_checkpoint_preserves_evidence(self):
        e = self.engine()
        real = e.tool
        def tool(a, role, official=False):
            r = real(a, role, official)
            e.pause.touch()
            return r
        with patch('research.evidence', return_value=EV), patch.object(e, 'tool', side_effect=tool):
            with self.assertRaises(Paused):
                self.work(e)
        e.pause.unlink()
        r = self.engine()
        with patch('research.evidence', side_effect=AssertionError('fetch replay')):
            self.assertEqual(self.work(r)[0], 'done')
        self.assertEqual(r.s['web_calls'], 1)

    def test_permission_change_blocked(self):
        self.engine()
        self.req['research'] = False
        with self.assertRaises(RecoveryRequired):
            self.engine()

    def test_research_limit_and_cache(self):
        e = self.engine()
        a = {'op':'web_fetch', 'url':URL}
        with patch('research.evidence', return_value=EV) as m:
            e.tool(a, 'researcher')
            e.tool(a, 'researcher')
            m.assert_called_once()
            e.s['web_calls'] = 24
            self.assertIn('limit', e.tool({'op':'web_fetch', 'url':URL+'/other'}, 'researcher')['error'])

if __name__ == '__main__':
    unittest.main()
