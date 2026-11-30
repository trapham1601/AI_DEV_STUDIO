"""Opt-in MCP STDIO bridge for trusted local executables (legacy handshake versions).
No automatic installation, no agent-issued MCP calls, no implicit approvals.
"""
import json
import os
import queue
import re
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path

VERSIONS = {'2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'}
MAX_FRAME = 1_000_000


def config(name, argv):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,48}', name):
        raise ValueError('Tên MCP chỉ chứa chữ, số, _ và - (1–48 ký tự).')
    if not isinstance(argv, list) or not 1 <= len(argv) <= 25 or any(not isinstance(x, str) or not x or '\x00' in x or len(x)>2000 for x in argv):
        raise ValueError('MCP command phải là JSON array các tham số.')
    exe = Path(argv[0]).expanduser()
    if not exe.is_absolute() or not exe.is_file() or exe.suffix.lower() in ('.bat', '.cmd', '.ps1') or exe.stem.lower() in ('cmd', 'powershell', 'pwsh', 'bash', 'sh', 'zsh', 'sudo', 'runas'):
        raise ValueError('Chọn đường dẫn tuyệt đối đến chương trình MCP tin cậy, không dùng shell hoặc file BAT.')
    return {'name':name, 'argv':[str(exe.resolve()), *argv[1:]]}


class Client:
    def __init__(self, proc, timeout=25):
        self.proc = proc
        self.timeout = timeout
        self.index = 0
        self.incoming = queue.Queue(maxsize=20)
        self.closed = threading.Event()
        def read():
            try:
                while not self.closed.is_set():
                    raw = proc.stdout.readline(MAX_FRAME+1)
                    if not raw:
                        break
                    if len(raw)>MAX_FRAME:
                        raise ValueError('MCP frame exceeds 1 MB')
                    msg = json.loads(raw.decode('utf-8'))
                    self.incoming.put(msg, timeout=1)
            except Exception as e:
                try:
                    self.incoming.put_nowait(e)
                except queue.Full:
                    pass
            finally:
                try:
                    self.incoming.put_nowait(EOFError('MCP server closed output'))
                except queue.Full:
                    pass
        self.reader = threading.Thread(target=read, daemon=True)
        self.reader.start()

    def send(self, msg):
        raw = json.dumps({'jsonrpc':'2.0', **msg}, ensure_ascii=False).encode('utf-8')+b'\n'
        if len(raw)>32768:
            raise ValueError('MCP request exceeds 32 KB')
        errors = []
        def write():
            try:
                self.proc.stdin.write(raw)
                self.proc.stdin.flush()
            except Exception as exc:
                errors.append(exc)
        thread = threading.Thread(target=write, daemon=True)
        thread.start()
        thread.join(timeout=5)
        if thread.is_alive():
            raise TimeoutError('MCP server không đọc stdin; không tự thử lại.')
        if errors:
            raise errors[0]

    def request(self, method, params=None):
        self.index += 1
        index = self.index
        self.send({'id':index, 'method':method, 'params':params or {}})
        deadline = time.monotonic()+self.timeout
        for _ in range(100):
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise TimeoutError('MCP request timed out; không tự gọi lại.')
            try:
                msg = self.incoming.get(timeout=remaining)
            except queue.Empty:
                raise TimeoutError('MCP request timed out; không tự gọi lại.') from None
            if isinstance(msg, Exception):
                raise msg
            if not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0':
                raise ValueError('Invalid MCP JSON-RPC response')
            if 'method' in msg:
            # No server-initiated sampling, roots, or elicitation.
                if 'id' in msg:
                    self.send({'id':msg['id'], 'error':{'code':-32601, 'message':'Client does not support server-initiated requests'}})
                continue
            if msg.get('id') != index:
                raise ValueError('MCP response ID mismatch')
            if 'error' in msg:
                raise RuntimeError('MCP: '+str(msg['error'])[:500])
            if not isinstance(msg.get('result'), dict):
                raise ValueError('Invalid MCP result')
            return msg['result']
        raise RuntimeError('Too many MCP notifications')

    def connect(self):
        r = self.request('initialize', {'protocolVersion':'2025-11-25', 'capabilities':{}, 'clientInfo':{'name':'AI Dev Studio', 'version':'5.9.0'}})
        if r.get('protocolVersion') not in VERSIONS:
            raise ValueError('Phiên bản MCP không tương thích (hỗ trợ handshake đến 2025-11-25).')
        self.send({'method':'notifications/initialized'})
        return r

    def tools(self):
        rows = []
        cursor = None
        for _ in range(3):
            r = self.request('tools/list', {'cursor':cursor} if cursor else {})
            items = r.get('tools', [])
            if not isinstance(items, list):
                raise ValueError('Invalid MCP tool list')
            for item in items:
                if isinstance(item, dict) and isinstance(item.get('name'), str):
                    rows.append({'name':item['name'][:256], 'description':str(item.get('description', ''))[:500], 'schema_preview':json.dumps(item.get('inputSchema', {}), ensure_ascii=False)[:4000]})
                if len(rows) >= 100:
                    return rows, True
            cursor = r.get('nextCursor')
            if not cursor:
                return rows, False
        return rows, True

@contextmanager
def session(server, cwd, timeout=25):
    cfg = config(server['name'], server['argv'])
    env = {k:v for k, v in os.environ.items() if not any(t in k.upper() for t in ('TOKEN', 'SECRET', 'PASSWORD', 'API_KEY', 'CREDENTIAL', 'AUTH'))}
    env['PYTHONIOENCODING'] = 'utf-8'
    p = subprocess.Popen(cfg['argv'], cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False)
    client = Client(p, timeout)
    try:
        yield client
    finally:
        client.closed.set()
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=3)
        for f in (p.stdin, p.stdout):
            try:
                f.close()
            except OSError:
                pass
        client.reader.join(timeout=1)


def interact(server, cwd, tool=None, arguments=None, timeout=25):
    if tool is not None and (not isinstance(tool, str) or not isinstance(arguments, dict) or len(json.dumps(arguments, ensure_ascii=False).encode())>24000):
        raise ValueError('Tool arguments must be a JSON object ≤24 KB.')
    with session(server, cwd, timeout) as client:
        info = client.connect()
        tools, partial = client.tools()
        result = {'server':server['name'], 'protocol':info['protocolVersion'], 'tools':tools, 'partial':partial}
        if tool is not None:
            if tool not in {x['name'] for x in tools}:
                raise ValueError('Tool không nằm trong danh sách đã khám phá.')
            r = client.request('tools/call', {'name':tool, 'arguments':arguments})
            raw = json.dumps(r, ensure_ascii=False)
            result.update(tool=tool, ok=not bool(r.get('isError')), output=raw[:25000], output_partial=len(raw)>25000)
        return result
