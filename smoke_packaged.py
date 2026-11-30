"""Windows build verification without Ollama or network."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as td:
    base = Path(td)
    marker = base/'gui-ok'
    project = base/'project'
    project.mkdir()
    subprocess.run([str(root/'AIDevStudio.exe'), '--smoke-test', str(marker)], timeout=60, check=True)
    if not marker.is_file() or marker.read_text(encoding="utf-8") != 'OK':
        raise RuntimeError('GUI startup smoke failed')
    job = base/'jobs'/'smoke'
    job.mkdir(parents=True)
    req = job/'request.json'
    req.write_text(json.dumps({'op':'terminal', 'home':str(job), 'root':str(project), 'argv':['python', '--version']}), encoding='utf-8')
    p = subprocess.run([str(root/'worker'/'AIStudioWorker.exe'), str(req)], capture_output=True, encoding='utf-8', errors='replace', timeout=60, check=True)
    print(p.stdout)
    events = [json.loads(line[8:]) for line in p.stdout.splitlines() if line.startswith('@STUDIO@')]
    if not any(e.get('kind') == 'terminal_result' and e.get('exit_code') == 0 for e in events):
        raise RuntimeError('Packaged terminal failed')
    if not any(e.get('kind') == 'finished' and e.get('ok') for e in events):
        raise RuntimeError('Packaged worker failed')
print('Packaged GUI + worker smoke OK')
