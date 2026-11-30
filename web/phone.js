'use strict';
const $ = id => document.getElementById(id);
let token = '',
  timer = 0,
  busy = false;

function line(container, label, value) {
  const e = document.createElement('div');
  e.className = 'line';
  const a = document.createElement('span'),
    b = document.createElement('b');
  a.textContent = label;
  b.textContent = value;
  e.append(a, b);
  container.append(e);
}
const roles = {
  architect: 'Kiến trúc sư',
  coder: 'Lập trình viên',
  debugger: 'Gỡ lỗi',
  tester: 'Build & Test',
  researcher: 'Nghiên cứu',
  auditor: 'Kiểm chứng',
  verifier: 'Đánh giá cuối',
  cloud: 'Cloud AI'
};
async function request(path, method = 'GET', body) {
  const r = await fetch(path, {
    method,
    headers: {
      Authorization: 'Bearer ' + token,
      'Content-Type': 'application/json'
    },
    ...(body ? {
      body: JSON.stringify(body)
    } : {}),
    cache: 'no-store'
  });
  if (!r.ok) {
    let msg;
    try {
      msg = (await r.json()).error
    } catch {}
    throw Error(msg || (r.status === 401 ? 'Mã hết hiệu lực hoặc không đúng.' : `Kết nối lỗi (${r.status})`))
  }
  return r.json()
}

function show(s) {
  $('pair').hidden = true;
  $('dashboard').hidden = false;
  $('connection').textContent = 'Đã kết nối';
  $('connection').classList.add('good');
  $('project').textContent = s.project || 'Không gian ý tưởng';
  $('updated').textContent = new Date(s.time).toLocaleTimeString();
  $('activity').textContent = (s.status === 'idle' ? 'Sẵn sàng' : s.status) + ' · ' + (roles[s.agent] || s.agent || '—') + (s.activity?.op ? ' · ' + s.activity.op : '');
  $('pause').disabled = s.operation !== 'run' || s.status === 'pausing';
  for (const id of ['agents', 'tests', 'schedules', 'learning', 'notices']) $(id).replaceChildren();
  for (const [role, model] of Object.entries(s.agents || {})) {
    const stage = s.stages?.filter(x => x.role === role).at(-1);
    line($('agents'), roles[role] || role, (s.agent === role ? '● Đang chạy · ' : stage?.status ? stage.status + ' · ' : '') + model)
  }
  line($('tests'), 'Exit code', s.test_exit ?? 'Chưa xác nhận');
  line($('tests'), 'Nguồn kiểm chứng', s.sources);
  line($('tests'), 'Git', s.sync || 'Chưa xác nhận');
  for (const x of s.schedules || []) line($('schedules'), x.name, (x.state || '') + ' · ' + (x.due || ''));
  if (!s.schedules?.length) line($('schedules'), 'Chưa có lịch', '—');
  line($('learning'), 'Tài liệu', s.learning?.count || 0);
  line($('learning'), 'Trạng thái', s.learning?.busy ? 'Đang cập nhật' : s.learning?.enabled ? 'Đã bật' : 'Đã tắt');
  for (const n of (s.notifications || []).reverse()) line($('notices'), n.level, new Date(n.time).toLocaleTimeString());
  $('error').textContent = '';
  $('command-card').hidden = !s.can_submit;
  $('submit-command').disabled = !!s.busy || !s.can_submit;
  $('remote-policy').textContent = s.can_terminal ? 'Máy tính đã cho phép chạy lệnh dự án. Không tự push hoặc dùng cloud.' : 'Chỉ chỉnh sửa workspace, không chạy terminal.';
  const target = $('target'),
    prev = target.value;
  target.replaceChildren();
  for (const x of [...(s.targets || []), {
      id: 'new',
      title: '＋ Ý tưởng mới'
    }]) {
    const o = document.createElement('option');
    o.value = x.id;
    o.textContent = x.title;
    target.append(o)
  }
  target.value = [...target.options].some(o => o.value === prev) ? prev : s.selected;
  $('replies').replaceChildren();
  for (const m of s.replies || []) {
    const el = document.createElement('article');
    el.className = 'phone-reply ' + (m.role === 'user' ? 'mine' : '');
    const label = document.createElement('small');
    label.textContent = m.role === 'user' ? 'Bạn' : roles[m.role] || 'AI';
    const text = document.createElement('p');
    text.textContent = m.text;
    el.append(label, text);
    $('replies').append(el)
  }
}
async function poll() {
  clearTimeout(timer);
  if (!token || busy) return;
  busy = true;
  try {
    show(await request('/status'))
  } catch (e) {
    $('connection').textContent = 'Mất kết nối';
    $('connection').classList.remove('good');
    $('error').textContent = e.message;
    $('pause').disabled = true
  } finally {
    busy = false;
    if (token) timer = setTimeout(poll, 2000)
  }
}
$('connect').onclick = () => {
  token = $('token').value.trim();
  $('token').value = '';
  poll()
};
$('disconnect').onclick = () => {
  token = '';
  clearTimeout(timer);
  $('dashboard').hidden = true;
  $('pair').hidden = false;
  $('connection').textContent = 'Chưa kết nối';
  $('connection').classList.remove('good')
};
$('pause').onclick = () => $('pause-dialog').showModal();
$('cancel').onclick = () => $('pause-dialog').close();
$('accept').onclick = async () => {
  $('pause-dialog').close();
  try {
    await request('/pause', 'POST');
    poll()
  } catch (e) {
    $('error').textContent = e.message
  }
};
if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/phone-sw.js').catch(() => {});

let pendingId = null;
$('submit-command').onclick = async () => {
  const prompt = $('command').value.trim();
  if (!prompt) return;
  const btn = $('submit-command');
  btn.disabled = true;
  pendingId = pendingId || (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + '-' + Math.random().toString(36).slice(2));
  try {
    await request('/submit', 'POST', {
      id: pendingId,
      prompt,
      target: $('target').value,
      mode: $('mode').value
    });
    $('receipt').textContent = 'Đã giao nhiệm vụ cho máy tính.';
    $('command').value = '';
    pendingId = null;
    poll()
  } catch (e) {
    $('receipt').textContent = e.message;
    btn.disabled = false
  }
};
$('command').addEventListener('input', () => pendingId = null);

for (const id of ['target', 'mode']) $(id).addEventListener('change', () => pendingId = null);
