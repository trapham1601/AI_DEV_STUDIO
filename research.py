"""Public HTTPS evidence tools. No AI cloud, cookies, credentials, or browser scripts."""
import datetime as dt
import hashlib
import http.client
import ipaddress
import io
import json
import os
import re
import socket
import ssl
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urlencode, urljoin, parse_qs

MAX_DOCUMENT = 8*1024*1024
MAX_ARTIFACT = 32*1024*1024
PACKAGE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}==[A-Za-z0-9][A-Za-z0-9_.!+\-]{0,79}\Z')


def target(url):
    if not isinstance(url, str) or len(url)>1800 or any(ord(c)<33 or ord(c)>126 for c in url):
        raise ValueError('URL must be ASCII HTTPS; percent-encode non-ASCII')
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.port not in (None, 443) or u.fragment:
        raise ValueError('Public HTTPS only; no credentials, fragments or custom ports')
    host = u.hostname.lower().rstrip('.')
    if '.' not in host or host.endswith(('.local', '.internal', '.localhost', '.test', '.invalid', '.onion')):
        raise ValueError('Non-public hostname')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError('IP literals forbidden')
    if not re.fullmatch(r'[a-z0-9.-]+', host):
        raise ValueError('Invalid hostname')
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ips = list(dict.fromkeys(x[4][0] for x in addresses))
    if not ips or any(not ipaddress.ip_address(x).is_global or ipaddress.ip_address(x).is_multicast for x in ips):
        raise ValueError('Non-public address blocked')
    return host, ips, urlunsplit(('', '', u.path or '/', u.query, ''))


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip):
        super().__init__(host, 443, timeout=12, context=ssl.create_default_context())
        self.ip = ip

    def connect(self):
        raw = socket.create_connection((self.ip, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def get(url, limit=MAX_DOCUMENT):
    for _ in range(5):
        host, ips, path = target(url)
        c = PinnedHTTPS(host, ips[0])
        try:
            c.request('GET', path, headers={'User-Agent':'AI-Dev-Studio-Research/4.2 (public research)', 'Accept':'*/*', 'Accept-Encoding':'identity', 'Connection':'close'})
            r = c.getresponse()
            if r.status in (301, 302, 303, 307, 308):
                loc = r.getheader('Location')
                if not loc:
                    raise RuntimeError('Empty redirect')
                url = urljoin(url, loc)
                continue
            if r.status != 200:
                raise RuntimeError(f'HTTP {r.status} from {host}')
            if r.getheader('Content-Encoding', 'identity').lower() not in ('', 'identity'):
                raise ValueError('Compressed response rejected')
            size = r.getheader('Content-Length')
            if size and int(size)>limit:
                raise ValueError('Response exceeds size limit')
            data = r.read(limit+1)
            if len(data)>limit:
                raise ValueError('Response exceeds size limit')
            return url, r.getheader('Content-Type', 'application/octet-stream'), data
        finally:
            c.close()
    raise RuntimeError('Too many redirects')


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.text = []
        self.title = []
        self.in_title = False
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('script', 'style', 'noscript', 'template', 'svg'):
            self.hidden += 1
        if self.hidden:
            return
        if tag == 'title':
            self.in_title = True
        if tag == 'a':
            self.anchor = [a.get('href', ''), [], a.get('class', '')]

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'template', 'svg') and self.hidden:
            self.hidden -= 1
            return
        if self.hidden:
            return
        if tag == 'title':
            self.in_title = False
        if tag == 'a' and self.anchor:
            self.links.append(self.anchor)
            self.anchor = None

    def handle_data(self, data):
        if self.hidden:
            return
        t = ' '.join(data.split())
        if not t:
            return
        self.text.append(t)
        if self.in_title:
            self.title.append(t)
        if self.anchor:
            self.anchor[1].append(t)


def page_text(url, typ, data):
    typ = typ.lower()
    if 'pdf' in typ or data.startswith(b'%PDF-'):
        from pypdf import PdfReader
        pdf = PdfReader(io.BytesIO(data))
        text = '\n'.join(f'Page {i+1}: '+(p.extract_text() or '')[:3000] for i, p in enumerate(pdf.pages[:12]))
        return Path(urlsplit(url).path).name, text[:24000], {'pdf_pages':min(12, len(pdf.pages)), 'total_pages':len(pdf.pages), 'ocr':False}
    if not any(x in typ for x in ('html', 'text/', 'json', 'xml')):
        raise ValueError('Unsupported document type')
    text = data.decode('utf-8', 'replace')
    title = Path(urlsplit(url).path).name or urlsplit(url).hostname
    if 'html' in typ:
        p = Page()
        p.feed(text)
        title = ' '.join(p.title) or title
        text = '\n'.join(p.text)
    return title[:240], text[:24000], {}


def checked_query(q):
    if not isinstance(q, str) or not 2 <= len(q) <= 220 or '\n' in q or '\r' in q or re.search(r'(?i)(api[_ -]?key|password|bearer\s|token\s*[:=]|-----BEGIN|github_pat_|ghp_|sk-[a-z0-9]{12,})', q):
        raise ValueError('Use a short public query without secrets or source code')
    return q


def search(q, provider):
    q = checked_query(q)
    if provider == 'github':
        url = 'https://api.github.com/search/repositories?'+urlencode({'q':q, 'per_page':6})
        final, typ, data = get(url)
        obj = json.loads(data)
        items = [{'title':x['full_name'], 'url':x['html_url'], 'snippet':(x.get('description') or '')[:400]} for x in obj['items']]
    elif provider == 'crossref':
        url = 'https://api.crossref.org/works?'+urlencode({'query.bibliographic':q, 'rows':6})
        final, typ, data = get(url)
        obj = json.loads(data)
        items = [{'title':(x.get('title') or [''])[0], 'url':x.get('URL', ''), 'snippet':str(x.get('published', {}))+' | DOI '+x.get('DOI', '')} for x in obj['message']['items']]
    elif provider == 'web':
        url = 'https://html.duckduckgo.com/html/?'+urlencode({'q':q})
        final, typ, data = get(url)
        p = Page()
        p.feed(data.decode('utf-8', 'replace'))
        items = []
        for href, title, classes in p.links:
            if 'result__a' not in classes:
                continue
            href = urljoin(final, href)
            dest = parse_qs(urlsplit(href).query).get('uddg', [href])[0]
            if dest.startswith('https://'):
                items.append({'title':' '.join(title)[:240], 'url':dest[:1800], 'snippet':''})
            if len(items) >= 8:
                break
        if not items:
            raise RuntimeError('Search unavailable or no results; try GitHub, Crossref or a known official URL')
    else:
        raise ValueError('Unknown provider')
    return final, typ, data, items


def permissions(req):
    from permissions import mode
    access = mode(req)
    enabled = bool(req.get('research', False))
    packages = req.get('research_packages') or []
    artifacts = req.get('research_artifacts') or []
    if not isinstance(packages, list) or len(packages)>30 or any(not isinstance(p, str) or not PACKAGE.fullmatch(p) for p in packages):
        raise ValueError('Package allowlist must contain exact name==version, maximum 30')
    if not isinstance(artifacts, list) or len(artifacts)>12:
        raise ValueError('Maximum 12 authorized artifacts')
    for x in artifacts:
        if not isinstance(x, dict) or set(x) != {'url', 'path', 'sha256'} or not isinstance(x['url'], str) or not x['url'].startswith('https://') or not isinstance(x['path'], str) or not re.fullmatch('[a-fA-F0-9]{64}', x['sha256']):
            raise ValueError('Artifact requires HTTPS URL, relative path and SHA-256')
    if (packages or artifacts) and (not enabled or not req.get('allow_commands')):
        raise ValueError('Downloads/install need Research and Terminal permissions')
    result = {'enabled':enabled, 'packages':packages, 'artifacts':artifacts}
    if access == 'full':
        result['full'] = True
    return result


def artifact(root, a, policy):
    from orchestrator import safe, is_link
    allowed = next((x for x in policy['artifacts'] if x['url'] == a.get('url') and x['path'] == a.get('path')), None)
    if not allowed and policy.get('full'):
        url = a.get('url')
        path = a.get('path')
        sha = a.get('sha256', '')
        if not isinstance(url, str) or not isinstance(path, str) or not isinstance(sha, str) or (sha and not re.fullmatch('[a-fA-F0-9]{64}', sha)):
            raise ValueError('Invalid artifact request')
            # Data only via this tool; executable installers are not auto-run.
        if Path(path).suffix.lower() not in {'.txt', '.csv', '.tsv', '.json', '.jsonl', '.xml', '.pdf', '.md', '.wav', '.flac', '.ogg', '.png', '.jpg', '.jpeg', '.webp', '.parquet', '.npy', '.npz', '.safetensors', '.onnx'}:
            raise PermissionError('Full Access automatic download is limited to data/document/model formats')
        allowed = {'url':url, 'path':path, 'sha256':sha}
    if not allowed:
        raise PermissionError('Artifact not explicitly authorized')
    dest = safe(root, allowed['path'])
    if dest.exists():
        if allowed['sha256'] and dest.stat().st_size <= MAX_ARTIFACT and hashlib.sha256(dest.read_bytes()).hexdigest() == allowed['sha256'].lower():
            return {'exit_code':0, 'output':'Already present; SHA-256 matched'}
        raise ValueError('Refusing to overwrite existing artifact')
    final, typ, data = get(allowed['url'], MAX_ARTIFACT)
    digest = hashlib.sha256(data).hexdigest()
    if allowed['sha256'] and digest != allowed['sha256'].lower():
        raise ValueError('Artifact SHA-256 mismatch')
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.ai-studio-tmp-', dir=dest.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if dest.exists():
            raise ValueError('Destination appeared during download')
        os.replace(tmp, dest)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return {'exit_code':0, 'output':f'{"Matched supplied SHA-256" if allowed["sha256"] else "Recorded SHA-256 only (no reference hash)"} {digest}; downloaded {len(data)} bytes; not executed', 'url':final, 'sha256':digest, 'hash_matched':bool(allowed['sha256'])}


def pip_install(root, package, policy, ws):
    from orchestrator import project_python, is_link
    if not isinstance(package, str) or not PACKAGE.fullmatch(package):
        raise ValueError('Use exact name==version')
    if package not in policy['packages'] and not policy.get('full'):
        raise PermissionError('Package version not explicitly authorized')
        # Read the exact release from the registry before installation.
    name, version = package.split('==')
    url = 'https://pypi.org/pypi/'+name+'/'+version+'/json'
    final, typ, data = get(url)
    meta = json.loads(data)
    wheels = [x for x in meta['urls'] if x.get('packagetype') == 'bdist_wheel' and not x.get('yanked')]
    if not wheels:
        raise ValueError('No non-yanked wheel for this version')
    venv = root/'.venv'
    if is_link(venv):
        raise ValueError('Linked virtual environment blocked')
    exe = venv/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not exe.is_file():
        if venv.exists():
            raise ValueError('Existing incomplete .venv; repair manually')
        result = ws.command([*project_python(root), '-m', 'venv', str(venv)])
        if result['exit_code'] != 0:
            return result
            # Exact pinned wheel only, no automatic unapproved transitive packages or source builds.
    digests = [x.get('digests', {}).get('sha256', '') for x in wheels]
    digests = [d for d in digests if re.fullmatch('[a-f0-9]{64}', d)]
    if not digests:
        raise ValueError('No valid registry wheel hashes')
    with tempfile.TemporaryDirectory(prefix='studio-requirements-') as tmp:
        req = Path(tmp)/'approved.txt'
        req.write_text(package+' '+ ' '.join('--hash=sha256:'+d for d in digests)+'\n', encoding='ascii')
        result = ws.command([str(exe), '-m', 'pip', '--isolated', 'install', '--disable-pip-version-check', '--no-input', '--only-binary=:all:', '--no-deps', '--require-hashes', '--index-url', 'https://pypi.org/simple', '-r', str(req)])
    result['registry_url'] = final
    result['wheel_hashes'] = digests[:40]
    return result


def evidence(a):
    op = a['op']
    if op == 'web_search':
        url, typ, data, items = search(a['query'], a.get('provider', 'web'))
        title = 'Search: '+a['query']
        content = ''
        extra = {'items':items, 'kind':'discovery'}
    elif op == 'web_fetch':
        url, typ, data = get(a['url'])
        title, content, extra = page_text(url, typ, data)
        extra['kind'] = 'document'
    elif op == 'package_info':
        package = a['package']
        if not isinstance(package, str) or not PACKAGE.fullmatch(package):
            raise ValueError('Use name==version')
        name, version = package.split('==')
        url, typ, data = get('https://pypi.org/pypi/'+name+'/'+version+'/json')
        info = json.loads(data)
        title = package
        content = json.dumps({k:info['info'].get(k) for k in ('name', 'version', 'requires_python', 'requires_dist', 'license', 'project_urls', 'summary')}, ensure_ascii=False)
        extra = {'kind':'registry', 'wheels':[{'filename':x['filename'], 'sha256':x.get('digests', {}).get('sha256'), 'yanked':x.get('yanked')} for x in info['urls'] if x.get('packagetype') == 'bdist_wheel'][:20]}
    else:
        raise ValueError('Unknown research action')
    digest = hashlib.sha256(data).hexdigest()
    ident = 'E'+hashlib.sha256((url+'\n'+digest).encode()).hexdigest()[:16]
    return {'id':ident, 'url':url, 'title':title, 'accessed_utc':dt.datetime.now(dt.timezone.utc).isoformat(), 'sha256':digest, 'content_type':typ, 'excerpt':content[:24000], **extra}
