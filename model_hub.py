"""Local model names, catalogue, small deterministic benchmark. No paid APIs."""
import re
import json
import time
import urllib.request
import urllib.parse
from html.parser import HTMLParser
ROLES = ('architect', 'coder', 'debugger', 'tester', 'researcher', 'auditor', 'verifier')
NAME = re.compile(r'(?:hf\.co/)?(?:(?:[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79})/){0,1}[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}(?::[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99})?\Z')


def local_name(name):
    if not isinstance(name, str) or not NAME.fullmatch(name) or re.search(r'(?:^|[:/_.-])cloud(?:$|[:/_.-])', name, re.I):
        raise ValueError('Chỉ dùng tên model Ollama local, không dùng cloud/URL.')
    if name.startswith('hf.co/') and name.count('/') != 2:
        raise ValueError('Hugging Face cần hf.co/owner/repository[:tag].')
    return name if ':' in name else name+':latest'


def config_for(here, profile, overrides=None):
    from orchestrator import read_config
    if profile not in ('lite', 'balanced', 'power'):
        raise ValueError('Invalid profile')
    cfg = read_config(here/('config-'+profile+'.json'))
    for role, name in (overrides or {}).items():
        if role not in ROLES:
            raise ValueError('Invalid model role')
        cfg['models'][role] = local_name(name)
    return cfg


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names = set()

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        p = urllib.parse.urlsplit(dict(attrs).get('href', ''))
        if p.netloc and p.netloc != 'ollama.com':
            return
        if p.path.startswith('/library/'):
            n = p.path[len('/library/'):].strip('/')
            if '/' in n:
                return
            try:
                self.names.add(local_name(n))
            except ValueError:
                pass
        elif p.path.startswith('/') and p.path.count('/') == 2:
            n = p.path[1:]
            if n.startswith(('blog/', 'search/', 'settings/', 'docs/', 'api/', 'library/', 'download/', 'signin/', 'help/', 'pricing/')):
                return
            try:
                self.names.add(local_name(n))
            except ValueError:
                pass


def ollama_catalogue(query=''):
    from orchestrator import NoRedirect
    url = 'https://ollama.com/search?'+urllib.parse.urlencode({'q':str(query)[:100], 'o':'newest', 'c':'local'})
    req = urllib.request.Request(url, headers={'User-Agent':'AI Dev Studio model catalogue/5.1'})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=15) as r:
        raw = r.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError('Catalogue response too large')
    p = Links()
    p.feed(raw.decode('utf-8', 'replace'))
    if not p.names:
        raise ValueError('Không đọc được danh mục Ollama; có thể website đổi cấu trúc.')
    return {'names':sorted(p.names), 'time':time.time(), 'url':url, 'query':query}


def hf_catalogue(query=''):
    from orchestrator import NoRedirect
    url = 'https://huggingface.co/api/models?'+urllib.parse.urlencode({'filter':'gguf', 'sort':'lastModified', 'direction':'-1', 'limit':'40', 'search':str(query)[:100]})
    req = urllib.request.Request(url, headers={'User-Agent':'AI Dev Studio model catalogue/5.1'})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=15) as r:
        raw = r.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError('Catalogue response too large')
    names = []
    for x in json.loads(raw):
        if x.get('private') or x.get('gated'):
            continue
        try:
            names.append(local_name('hf.co/'+x['id']))
        except (KeyError, ValueError):
            continue
    return {'names':names, 'url':url}


def catalogue(query=''):
    names = set()
    sources = []
    errors = []
    for fetch in (ollama_catalogue, hf_catalogue):
        try:
            r = fetch(query)
            names.update(r['names'])
            sources.append(r['url'])
        except Exception as e:
            errors.append(fetch.__name__+': '+str(e)[:200])
    if not sources:
        raise RuntimeError('; '.join(errors))
    return {'names':sorted(names), 'time':time.time(), 'urls':sources, 'errors':errors, 'query':query}


def benchmark(port, name, cpu=False):
    """Micro benchmark only; no generated code execution. Report exact scores and warm latency."""
    from orchestrator import http
    from integrations import inventory
    name = local_name(name)
    if inventory(port, [name])[name]['state'] != 'installed':
        raise ValueError('Model chưa cài hoặc không phải local: '+name)
    options = {'num_ctx':2048, 'num_predict':128, 'temperature':0, 'seed':42}
    if cpu:
        options['num_gpu'] = 0

    def ask(text):
        body = {'model':name, 'messages':[{'role':'user', 'content':text}], 'stream':False, 'keep_alive':'5m', 'options':options, 'think':False}
        try:
            return http(port, '/api/chat', body, timeout=120)
        except RuntimeError as e:
            if 'think' not in str(e).lower():
                raise
            body.pop('think')
            return http(port, '/api/chat', body, timeout=120)
    ask('Reply OK.')  # warmup excluded from score
    cases = [('Return ONLY the integer: 17 * 19.', '323'), ('Python: what does len(set([1,1,2,3])) return? Reply ONLY with integer.', '3'), ('Return ONLY valid JSON object with key ok and boolean true.', 'json'), ('Python: what is 7 % 4? Return ONLY integer.', '3')]
    score = 0
    timings = []
    for q, expected in cases:
        start = time.monotonic()
        r = ask(q)
        timings.append(time.monotonic()-start)
        text = r.get('message', {}).get('content', '').strip()
        if expected == 'json':
            try:
                ok = json.loads(text) == {'ok':True}
            except ValueError:
                ok = False
        else:
            ok = text == expected
        score += int(ok)
    http(port, '/api/chat', {'model':name, 'messages':[], 'keep_alive':0, 'stream':False}, timeout=30)
    return {'name':name, 'score':score, 'total':len(cases), 'seconds':round(sum(timings), 3)}


def better(old, new):
    return new['score'] >= 3 and (new['score']>old['score'] or (new['score'] == old['score'] and new['seconds']<old['seconds']*.8))
