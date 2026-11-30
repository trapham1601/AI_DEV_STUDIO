"""Regression coverage for native selection and the integrated handbook."""
import re
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from native_shell import run_native
HERE = Path(__file__).resolve().parent.parent


class V61(unittest.TestCase):
    def test_native_select_enabled_and_drag_scoped(self):
        fake = types.SimpleNamespace(create_window=MagicMock(), start=MagicMock())
        with patch.dict(sys.modules, {'webview':fake}):
            run_native('http://127.0.0.1:9000', MagicMock())
        kw = fake.create_window.call_args.kwargs
        self.assertIs(kw['text_select'], True)
        self.assertIs(kw['easy_drag'], False)
        self.assertTrue(kw['frameless'])

    def test_help_entries_match_goal_dispatch(self):
        src = (HERE/'web/app.js').read_text(encoding='utf-8')
        html = (HERE/'web/index.html').read_text(encoding='utf-8')
        backend = (HERE/'app_v5.py').read_text(encoding='utf-8')
        self.assertIn('data-page="help"', html)
        for cmd in ('/goal', '/goal pause', '/goal resume', '/goal clear'):
            self.assertRegex(src, r"cmd\s*:\s*['\"]" + re.escape(cmd) + r"['\"]")
        for cmd in ('pause', 'resume', 'clear'):
            self.assertIn("arg=='"+cmd+"'", backend)
        self.assertRegex(src, r"prompt\.toLowerCase\(\)\s*===\s*['\"]\/help['\"]")
        self.assertIn('data-guide-insert', src)
        self.assertIn('filterHelp()', src)

    def test_copy_and_selection_hooks(self):
        src = (HERE/'web/app.js').read_text(encoding='utf-8')
        css = (HERE/'web/style.css').read_text(encoding='utf-8')
        for text in ('box.append(copyMessageButton(m))', 'copyConversation', 'copyFailed'):
            self.assertIn(text, src)
        self.assertRegex(src, r'chatPointer\s*\|\|\s*chatTextSelected\(\)')
        self.assertRegex(src, r'document\.execCommand\([\'\"]copy[\'\"]\)\s*===\s*true')
        self.assertRegex(css, r'user-select\s*:\s*text')
if __name__ == '__main__':
    unittest.main()
