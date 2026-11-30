"""Local hardware inventory. No network or credential reads."""
import json
import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path


def run(args, timeout=12):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout, **({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}))
        return p.stdout.strip() if p.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def gpus():
    result = []
    if os.name == 'nt':
        raw = run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion | ConvertTo-Json -Compress'])
        try:
            rows = json.loads(raw)
            rows = [rows] if isinstance(rows, dict) else rows
            result = [{'name':x.get('Name', 'GPU'), 'vram':'Chưa xác minh', 'driver':x.get('DriverVersion', '—')} for x in rows]
        except (ValueError, TypeError, AttributeError):
            pass
    if shutil.which('nvidia-smi'):
        raw = run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'])
        nvidia = []
        for line in raw.splitlines():
            parts = [x.strip() for x in line.rsplit(',', 2)]
            if len(parts) == 3 and parts[1].isdigit():
                nvidia.append({'name':parts[0], 'vram':f'{int(parts[1])/1024:.1f} GiB', 'driver':parts[2]})
        if nvidia:
            result = [x for x in result if 'nvidia' not in x['name'].lower()]+nvidia
    return result


def snapshot(data_dir):
    d = {'name':socket.gethostname(), 'os':platform.platform(), 'cpu':platform.processor() or platform.machine(), 'logical':os.cpu_count(), 'physical':None, 'ram':None, 'gpu':gpus(), 'disk':None, 'tools':{}}
    if os.name == 'nt':
        cpu = run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; (Get-CimInstance Win32_Processor).Name'])
        d['cpu'] = cpu or d['cpu']
    elif Path('/proc/cpuinfo').exists():
        for line in Path('/proc/cpuinfo').read_text(errors='replace', encoding="utf-8").splitlines():
            if line.startswith('model name'):
                d['cpu'] = line.split(':', 1)[1].strip()
                break
    try:
        import psutil
        m = psutil.virtual_memory()
        d['ram'] = {'total':m.total, 'available':m.available, 'percent':m.percent}
        d['physical'] = psutil.cpu_count(logical=False)
    except (ImportError, OSError):
        pass
    try:
        disk = shutil.disk_usage(data_dir)
        d['disk'] = {'total':disk.total, 'free':disk.free, 'path':str(data_dir)}
    except OSError:
        pass
    for name, args in [('Python', ['python', '--version']), ('Ollama', ['ollama', '--version']), ('Git', ['git', '--version']), ('GitHub CLI', ['gh', '--version'])]:
        d['tools'][name] = (run(args).splitlines() or ['Có trên PATH, chưa xác minh phiên bản'])[0] if shutil.which(args[0]) else 'Không tìm thấy trên PATH'
    return d
