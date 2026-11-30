"""Conservative deterministic project test discovery. Only invoked with permission."""
import json
import ast
from pathlib import Path
from orchestrator import is_link


def detect(root):
    root = Path(root)

    def exists(name):
        p = root/name
        return p.is_file() and not is_link(p)
    if exists('Cargo.toml'):
        return ['cargo', 'test']
    if exists('go.mod') and any(p.is_file() and not is_link(p) for p in root.rglob('*_test.go')):
        return ['go', 'test', './...']
    if any(p.is_file() and not is_link(p) for p in root.glob('*.sln')) and any('test' in p.stem.casefold() for p in root.glob('**/*.csproj')):
        return ['dotnet', 'test']
    if exists('platformio.ini'):
        return ['pio', 'run']
    if exists('package.json'):
        try:
            d = json.loads((root/'package.json').read_text(encoding='utf-8'))
            s = d.get('scripts', {})
            v = s.get('test', '')
            if isinstance(v, str) and v.strip() and 'no test specified' not in v.lower():
                return ['npm.cmd' if __import__('os').name == 'nt' else 'npm', 'test']
        except (ValueError, OSError):
            pass
    if exists('pytest.ini') or (exists('pyproject.toml') and '[tool.pytest' in (root/'pyproject.toml').read_text(encoding='utf-8', errors='replace')):
        return ['python', '-m', 'pytest', '-q']
    tests = root/'tests'
    nested = [p for p in tests.glob('test_*.py') if p.is_file() and not is_link(p)] if tests.is_dir() and not is_link(tests) else []
    top = [p for p in root.glob('test_*.py') if p.is_file() and not is_link(p)]
    for p in nested+top:
        try:
            tree = ast.parse(p.read_text(encoding='utf-8'))
            if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_') for n in tree.body):
                return ['python', '-m', 'pytest', '-q']
        except (OSError, ValueError, SyntaxError):
            pass
    if nested:
        return ['python', '-m', 'unittest', 'discover', '-s', 'tests']
    if top:
        return ['python', '-m', 'unittest', 'discover']
    return None
