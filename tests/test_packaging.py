import sys
import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import patch
from app_v5 import worker_cmd
from orchestrator import project_python


class PackagingTests(unittest.TestCase):
    def test_source_worker(self):
        with patch.object(sys, 'frozen', False, create=True):
            args = worker_cmd('request.json')
            self.assertEqual(args[0], sys.executable)
            self.assertEqual(Path(args[2]).name, 'worker.py')

    def test_frozen_worker(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            helper = root / 'worker' / ('AIStudioWorker.exe' if os.name == 'nt' else 'AIStudioWorker')
            helper.parent.mkdir()
            helper.touch()
            with patch.object(sys, 'frozen', True, create=True), patch.object(sys, 'executable', str(root / 'app.exe')):
                self.assertEqual(worker_cmd('request.json'), [str(helper), 'request.json'])
                helper.unlink()
                with self.assertRaises(FileNotFoundError):
                    worker_cmd('request.json')

    def test_frozen_python_is_external(self):
        with tempfile.TemporaryDirectory() as td, patch.object(sys, 'frozen', True, create=True), patch('orchestrator.shutil.which', return_value='/external/python'):
            self.assertEqual(project_python(Path(td)), ['/external/python'])

    def test_project_venv_takes_priority(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            exe = root/'.venv'/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            exe.parent.mkdir(parents=True)
            exe.touch()
            self.assertEqual(project_python(root), [str(exe)])
