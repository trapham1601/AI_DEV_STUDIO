"""Managed, on-demand local media runtime. No server, no remote inference."""
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
MODELS = {'image':'stable-diffusion-v1-5/stable-diffusion-v1-5', 'audio':'cvssp/audioldm-s-full-v2', 'video':'ali-vilab/text-to-video-ms-1.7b'}
EXT = {'image':'.png', 'audio':'.wav', 'video':'.mp4'}
GB = 1024**3


def configuration(home, allow_download=True, cpu=False, port=None):
    return {'backend':'native', 'home':str(Path(home).resolve()), 'allow_download':bool(allow_download), 'cpu':bool(cpu), 'ollama_port':port, 'build_enabled':True, 'workflows':dict.fromkeys(MODELS, True)}


def runtime_python(home):
    return Path(home)/'media-runtime'/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def status(home):
    base = Path(home)/'media-runtime'
    ready = (base/'studio-runtime-v1.ok').is_file() and runtime_python(home).is_file()
    return {'runtime':ready, 'models':{k:{'id':v, 'cached':(base/(k+'.ok')).is_file() and ready} for k, v in MODELS.items()}}


def python_command():
    if not getattr(sys, 'frozen', False) and (3, 11) <= sys.version_info[:2] <= (3, 12):
        return [sys.executable]
    candidates = ([['py', '-3.12'], ['py', '-3.11']] if os.name == 'nt' else [['python3.12'], ['python3.11']])
    for cmd in candidates:
        try:
            r = subprocess.run([*cmd, '-c', 'import sys; print(sys.version_info[:2])'], capture_output=True, timeout=10)
            if r.returncode == 0:
                return cmd
        except (OSError, subprocess.TimeoutExpired):
            pass
    raise RuntimeError('Thiếu Python 3.12/3.11 cho media. Chạy INSTALL_MEDIA_RUNTIME.bat hoặc cài Python 3.12 rồi thử lại; không cần ComfyUI.')


def run(args, emit, env=None, timeout=7200):
# Output is streamed to diagnostics, not chat. Worker stop terminates the process tree.
    import threading
    with subprocess.Popen([str(x) for x in args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', env=env) as p:
        def read():
            for line in p.stdout:
                emit('media_progress', text=line.rstrip()[:600])
        t = threading.Thread(target=read, daemon=True)
        t.start()
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            raise RuntimeError('Media runtime quá thời gian.') from None
        t.join(timeout=5)
        if code:
            raise RuntimeError('Media runtime thất bại (exit '+str(code)+'). Xem Nhật ký.')


def ensure_runtime(cfg, emit):
    home = Path(cfg['home'])
    home.mkdir(parents=True, exist_ok=True)
    base = home/'media-runtime'
    exe = runtime_python(home)
    if status(home)['runtime']:
        return exe
    if not cfg['allow_download']:
        raise RuntimeError('Media chưa cài. Bật tải model tự động trong AI Hub → Models.')
    if shutil.disk_usage(home).free<15*GB:
        raise RuntimeError('Media runtime cần ít nhất 15 GiB ổ trống để cài đặt.')
    if not exe.is_file():
        run([*python_command(), '-m', 'venv', base], emit, timeout=600)
    emit('media_progress', text='Cài thư viện media vào môi trường riêng (lần đầu).')
    cuda = os.name == 'nt' and not cfg.get('cpu') and bool(shutil.which('nvidia-smi') or (Path(os.environ.get('WINDIR', 'C:/Windows'))/'System32/nvidia-smi.exe').is_file())
    index = 'https://download.pytorch.org/whl/cu124' if cuda else 'https://download.pytorch.org/whl/cpu'
    run([exe, '-m', 'pip', '--isolated', 'install', '--only-binary=:all:', '--index-url', index, 'torch==2.6.0'], emit)
    run([exe, '-m', 'pip', '--isolated', 'install', '--only-binary=:all:', '--index-url', 'https://pypi.org/simple', 'diffusers==0.32.2', 'transformers==4.49.0', 'accelerate==1.4.0', 'huggingface-hub==0.29.3', 'safetensors>=0.5,<1', 'numpy<2', 'scipy>=1.12,<2', 'Pillow>=10,<12', 'imageio>=2.34,<3', 'imageio-ffmpeg>=0.5,<1', 'sentencepiece>=0.2,<1'], emit)
    (base/'studio-runtime-v1.ok').write_text('ok', encoding='utf-8')
    return exe


def generate(cfg, kind, prompt, dest, emit):
    if kind not in MODELS or not isinstance(prompt, str) or not prompt.strip():
        raise ValueError('Media request invalid')
    home = Path(cfg['home'])
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    exe = ensure_runtime(cfg, emit)
    cached = status(home)['models'][kind]['cached']
    if not cached and not cfg['allow_download']:
        raise RuntimeError('Model chưa tải; bật tự tải model trong AI Hub → Models.')
    if not cached and shutil.disk_usage(home).free<20*GB:
        raise RuntimeError('Cần ít nhất 20 GiB ổ trống trước khi tải trọng số media.')
    port = int(os.environ.get('STUDIO_MEDIA_OLLAMA_PORT') or cfg.get('ollama_port') or 0)
    if port:
        from orchestrator import http
        try:
            for m in http(port, '/api/ps', timeout=5).get('models', []):
                http(port, '/api/generate', {'model':m['name'], 'keep_alive':0}, timeout=20)
        except (OSError, RuntimeError, KeyError):
            emit('media_progress', text='Không xác minh được giải phóng GPU Ollama.')
    out = dest/(uuid.uuid4().hex+EXT[kind])
    job = home/'media-runtime'/(uuid.uuid4().hex+'.json')
    job.write_text(json.dumps({'kind':kind, 'model':MODELS[kind], 'prompt':prompt, 'out':str(out), 'cpu':cfg.get('cpu', False), 'offline':not cfg['allow_download']}, ensure_ascii=False), encoding='utf-8')
    env = {k:v for k, v in os.environ.items() if not k.upper().startswith(('HF_', 'HUGGING_FACE', 'HUGGINGFACE', 'PYTHONPATH', 'PYTHONHOME', 'STUDIO_TEAM'))}
    env.update(HF_HOME=str(home/'media-weights'), HF_HUB_DISABLE_IMPLICIT_TOKEN='1', HF_HUB_DISABLE_TELEMETRY='1', PYTHONUTF8='1', PYTHONUNBUFFERED='1')
    if not cfg['allow_download']:
        env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    emit('media_progress', text='Local media: '+MODELS[kind]+' · '+('cache' if cached else 'tải trọng số nếu cần'))
    try:
        run([exe, Path(__file__).with_name('media_runtime_entry.py'), job], emit, env)
    finally:
        job.unlink(missing_ok=True)
    from media_studio import valid_media
    if not out.is_file() or out.stat().st_size<16:
        raise RuntimeError('Không có tệp media thực tế.')
    with out.open('rb') as f:
        valid = valid_media(f.read(32), EXT[kind])
    if not valid:
        raise RuntimeError('Tệp media không đúng định dạng.')
    (home/'media-runtime'/(kind+'.ok')).write_text(MODELS[kind], encoding='utf-8')
    return [out]
