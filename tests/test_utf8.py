import ast
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class UTF8Regression(unittest.TestCase):
    def test_all_python_path_text_io_is_explicit(self):
        missing = []
        py_files = [
            *ROOT.glob("*.py"),
            *(ROOT / "tests").rglob("*.py"),
        ]
        for path in py_files:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("read_text", "write_text"):
                    if not any(k.arg == "encoding" for k in node.keywords):
                        missing.append(f"{path.relative_to(ROOT)}:{node.lineno}")
        self.assertEqual(missing, [])

    def test_utf8_report_and_sources(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "report.json"
            obj = {"summary": "Đã kiểm thử – hoàn thành"}
            p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), obj)
            with self.assertRaises(UnicodeDecodeError):
                p.read_bytes().decode("cp1252")
        for relative in ("web/app.js", "android-companion/app/src/main/java/vn/devstudio/companion/MainActivity.java"):
            self.assertTrue((ROOT / relative).read_text(encoding="utf-8"))
