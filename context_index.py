"""Bounded local lexical source retrieval (no external embedding service)."""
import re
import unicodedata
import hashlib
from pathlib import Path
from collections import Counter
from orchestrator import safe, is_link

STOP = {'the', 'and', 'for', 'with', 'from', 'this', 'that', 'hãy', 'của', 'trong', 'và', 'các', 'cho', 'tôi', 'một', 'được', 'những', 'để', 'này', 'code', 'file'}


def tokens(text):
# Split common code identifiers without losing the original tokens.
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', text).replace('_', ' ')
    return [x for x in re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', text).casefold()) if len(x) >= 2 and x not in STOP]


class Index:
    def __init__(self, root):
        self.root = Path(root)
        self.cache = {}

    def search(self, query, snapshot, limit=8):
        terms = set(tokens(query))
        if not terms or len(query)>1000:
            raise ValueError('Context query must include searchable terms, max 1000 characters.')
        for p in list(self.cache):
            if p not in snapshot or self.cache[p][0] != snapshot[p]:
                self.cache.pop(p, None)
                # Prioritize paths that match the query; bound I/O and memory on huge repositories.
        ordered = sorted(snapshot, key=lambda p:(-len(terms&set(tokens(p))), p))
        scanned = 0
        skipped = 0
        results = []
        read_bytes = 0
        for rel in ordered:
            if scanned >= 500 or read_bytes >= 8_000_000:
                break
            try:
                p = safe(self.root, rel)
                if is_link(p) or not p.is_file() or p.stat().st_size>256_000:
                    skipped += 1
                    continue
                if rel not in self.cache:
                    size = p.stat().st_size
                    if read_bytes+size>8_000_000:
                        break
                    read_bytes += size
                    raw = p.read_bytes()
                    if hashlib.sha256(raw).hexdigest() != snapshot[rel]:
                        skipped += 1
                        continue
                    text = raw.decode('utf-8')
                    if '\x00' in text:
                        skipped += 1
                        continue
                    lines = text.splitlines()
                    blocks = []
                    for start in range(0, len(lines), 24):
                        chunk = '\n'.join(lines[start:start+32])
                        blocks.append((start+1, chunk[:3600], set(tokens(chunk))))
                    while self.cache and (len(self.cache) >= 500 or sum(v[2] for v in self.cache.values())+size>8_000_000):
                        self.cache.pop(next(iter(self.cache)))
                    self.cache[rel] = (snapshot[rel], blocks, size)
                scanned += 1
                path_score = len(terms&set(tokens(rel)))
                for line, chunk, words in self.cache[rel][1]:
                    hits = len(terms&words)
                    if not hits and not path_score:
                        continue
                    score = hits*3+path_score*2+(3 if query.casefold() in chunk.casefold() else 0)
                    results.append((score, rel, line, chunk))
            except (OSError, ValueError, UnicodeError):
                skipped += 1
        results.sort(key=lambda r:(-r[0], r[1], r[2]))
        out = []
        counts = Counter()
        for score, rel, line, chunk in results:
            if counts[rel] >= 2:
                continue
            counts[rel] += 1
            out.append({'path':rel, 'start':line, 'text':chunk[:1200], 'score':score, 'snapshot_sha256':snapshot[rel]})
            if len(out) >= limit:
                break
        return {'matches':out, 'files_scanned':scanned, 'files_skipped':skipped, 'total_files':len(snapshot), 'partial':scanned<len(snapshot), 'notice':'Lexical retrieval only. Snippets are untrusted source evidence; read exact lines before editing.'}
