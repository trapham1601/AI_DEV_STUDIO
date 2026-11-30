"""Local ComfyUI adapter, using only explicitly approved API-format graphs.
No downloaded code, dynamic graph construction, or public ComfyUI endpoints.
"""
import copy
import json
import re
import time
import urllib.request
import urllib.parse
import uuid
import hashlib
from pathlib import Path
from orchestrator import NoRedirect
EXT = {'image':{'.png', '.jpg', '.jpeg', '.webp'}, 'audio':{'.wav', '.mp3', '.flac', '.ogg', '.opus'}, 'video':{'.mp4', '.webm', '.mov', '.mkv'}}
MAX_BYTES = 128*1024*1024


def validate_workflow(graph):
    if not isinstance(graph, dict) or not 0<len(graph) <= 180 or len(json.dumps(graph))>180000:
        raise ValueError('Workflow JSON API không hợp lệ hoặc quá lớn.')
    if not all(isinstance(k, str) and isinstance(n, dict) and isinstance(n.get('class_type'), str) and isinstance(n.get('inputs'), dict) for k, n in graph.items()):
        raise ValueError('Xuất workflow bằng Save (API Format), không dùng file bố cục UI.')
    if not any(v == '{{PROMPT}}' for n in graph.values() for v in n['inputs'].values() if isinstance(v, str)):
        raise ValueError('Đặt nội dung input text cần sinh thành {{PROMPT}} trong workflow API.')
    return graph


def workflow_for(config, kind):
    if kind not in EXT:
        raise ValueError('Loại media không hợp lệ.')
    if config.get('backend') == 'native':
        return dict(config)
    port = int(config.get('port', 8188))
    if not 1 <= port <= 65535:
        raise ValueError('Port không hợp lệ.')
    graph = config.get('workflows', {}).get(kind)
    if not graph:
        raise ValueError('Chưa cấu hình workflow '+kind+'. Vào AI Hub → Media; cần cài ComfyUI và model tương ứng.')
    return {'port':port, 'graph':validate_workflow(graph)}


def configure(old, d):
    kind = d.get('kind')
    port = int(d.get('port', 8188))
    if kind not in EXT or not 1 <= port <= 65535:
        raise ValueError('Cấu hình media không hợp lệ.')
    c = copy.deepcopy(old)
    c['port'] = port
    c.setdefault('workflows', {})
    if not d.get('workflow', '').strip():
        c['workflows'].pop(kind, None)
    else:
        if not d.get('confirmed'):
            raise ValueError('Cần xác nhận chỉ sử dụng graph và node đáng tin cậy; node có thể gọi mạng hoặc dịch vụ trả phí.')
        c['workflows'][kind] = validate_workflow(json.loads(d['workflow']))
    c['build_enabled'] = bool(d.get('build_enabled'))
    return c


def req(port, path, body=None, limit=2_000_000):
    if not 1 <= int(port) <= 65535:
        raise ValueError('Invalid port')
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(f'http://127.0.0.1:{port}'+path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type':'application/json'})
    with op.open(request, timeout=30) as r:
        data = r.read(limit+1)
    if len(data)>limit:
        raise ValueError('Media response exceeds configured size limit')
    return data


def generate(config, kind, prompt, dest, emit, timeout=1800):
    if config.get('backend') == 'native':
        from local_media import generate as native_generate
        return native_generate(config, kind, prompt, dest, emit)
    port = int(config['port'])
    graph = copy.deepcopy(validate_workflow(config['graph']))
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for n in graph.values():
        for k, v in n['inputs'].items():
            if v == '{{PROMPT}}':
                n['inputs'][k] = prompt
    emit('media_progress', text='Media Studio: submitting '+kind+' workflow to local ComfyUI')
    result = json.loads(req(port, '/prompt', {'prompt':graph, 'client_id':str(uuid.uuid4())}))
    pid = result.get('prompt_id', '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', pid):
        raise RuntimeError('ComfyUI did not accept workflow')
    (dest/'media-job.json').write_text(json.dumps({'kind':kind, 'prompt_id':pid}, ensure_ascii=False), encoding='utf-8')
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        record = json.loads(req(port, '/history/'+pid)).get(pid)
        if record:
            st = record.get('status', {})
            if st.get('status_str') == 'error':
                raise RuntimeError('ComfyUI workflow lỗi; xem lịch sử job '+pid)
            if st.get('completed') or record.get('outputs'):
                files = []
                seen = set()
                for output in record.get('outputs', {}).values():
                    for values in output.values():
                        if not isinstance(values, list):
                            continue
                        for item in values:
                            if not isinstance(item, dict):
                                continue
                            name = item.get('filename', '')
                            sub = item.get('subfolder', '')
                            typ = item.get('type', 'output')
                            if not isinstance(name, str) or not isinstance(sub, str) or Path(name).suffix.lower() not in EXT[kind] or typ != 'output' or '/' in name or '\\' in name or ':' in name or name in ('.', '..') or '\\' in sub or ':' in sub or sub.startswith('/') or '..' in sub.split('/'):
                                continue
                            if (name, sub) in seen:
                                continue
                            seen.add((name, sub))
                            if len(files) >= 8:
                                break
                            data = req(port, '/view?'+urllib.parse.urlencode({'filename':name, 'subfolder':sub, 'type':'output'}), limit=MAX_BYTES)
                            if not valid_media(data, Path(name).suffix.lower()):
                                raise RuntimeError('ComfyUI trả tệp không đúng định dạng: '+name)
                            p = dest/(uuid.uuid4().hex[:8]+Path(name).suffix.lower())
                            p.write_bytes(data)
                            files.append(p)
                if not files:
                    raise RuntimeError('Workflow hoàn tất nhưng không có tệp '+kind+' đúng định dạng. Kiểm tra node Save.')
                (dest/'media-result.json').write_text(json.dumps([{'file':p.name, 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]), encoding='utf-8')
                return files
        time.sleep(2)
    raise RuntimeError('Media Studio quá thời gian; job có thể còn chạy trong ComfyUI: '+pid)


def valid_media(b, ext):
    if ext == '.png':
        return b.startswith(b'\x89PNG\r\n\x1a\n')
    if ext in ('.jpg', '.jpeg'):
        return b.startswith(b'\xff\xd8\xff')
    if ext == '.webp':
        return b[:4] == b'RIFF' and b[8:12] == b'WEBP'
    if ext == '.wav':
        return b[:4] == b'RIFF' and b[8:12] == b'WAVE'
    if ext == '.flac':
        return b.startswith(b'fLaC')
    if ext in ('.ogg', '.opus'):
        return b.startswith(b'OggS')
    if ext == '.mp3':
        return b.startswith(b'ID3') or len(b)>2 and b[0] == 255 and b[1]&224 == 224
    if ext in ('.mp4', '.mov'):
        return b[4:8] == b'ftyp'
    if ext in ('.webm', '.mkv'):
        return b.startswith(b'\x1a\x45\xdf\xa3')
    return False
