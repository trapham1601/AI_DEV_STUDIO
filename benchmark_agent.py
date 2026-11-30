"""Offline acceptance benchmark. Runs the actual worker on disposable repositories.
No paid API or GitHub write. Real inference requires installed Ollama models.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from checkpoint import atomic_json
from orchestrator import HERE

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

CASES=[
    {'name':'bugfix','task':'Sửa hàm average trong stats.py để tính trung bình đúng, trả 0 khi danh sách rỗng. Không thay đổi test có sẵn. Chạy kiểm thử và báo cáo.','files':{'stats.py':'def average(values):\n    return sum(values)\n','test_stats.py':'import unittest\nfrom stats import average\nclass Test(unittest.TestCase):\n def test_average(self): self.assertEqual(average([1,3]),2)\n'},'hidden':'from stats import average\nassert average([2,4,9])==5\nassert average([])==0\nassert average([-4,4])==0\n'},
    {'name':'multi_file','task':'Tạo hàm normalize_name(value) trong normalize.py: bỏ khoảng trắng đầu cuối, viết thường. Sửa app.py để greeting(name) dùng hàm đó và trả về "Hello, <name>!". Giữ nguyên kiểm thử có sẵn.','files':{'app.py':'def greeting(name):\n    return "Hello, "+name+"!"\n','test_app.py':'import unittest\nfrom app import greeting\nclass Test(unittest.TestCase):\n def test_greeting(self): self.assertEqual(greeting("  ANA  "),"Hello, ana!")\n'},'hidden':'from app import greeting\nfrom normalize import normalize_name\nassert normalize_name("  MiXeD  ")=="mixed"\nassert greeting("  BOB  ")=="Hello, bob!"\n'},
    {'name':'new_feature','task':'Tạo calculator.py với safe_divide(a,b): trả a/b khi b khác 0, trả None khi b bằng 0. Tạo kiểm thử unittest thực sự cho cả hai trường hợp.','files':{},'hidden':'from calculator import safe_divide\nassert safe_divide(9,3)==3\nassert safe_divide(1,0) is None\nassert safe_divide(-10,2)==-5\n'},
]


def run_case(case, base, profile, overrides, timeout=900, runner=subprocess.run):
    root = base/case['name']/'workspace'
    job = root.parent/'job'
    root.mkdir(parents=True)
    job.mkdir()
    for name, text in case['files'].items():
        (root/name).write_text(text, encoding='utf-8')
    req = {'op':'run', 'home':str(job), 'root':str(root), 'task':case['task'], 'profile':profile, 'model_overrides':overrides, 'access_mode':'workspace', 'allow_commands':True, 'auto_push':False, 'auto_prepare':False, 'research':False, 'test':['python', '-m', 'unittest', 'discover'], 'rounds':2, 'max_calls':35, 'adaptive_harness':True, 'require_changes':True, 'require_output':not bool(case['files']), 'language':'vi', 'meta':{}}
    path = job/'request.json'
    atomic_json(path, req)
    started = time.monotonic()
    error = None
    with (job/'worker.log').open('w', encoding='utf-8') as out:
        argv = [sys.executable, '-X', 'utf8', str(HERE/'worker.py'), str(path)]
        if runner is subprocess.run:
            flags = {'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session':True}
            proc = subprocess.Popen(argv, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, **flags)
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                code = None
                error = 'Worker timeout'
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
                else:
                    proc.kill()
                    proc.wait()
        else:
            try:
                cp = runner(argv, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, timeout=timeout)
                code = cp.returncode
            except subprocess.TimeoutExpired:
                code = None
                error = 'Worker timeout'
    try:
        report = json.loads((job/'report.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        report = {}
    preserved = all((root/n).is_file() and (root/n).read_text(encoding='utf-8') == v for n, v in case['files'].items() if n.startswith('test_'))
    # The independent assertion code is never supplied to the agent, and existing tests must remain unchanged.
    hidden_pass = False
    if code == 0:
        try:
            cp = runner([sys.executable, '-I', '-c', 'import sys;sys.path.insert(0,sys.argv[1]);'+case['hidden'], str(root)], cwd=base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
            hidden_pass = cp.returncode == 0
        except subprocess.TimeoutExpired:
            error = 'Independent test timeout'
    passed = code == 0 and preserved and hidden_pass and report.get('status') == 'verified' and (report.get('test') or {}).get('exit_code') == 0
    return {'case':case['name'], 'passed':passed, 'worker_exit':code, 'reported_status':report.get('status'), 'test_exit':(report.get('test') or {}).get('exit_code'), 'original_tests_preserved':preserved, 'independent_assertions_passed':hidden_pass, 'calls':report.get('calls'), 'seconds':round(time.monotonic()-started, 2), 'error':error, 'log':str(job/'worker.log')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile', choices=['lite', 'balanced', 'power'], default='balanced')
    p.add_argument('--model', action='append', default=[], metavar='ROLE=MODEL')
    p.add_argument('--case', choices=[x['name'] for x in CASES])
    p.add_argument('--timeout', type=int, default=900)
    args = p.parse_args()
    overrides = dict(x.split('=', 1) for x in args.model)
    from model_hub import config_for
    config_for(HERE, args.profile, overrides)
    base = Path(tempfile.mkdtemp(prefix='devstudio-bench-'))
    results = []
    print('Benchmark offline. Thư mục thử nghiệm:', base, flush=True)
    for case in CASES:
        if args.case and case['name'] != args.case:
            continue
        print('Running:', case['name'], flush=True)
        result = run_case(case, base, args.profile, overrides, args.timeout)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    report = {'profile':args.profile, 'overrides':overrides, 'cases':results, 'passed':sum(x['passed'] for x in results), 'total':len(results), 'note':'Small local benchmark, not SWE-bench or proof of Codex parity.'}
    atomic_json(base/'benchmark-report.json', report)
    print('Report:', base/'benchmark-report.json')
    return 0 if all(x['passed'] for x in results) else 1
if __name__ == '__main__':
    sys.exit(main())
