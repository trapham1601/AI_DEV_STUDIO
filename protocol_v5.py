"""Strict model protocol and explicit response-language policy."""
import json
import re
LANGS = {'vi':'Vietnamese (Tiếng Việt)', 'en':'English', 'ja':'Japanese (日本語)', 'auto':'the language of the latest user request'}
OPS = {'list', 'read', 'search', 'write', 'replace', 'delete', 'run', 'web_search', 'web_fetch', 'package_info', 'evidence_read', 'install_package', 'download_file', 'generate_media', 'update_plan', 'delegate_review', 'search_context'}
ALIASES = {'add':'write', 'create':'write', 'create_file':'write', 'write_file':'write', 'read_file':'read', 'edit_file':'replace', 'remove':'delete', 'delete_file':'delete', 'command':'run'}
FIELDS = {'search_context':{'query':str}, 'delegate_review':{'jobs':list}, 'update_plan':{'plan':list}, 'list':{}, 'read':{'path':str}, 'search':{'query':str}, 'write':{'path':str, 'content':str}, 'replace':{'path':str, 'old':str, 'new':str}, 'delete':{'path':str}, 'run':{'argv':list}, 'web_search':{'query':str}, 'web_fetch':{'url':str}, 'package_info':{'package':str}, 'evidence_read':{'id':str}, 'install_package':{'package':str}, 'download_file':{'url':str, 'path':str}, 'generate_media':{'media_kind':str, 'prompt':str}}
SCHEMA = {'type':'object', 'required':['actions', 'summary', 'status'], 'properties':{'actions':{'type':'array', 'maxItems':4, 'items':{'type':'object', 'required':['op'], 'properties':{'op':{'type':'string', 'enum':sorted(OPS)}, **{k:{'type':'string'} for k in ['path', 'content', 'old', 'new', 'query', 'provider', 'url', 'package', 'id', 'sha256', 'media_kind', 'prompt']}, **{k:{'type':'integer'} for k in ['offset', 'start', 'lines']}, 'argv':{'type':'array', 'items':{'type':'string'}}, 'plan':{'type':'array', 'minItems':1, 'maxItems':12, 'items':{'type':'object', 'required':['title', 'criteria', 'state'], 'properties':{'title':{'type':'string'}, 'criteria':{'type':'string'}, 'state':{'type':'string', 'enum':['pending', 'running', 'done', 'blocked']}}}}}}}, 'summary':{'type':'string'}, 'status':{'type':'string', 'enum':['continue', 'done', 'revise']}, 'citations':{'type':'array', 'items':{'type':'string'}}, 'sync_target':{'type':'string', 'enum':['main', 'branch']}}}
SCHEMA['properties']['actions']['items']['properties']['jobs'] = {'type':'array', 'minItems':1, 'maxItems':2, 'items':{'type':'object', 'required':['role', 'task', 'paths'], 'properties':{'role':{'type':'string', 'enum':['architect', 'debugger', 'tester', 'coder']}, 'task':{'type':'string'}, 'paths':{'type':'array', 'items':{'type':'string'}, 'minItems':1, 'maxItems':4}}}}


def language_instruction(lang):
    if lang not in LANGS:
        raise ValueError('Unsupported language')
    extra = {'vi':' BẮT BUỘC: mọi nội dung giải thích, báo cáo và trường summary phải viết bằng tiếng Việt có dấu.', 'ja':' 説明、計画、報告、summary は必ず日本語で記述してください。', 'en':' Use English prose.', 'auto':' Match the latest user request.'}[lang]
    return 'All human-facing summaries, explanations, plans and reports MUST be written in '+LANGS[lang]+'. Do not translate JSON keys, code, identifiers, paths, package names, commands, or raw tool output. Report only confirmed tool outcomes.'+extra


def normalize_action(a):
    if not isinstance(a, dict):
        raise ValueError('Action must be an object')
    a = dict(a)
    a['op'] = ALIASES.get(a.get('op'), a.get('op'))
    if a['op'] not in OPS:
        raise ValueError('Unknown action; use documented op')
    for k, t in FIELDS[a['op']].items():
        if not isinstance(a.get(k), t):
            raise ValueError(f'{a["op"]} requires {k}')
    if a['op'] == 'delegate_review':
        from delegate_agents import validate_jobs
        a['jobs'] = validate_jobs(a['jobs'])
    if a['op'] == 'update_plan':
        from agent_harness import validate_plan
        a['plan'] = validate_plan(a['plan'])
    if a['op'] == 'run' and (not a['argv'] or not all(isinstance(x, str) for x in a['argv'])):
        raise ValueError('run requires argv array of strings')
    return a


def validate_response(obj):
    if not isinstance(obj, dict) or not isinstance(obj.get('actions'), list) or len(obj['actions'])>4 or not isinstance(obj.get('summary'), str) or obj.get('status') not in ('continue', 'done', 'revise'):
        raise ValueError('Response must contain actions, summary and valid status')
    obj = dict(obj)
    obj['actions'] = [normalize_action(a) for a in obj['actions']]
    return obj


def parse_response(text):
    text = text.strip()
    text = re.sub(r'^<think>.*?</think>\s*', '', text, flags=re.S)
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.I)
        text = re.sub(r'\s*```$', '', text)
    return json.loads(text)
