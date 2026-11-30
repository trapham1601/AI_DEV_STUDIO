"""Persistent sequential automation; one running step, no silent replay."""
import datetime as dt
import json
import uuid
from pathlib import Path
from checkpoint import atomic_json


def now():
    return dt.datetime.now().astimezone()


def parse(s):
    d = dt.datetime.fromisoformat(s)
    return d.astimezone()


def create(name, steps, request, due, repeat='once'):
    if not name.strip() or not 1 <= len(steps) <= 50 or any(not x.strip() or len(x)>6000 for x in steps):
        raise ValueError('Tên và 1–50 bước, tối đa 6000 ký tự/bước.')
    if repeat not in ('once', 'daily', 'weekly'):
        raise ValueError('Lịch không hợp lệ')
    return dict(id=uuid.uuid4().hex, name=name.strip(), steps=steps, request=request, due=parse(due).isoformat(), repeat=repeat, index=0, state='queued', job=None, history=[], message='Đã lên lịch')


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.items = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else []

    def save(self):
        atomic_json(self.path, self.items)

    def add(self, item):
        self.items.append(item)
        self.save()

    def recover(self):
        for x in self.items:
            if x['state'] == 'running':
                x.update(state='blocked', message='Phiên trước bị gián đoạn. Kiểm tra checkpoint trước khi tiếp tục.')
        self.save()

    def due(self, at=None):
        at = at or now()
        return next((x for x in self.items if x['state'] == 'queued' and parse(x['due']) <= at), None)

    def start(self, x, job):
        x.update(state='running', job=job, message=f'Đang chạy bước {x["index"]+1}/{len(x["steps"])}')
        self.save()

    def finish(self, x, report, ok, at=None):
        at = at or now()
        req = x['request']
        status = report.get('status')
        valid = ok and (status == 'verified' if req.get('test') else status in ('verified', 'reviewed_unverified')) and (not req.get('auto_push') or report.get('sync') == 'pushed')
        x['history'].append(dict(step=x['index']+1, job=x['job'], status=status or 'failed', time=at.isoformat()))
        x['history'] = x['history'][-200:]
        if not valid:
            x.update(state='blocked', message='Bước chưa đạt / bị dừng. Xem báo cáo hoặc tiếp tục checkpoint.')
            self.save()
            return
        x['index'] += 1
        x['job'] = None
        if x['index']<len(x['steps']):
            x.update(state='queued', message='Bước trước hoàn tất')
            x['due'] = at.isoformat()
        elif x['repeat'] == 'once':
            x.update(state='done', message='Hoàn tất chuỗi')
        else:
            delta = dt.timedelta(days=1 if x['repeat'] == 'daily' else 7)
            d = parse(x.get('cycle_due', x['due']))
            while d <= at:
                d += delta
            x.update(state='queued', index=0, due=d.isoformat(), cycle_due=d.isoformat(), message='Hoàn tất chu kỳ; chờ lịch tiếp theo')
        self.save()
