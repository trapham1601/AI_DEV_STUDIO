"""Independent agent runtime helpers. No Codex process or service required."""
import json
import re
import time
import uuid
from pathlib import Path


def research_required(task):
# Explicit task intent, not merely permission to use the Internet.
    text = task.split('\n\nPrior conversation', 1)[0].casefold()
    return bool(re.search(r'\b(?:research|internet|online|web search|documentation|regulation)\b|nghiên cứu|tra cứu|tìm tài liệu|kiểm chứng nguồn|quy định|tiêu chuẩn', text))


def compact(value, budget):
    """Bound serialized context without pretending a truncated string is complete."""
    raw = json.dumps(value, ensure_ascii=False)
    if len(raw) <= budget:
        return value
    return {'partial':True, 'excerpt':raw[:max(0, budget-100)]}


def remember_tool(state, action, result):
    """Retain concise tool receipts across stages, not the entire raw transcript."""
    op = action.get('op') if isinstance(action, dict) else None
    if not op:
        return
    entry = {'op':op, 'path':action.get('path'), 'query':action.get('query'), 'start':action.get('start'), 'lines':action.get('lines')}
    if isinstance(result, dict):
        entry.update(error=str(result.get('error') or '')[:220], exit_code=result.get('exit_code'))
        if op == 'delegate_review':
            entry['findings'] = [{'role':x.get('role'), 'state':x.get('state'), 'summary':str(x.get('summary', x.get('error', '')))[:850]} for x in result.get('subagents', [])]
        if op == 'read':
            entry['total_lines'] = result.get('total_lines')
        if op == 'search_context':
            entry['matches'] = [{'path':x['path'], 'start':x['start'], 'text':x['text'][:300], 'snapshot_sha256':x['snapshot_sha256']} for x in result.get('matches', [])[:4]]
        if result.get('output'):
            entry['output_tail'] = str(result['output'])[-600:]
    elif isinstance(result, str):
        entry['result'] = result[:220]
    entries = state.setdefault('tool_memory', [])
    if entry in entries:
        entries.remove(entry)
    entries.append(entry)
    state['tool_memory'] = entries[-160:]


def related_receipts(state, task, limit=12):
    words = set(re.findall(r'[\w.-]{3,}', task.casefold()))
    rows = state.get('tool_memory', [])
    ranked = sorted(enumerate(rows), key=lambda item:(len(words & set(re.findall(r'[\w.-]{3,}', json.dumps(item[1], ensure_ascii=False).casefold()))), item[0]), reverse=True)
    return [v for _, v in ranked[:limit]]


def project_guidance(root, task):
    """Read repository guidance and explicitly requested $skills, never run bundled scripts.
    These are untrusted repository reference data and cannot change permissions.
    """
    from orchestrator import safe, is_link
    root = Path(root)
    result = []
    paths = ['AGENTS.md', 'AGENTS.override.md']
    # Explicit file paths in task select scoped guidance, without traversing links.
    for name in re.findall(r'[\w.\-/]+/[\w.\-/]+', task):
        try:
            p = safe(root, name)
            if p.is_file():
                for parent in reversed(list(p.parent.relative_to(root).parents)):
                    if str(parent) != '.':
                        paths.extend([(parent/'AGENTS.md').as_posix(), (parent/'AGENTS.override.md').as_posix()])
                paths.extend([(p.parent.relative_to(root)/'AGENTS.md').as_posix(), (p.parent.relative_to(root)/'AGENTS.override.md').as_posix()])
        except (ValueError, OSError):
            pass
    for name in re.findall(r'\$([a-zA-Z0-9_-]{1,64})\b', task):
        paths.extend([f'.agents/skills/{name}/SKILL.md',f'.codex/skills/{name}/SKILL.md'])
    remaining = 3600
    for rel in dict.fromkeys(paths):
        if remaining<100:
            break
        try:
            p = safe(root, rel)
            if not p.is_file() or is_link(p) or p.stat().st_size>128000:
                continue
            text = p.read_text(encoding='utf-8')[:min(1800, remaining)]
            remaining -= len(text)
            result.append({'path':rel, 'text':text})
        except (OSError, ValueError, UnicodeError):
            continue
    return result


def validate_plan(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 12:
        raise ValueError('Plan must have 1–12 items')
    result = []
    for item in items:
        if not isinstance(item, dict) or item.get('state') not in ('pending', 'running', 'done', 'blocked'):
            raise ValueError('Invalid plan item')
        title = item.get('title')
        criteria = item.get('criteria')
        if not isinstance(title, str) or not title.strip() or len(title)>220 or not isinstance(criteria, str) or not criteria.strip() or len(criteria)>600:
            raise ValueError('Plan title and acceptance criteria required')
        result.append({'title':title.strip(), 'criteria':criteria.strip(), 'state':item['state']})
    if sum(x['state'] == 'running' for x in result)>1:
        raise ValueError('Only one active plan item is allowed')
    return result


def progress(state):
    stages = ['researcher', 'architect', 'coder', 'debugger', 'tester', 'official_test', 'auditor', 'verifier']
    seen = {n['role']:n.get('status', 'unknown') for n in state.get('notes', []) if 'role' in n}
    if state.get('test') is not None:
        seen['official_test'] = 'passed' if state['test'].get('exit_code') == 0 else 'failed'
    return {'round':state.get('round', 1), 'phase':state.get('phase'), 'calls':state.get('calls', 0), 'done':state.get('done', False), 'plan':state.get('plan', []), 'goal':state.get('effective_task', state.get('identity', {}).get('task', '')), 'steering':state.get('steering', []), 'subagents':state.get('subagents', [])[-6:], 'stages':[{'role':r, 'state':'running' if not state.get('done') and state.get('phase') == r else seen.get(r, 'pending')} for r in stages]}


class Inbox:
    """Persist queued user requests. Never auto-replay a request after a process restart."""

    def __init__(self, path):
        self.path = Path(path)
        try:
            self.items = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.items = []
        for x in self.items:
            if x['state'] in ('queued', 'launching'):
                x['state'] = 'held'
        self.save()

    def save(self):
        from checkpoint import atomic_json
        atomic_json(self.path, self.items)

    def add(self, session, root, data):
        if sum(x['state'] in ('queued', 'held') for x in self.items) >= 30:
            raise ValueError('Hàng đợi đã đầy (30 yêu cầu).')
        allowed = {'prompt', 'mode', 'source', 'include_history', 'role', 'access', 'full_confirmed', 'research', 'terminal', 'auto_push', 'sync_mode', 'test_text', 'test', 'research_packages', 'research_artifacts_text', 'research_artifacts', 'name'}
        item = {'id':uuid.uuid4().hex, 'session':session, 'root':root, 'data':{k:v for k, v in data.items() if k in allowed}, 'state':'queued', 'created':time.time()}
        self.items.append(item)
        self.save()
        return item

    def hold(self, session):
        for x in self.items:
            if x['session'] == session and x['state'] == 'queued':
                x['state'] = 'held'
        self.save()

    def get(self, id):
        x = next((x for x in self.items if x['id'] == id), None)
        if not x:
            raise ValueError('Không tìm thấy yêu cầu chờ.')
        return x

    def next(self, session, root):
        return next((x for x in self.items if x['session'] == session and x['root'] == root and x['state'] == 'queued'), None)

    def public(self, session):
        return [{k:x[k] for k in ('id', 'state', 'created')}|{'prompt':x['data']['prompt']} for x in self.items if x['session'] == session and x['state'] in ('queued', 'held', 'failed')]
