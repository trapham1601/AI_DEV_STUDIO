'use strict';
// Native-looking asynchronous dialog; no browser confirm/prompt/alert.
function studioDialog(message, {
  input = false,
  value = '',
  title = 'AI Dev Studio',
  confirmLabel = null
} = {}) {
  const d = document.getElementById('studio-dialog');
  if (d.open) return Promise.resolve(input ? null : false);
  const f = d.querySelector('input');
  d.querySelector('h2').textContent = title;
  d.querySelector('p').textContent = message;
  f.hidden = !input;
  f.value = value;
  d.querySelector('[data-dialog-ok]').textContent = confirmLabel || plusText('Xác nhận', 'Confirm', '確認');
  return new Promise(resolve => {
    let done = false;
    const finish = v => {
      if (done) return;
      done = true;
      d.close();
      resolve(v)
    };
    d.querySelector('[data-dialog-cancel]').onclick = () => finish(input ? null : false);
    d.querySelector('[data-dialog-ok]').onclick = () => finish(input ? f.value : true);
    d.oncancel = e => {
      e.preventDefault();
      finish(input ? null : false)
    };
    d.onkeydown = e => {
      if (e.key === 'Enter' && input) {
        e.preventDefault();
        finish(f.value)
      }
    };
    d.showModal();
    if (input) f.focus();
    else d.querySelector('[data-dialog-cancel]').focus()
  });
}
const studioConfirm = message => studioDialog(message);
const studioPrompt = (message, value) => studioDialog(message, {
  input: true,
  value
});

function plusText(vi, en, ja) {
  const l = state?.settings?.language;
  return l === 'ja' ? ja || en : l === 'en' ? en : vi
}

function aiHubNav(p) {
  const tabs = [
    ['models', plusText('Model', 'Models', 'モデル'), 'layers'],
    ['research', plusText('Agent & Research', 'Agents & Research', 'エージェント'), 'shield'],
    ['cloud', plusText('Cloud', 'Cloud', 'クラウド'), 'spark']
  ];
  return `<div class="hub-tabs"><div><span class="hub-orb">${icon('spark')}</span><div><strong>AI Hub</strong><small>${esc(plusText('Một nơi cho toàn bộ trí tuệ','Your intelligence workspace','AIワークスペース'))}</small></div></div><nav>${tabs.map(([id,n,i])=>`<button class="${p===id?'selected':''}" data-act="page:${id}">${icon(i)}${esc(n)}</button>`).join('')}</nav></div>`
}
let cloudAdvancedOpen = false,
  cloudSelected = "openai";

function plusPage(p, s) {
  const tx = plusText;
  const b = (text, ic, act, cls = 'secondary', disabled = false) => btn(text, ic, act, cls, disabled);
  const input = (label, id, val = '', type = 'text') => `<label class="field">${esc(label)}<input type="${type}" id="${id}" value="${esc(val)}" ${type==='password'?'autocomplete="off"':''}></label>`;
  const opt2 = (v, n, sel) => `<option value="${esc(v)}" ${v===sel?'selected':''}>${esc(n)}</option>`;
  if (p === 'research') {
    const st = s.study || {},
      r = s.report?.research || {},
      roles = s.agent_models || s.model_names;
    let cards = Object.entries(roles).map(([role, name]) => {
      const effective = s.effective_models?.[role] || name;
      const m = s.agent_metrics?.[role + '|' + effective] || {},
        stage = (s.busy ? s.live_stages || [] : s.report?.stages || []).filter(x => x.role === role).at(-1);
      return `<div class="agent-profile"><div class="agent-top"><span class="model-icon">${icon(roleIcon[role])}</span><div><strong>${esc(T(role))}</strong><small>${esc(effective)}</small></div><span class="state-pill ${s.agent===role?'good':''}">${esc(s.agent===role?T('running'):stage?.status||modelState(effective).label)}</span></div><div class="agent-metrics"><span>${esc(tx('Lượt đánh giá','Evaluations','評価'))} <b>${m.runs||0}</b></span><span>${esc(tx('Hoàn tất','Completed','完了'))} <b>${m.done||0}</b></span><span>${esc(tx('Job đạt test','Verified jobs','検証済み'))} <b>${m.verified_jobs||0}</b></span></div><label class="field">${esc(tx('Đổi model cho agent','Change agent model','モデル変更'))}<select id="agent-${role}">${[...new Set([name,...Object.entries(s.models||{}).filter(([,m])=>m.state==='installed').map(([n])=>n)])].map(n=>opt2(n,n,name)).join('')}</select></label>${b(tx('Áp dụng','Apply','適用'),'check-circle','plus-agent:'+role,'secondary',s.busy)}<label class="field">${esc(tx('Nguồn suy luận','Inference provider','推論プロバイダー'))}<select id="route-${role}">${opt2('local','Ollama · Local',s.team_cloud?.routes?.[role]||'local')}${Object.entries(s.team_cloud?.providers||{}).map(([p,c])=>opt2(p,p+' / '+c.model,s.team_cloud?.routes?.[role])).join('')}</select></label>${b(tx('Gán nguồn','Assign provider','割当'),'check-circle','plus-route:'+role,'secondary',s.busy)}</div>`
    }).join('');
    return pageHead(tx('Đội ngũ & nghiên cứu', 'Agents & Research', 'エージェントと調査'), tx('Nguồn đối chiếu, đánh giá và lựa chọn agent.', 'Evidence, evaluations and agent routing.', '情報源・評価・エージェント設定')) + `<div class="page-grid">${section(tx('Học khi rảnh','Idle learning','待機中の学習'),'spark',`<div class="plus-status"><span class="dot"></span>${esc(st.busy?tx('Đang đọc tài liệu','Reading sources','資料を読込中'):st.enabled?tx('Đang bật','Enabled','有効'):tx('Đã tắt','Disabled','無効'))}</div><p>${esc(tx('Kho kiến thức có nguồn:','Cached source documents:','保存資料:'))} <b>${st.count||0}</b> · ${st.last?new Date(st.last*1000).toLocaleString():'—'}</p><p class="subtle">${esc(st.error||tx('Cập nhật mỗi 5 phút khi rảnh; không huấn luyện trọng số hoặc dùng API trả phí.','Refreshes every 5 minutes when idle; no weight training or paid calls.','待機中5分ごとに更新。重みの学習・課金APIなし。'))}</p><div class="button-row">${b(st.enabled?tx('Tắt','Disable','無効化'):tx('Bật','Enable','有効化'),'power','plus-study-toggle')}${b(tx('Cập nhật ngay','Refresh now','更新'),'refresh','plus-study-refresh','secondary',st.busy||s.busy)}${b(tx('Xóa kho','Clear cache','消去'),'trash','plus-study-clear','secondary',st.busy)}</div>`)}${section(tx('Bằng chứng nhiệm vụ','Task evidence','タスクの根拠'),'shield',`<p>${esc(tx('Lượt truy xuất','Requests','取得回数'))}: ${r.requests||0} · ${esc(tx('Nguồn','Sources','情報源'))}: ${(r.sources||[]).length}</p><p>${esc(tx('Kiểm định','Audit','監査'))}: ${esc(r.audit||'—')}</p>${s.live_tool&&s.busy?`<p class="subtle">${esc(T(s.live_tool.role))} · ${esc(s.live_tool.op||'')} ${s.live_tool.error?'⚠':''}</p>`:''}${b(tx('Mở bằng chứng','Open evidence','根拠を表示'),'globe','dock:evidence')}`)}</div>${section(tx('Ngân sách & tốc độ','Build budget & speed','構築予算と速度'),'cpu',`<div class="page-grid"><div>${input(tx('Vòng sửa lỗi (1–5)','Repair rounds (1–5)','修正回数 (1–5)'),'ai-rounds',s.settings.rounds,'number')}<p class="subtle">${esc(tx('Số chu kỳ viết code → gỡ lỗi → kiểm thử → đánh giá. Tăng nếu dự án phức tạp; giảm nếu cần nhanh. Vòng tiếp theo chỉ chạy nếu chưa đạt.','Maximum code → debug → test → review cycles. More rounds can improve recovery but take longer.','修正と検証の最大回数です。'))}</p></div><div>${input(tx('Giới hạn lượt AI (10–300)','AI calls (10–300)','AI呼び出し上限'),'ai-calls',s.settings.max_calls,'number')}<p class="subtle">${esc(tx('Tổng lượt suy luận của một nhiệm vụ, gồm cả lượt thử lại. Chạm giới hạn sẽ giữ checkpoint; không phải số token hay tiền API. Cloud có hạn mức riêng.','Maximum inference attempts, including retries. A checkpoint is kept at the limit. Cloud has a separate quota.','タスクの推論回数。クラウドは別上限です。'))}</p></div></div>${b(tx('Lưu cấu hình AI','Save AI settings','保存'),'check-circle','plus-budget','primary',s.busy)}`)}${section(tx('Đội ngũ AI','Agent team','エージェントチーム'),'layers',`<div class="agent-grid">${cards}</div><p class="subtle">${esc(tx('Các agent dùng model riêng hoặc dùng chung. Điểm đánh giá là số liệu thực tế của workflow, không phải chứng nhận độ chính xác. Dùng Model & Agent để tải model hoặc đánh giá ứng viên.','Agents can share or use separate models. Counts are workflow outcomes, not accuracy guarantees. Use Model & Agent to download or benchmark candidates.','モデルは共有または個別設定できます。評価値は実行結果です。'))}</p>${b(tx('Mở Model Hub','Open Model Hub','モデル一覧'),'layers','page:models')}`)}${section(tx('Tài liệu đã học','Cached references','保存した資料'),'book', (st.sources||[]).map(d=>`<div class="item-row"><span class="model-icon">${icon('globe')}</span><div><strong>${esc(d.title)}</strong><small>${esc(d.url)}</small></div><small>${new Date(d.checked*1000).toLocaleDateString()}</small></div>`).join('')||'<p>—</p>')}`;
  }
  if (p === 'remote') {
    const c = s.companion || {};
    return pageHead('Dev Studio Companion', tx('Giám sát riêng tư từ điện thoại.', 'Private monitoring from your phone.', 'スマートフォンからの監視')) + `<div class="page-grid">${section(tx('Kết nối thiết bị','Device connection','端末接続'),'monitor',`<div class="plus-status"><span class="dot"></span>${esc(c.enabled?tx('Đang bật','Enabled','有効'):tx('Đã tắt','Disabled','無効'))}</div><p>${esc(tx('Chỉ mở cổng localhost riêng cho ứng dụng companion; không đưa API desktop ra Internet.','Separate loopback companion port; desktop API stays private.','デスクトップAPIは公開しません。'))}</p>${b(c.enabled?tx('Tắt & thu hồi mã','Disable & revoke','停止・失効'):tx('Bật Companion','Enable Companion','有効化'),'power','plus-remote-toggle','primary')}${c.enabled?`<label class="field">${esc(tx('Mã ghép nối phiên này','Session pairing token','接続トークン'))}<input type="password" readonly id="pair-token" value="${esc(c.token)}"></label>${b(tx('Sao chép mã','Copy token','コピー'),'copy','plus-copy-token')}<label class="field">${esc(tx('Lệnh chạy trong PowerShell (đã cài Tailscale)','PowerShell (Tailscale installed)','PowerShell'))}<input id="serve-cmd" readonly value="tailscale serve --bg http://127.0.0.1:${c.port}"></label>${b(tx('Sao chép lệnh','Copy command','コピー'),'copy','plus-copy-command')}`:''}`)}${section(tx('Thiết lập điện thoại','Phone setup','スマートフォン設定'),'shield',`<ol class="plus-steps"><li>${esc(tx('Cài Tailscale trên PC và điện thoại, đăng nhập cùng tailnet riêng.','Install Tailscale on PC and phone; join the same private tailnet.','両端末を同じtailnetに接続。'))}</li><li>${esc(tx('Bật Companion, chạy lệnh Serve trên PC và mở URL HTTPS mà Tailscale in ra.','Enable Companion and run Serve on the PC; open the HTTPS URL it prints.','Serveを実行しHTTPS URLを開く。'))}</li><li>${esc(tx('Nhập mã ghép nối rồi thêm vào màn hình chính (PWA).','Enter the pairing token; add the app to your home screen (PWA).','トークンを入力してホーム画面に追加。'))}</li><li>${esc(tx('Giữ PC thức và Studio đang mở. Không dùng Funnel hoặc chuyển tiếp cổng router.','Keep PC awake and Studio open. Do not use Funnel or router port forwarding.','PCを起動したままにし、公開転送しない。'))}</li></ol><p class="subtle">${esc(tx('Xem tiến trình, agent, test và lịch. Có thể cấp quyền giao nhiệm vụ riêng.','Monitor progress, agents, tests and schedules; opt in to task submission.','監視とタスク送信。'))}</p><label class="field"><span><input type="checkbox" id="remote-command" ${c.commands?'checked':''}> ${esc(tx('Cho điện thoại gửi yêu cầu và xem hội thoại','Allow phone task submission and conversation previews','タスク送信を許可'))}</span></label><label class="field"><span><input type="checkbox" id="remote-terminal" ${c.terminal?'checked':''}> ${esc(tx('Cho agent chạy terminal trong nhiệm vụ từ xa (không sandbox)','Allow terminal in remote jobs (not sandboxed)','リモートタスクの端末実行'))}</span></label>${b(tx('Lưu quyền điện thoại','Save phone permissions','保存'),'shield','plus-remote-permissions','primary',!c.enabled)}<p class="subtle">${esc(tx('Android: mở thư mục android-companion trên Android Studio và Build APK. Không tự push GitHub hay dùng Cloud trong lệnh từ điện thoại.','Android: open android-companion in Android Studio and Build APK. Phone jobs do not auto-push or use cloud.','Android StudioでAPKを構築。'))}</p>`)}</div>`;
  }
  if (p === 'cloud') {
    const c = s.cloud || {},
      team = s.team_cloud || {},
      acc = s.account_connections || {};
    const cards = [
      ['codex', 'ChatGPT / Codex', 'code', 'account', tx('Dùng tài khoản ChatGPT qua Codex CLI. Không nhập API key.', 'ChatGPT account via Codex CLI. No API key.', 'Codex CLI でログイン。')],
      ['copilot', 'GitHub Copilot', 'github', 'account', tx('Đăng nhập GitHub Copilot qua CLI chính thức.', 'Sign in through official Copilot CLI.', '公式 CLI でログイン。')],
      ['copilot_windows', 'Microsoft Copilot Windows', 'monitor', 'manual', tx('Cầu nối thủ công: chuyển yêu cầu và phản hồi.', 'Manual handoff of prompts and replies.', '手動連携。')],
      ['openai', 'GPT API', 'spark', 'api', 'OpenAI API'],
      ['anthropic', 'Claude', 'spark', 'api', tx('API chính thức; gói Claude không cấp API cho Studio.', 'Official API; Claude subscription does not grant API access.', '公式 API。')],
      ['gemini', 'Gemini', 'spark', 'api', 'Google AI API'],
      ['deepseek', 'DeepSeek', 'spark', 'api', 'DeepSeek API'],
      ['mistral', 'Mistral', 'spark', 'api', 'Mistral API']
    ];
    const cardsHtml = cards.map(([id, label, ic, method, desc]) => {
      const x = team.providers?.[id],
        waiting = acc[id] === 'connecting';
      const status = waiting ? tx('Đang đăng nhập…', 'Signing in…', 'ログイン中') : x?.enabled ? (id === 'copilot' ? tx('Đã cấu hình · cần xác minh lượt gọi', 'Configured · verify on first call', '初回呼び出しで確認') : (method === 'api' && !x.usage?.total_tokens && !x.usage?.output_tokens ? tx('Đã cấu hình · chờ lượt gọi', 'Configured · awaiting first call', '設定済み') : tx('Đã kết nối', 'Connected', '接続済み'))) : acc[id] === 'error' ? tx('Kết nối chưa thành công', 'Connection failed', '接続失敗') : tx('Chưa kết nối', 'Not connected', '未接続');
      const action = method === 'account' ? 'plus-account:' + id : method === 'manual' ? 'plus-windows-connect' : 'plus-api-provider:' + id;
      return `<article class="connection-card ${x?.enabled?'connected':''}"><div class="connection-heading"><span class="model-icon brand-${id}">${icon(ic)}</span><strong>${esc(label)}</strong></div><small class="connection-method">${esc(method==='account'?tx('ĐĂNG NHẬP TÀI KHOẢN','ACCOUNT SIGN-IN','アカウント'):method==='manual'?tx('THỦ CÔNG','MANUAL','手動'): 'API')}</small><p>${esc(desc)}</p><span class="connection-status ${x?.enabled?'good':''}">${esc(status)}</span>${b(x?.enabled&&method==='manual'?tx('Ngắt kết nối','Disconnect','切断'):method==='account'?tx('Đăng nhập / liên kết','Sign in / link','ログイン'):method==='manual'?tx('Bật cầu nối','Enable handoff','有効化'):tx('Thiết lập API','Set up API','設定'),method==='account'?'user':'arrow',action,'secondary',s.busy||waiting)}${x?.enabled&&method!=='manual'?b(tx('Ngắt kết nối','Disconnect','切断'),'power','plus-account-off:'+id,'secondary',s.busy):''}</article>`
    }).join('');
    const selected = team.providers?.[cloudSelected] || {};
    const form = cloudAdvancedOpen ? `<section class="section cloud-config-box" id="cloud-advanced"><div class="cloud-hero"><h3>${esc(tx('Thiết lập API','API setup','API 設定'))} · ${esc(cards.find(x=>x[0]===cloudSelected)?.[1]||cloudSelected)}</h3>${b(tx('Đóng','Close','閉じる'),'x','plus-api-close')}</div><input type="hidden" id="team-provider" value="${esc(cloudSelected)}">${input('Model ID','team-model',selected.model||'')}${input('API key (session only)','team-key','','password')}${input(tx('Giới hạn lượt / nhà cung cấp','Calls per provider','回数上限'),'team-limit',selected.limit||30,'number')}${input(tx('Token đầu ra mỗi lượt','Output tokens per call','出力トークン'),'team-tokens',selected.tokens||4096,'number')}<label class="check-line"><input id="team-consent" type="checkbox"> ${esc(tx('Tôi đồng ý gửi dữ liệu được chọn và chịu phí theo nhà cung cấp.','I consent to sharing selected data and provider charges.','データ送信と課金に同意。'))}</label><div class="button-row">${b(tx('Kết nối / lưu','Connect / save','接続'),'check-circle','plus-team-save','primary',s.busy)}</div></section>` : '';
    return pageHead(tx('Kết nối AI', 'Connect AI', 'AI 接続'), tx('Một kết nối dùng cho hội thoại và các agent.', 'One connection for chat and agents.', 'チャットとエージェントの接続を統合。')) + section('Cloud Team', 'spark', `<div class="cloud-hero"><div><div class="plus-status">${esc(team.enabled?tx('Đang bật cho đội AI','Enabled for agent team','有効'):tx('Đang tắt cho đội AI','Disabled for agent team','無効'))}</div><p>${esc(tx('Chọn nhà cung cấp trực tiếp trong ô chat, hoặc chọn Hybrid để dùng đội ngũ đã gán.','Choose a provider in chat, or Hybrid to use assigned agents.','チャットで接続先を選択。'))}</p></div>${b(team.enabled?tx('Tắt đội cloud','Disable team cloud','無効化'):tx('Bật đội cloud','Enable team cloud','有効化'),'spark','plus-team-toggle','primary',s.busy)}</div><div class="connection-grid">${cardsHtml}</div><p class="subtle">${esc(tx('API key chỉ lưu trong phiên. Cloud Team bật cho tác vụ dự án; hỏi đáp trực tiếp sử dụng kết nối đã cấp quyền.','Keys are session-only. Cloud Team controls project tasks; direct chat uses authorized connections.','キーはセッションのみ。'))}</p>`) + form + `<details class="advanced-panel"><summary>${icon('file')} ${esc(tx('Nhập hội thoại từ tài khoản','Import account conversations','履歴を取込'))}</summary><div class="advanced-content"><div class="file-pick-row"><input type="file" id="export-file" accept=".json,application/json"><button class="secondary" id="export-read" data-act="plus-import-read">${esc(tx('Đọc tệp','Read file','読込'))}</button></div><label class="field">${esc(tx('Chọn hội thoại','Select conversation','会話の選択'))}<select id="export-pick"><option value="">—</option></select></label>${b(tx('Nhập vào Studio','Import into Studio','取り込む'),'download','plus-import','primary',s.busy)}</div></details>`;

  }
  if (p === 'media') return nativeMediaSection(s);

}
let imported = [];

function parseExport(obj) {
  const convs = Array.isArray(obj) ? obj : Array.isArray(obj.conversations) ? obj.conversations : [obj];
  return convs.map(c => {
    let messages = [];
    if (c.mapping && c.current_node) {
      let n = c.current_node;
      const seen = new Set();
      while (n && c.mapping[n] && !seen.has(n)) {
        seen.add(n);
        const x = c.mapping[n],
          m = x.message;
        if (m && ['user', 'assistant'].includes(m.author?.role) && Array.isArray(m.content?.parts)) {
          const text = m.content.parts.filter(p => typeof p === 'string').join('\n');
          if (text) messages.unshift({
            role: m.author.role,
            text
          })
        }
        n = x.parent
      }
    } else if (Array.isArray(c.chat_messages)) {
      messages = c.chat_messages.map(m => ({
        role: m.sender === 'human' ? 'user' : m.sender === 'assistant' ? 'assistant' : '',
        text: typeof m.text === 'string' ? m.text : Array.isArray(m.content) ? m.content.filter(x => x.type === 'text').map(x => x.text).join('\n') : ''
      })).filter(m => m.role && m.text)
    } else if (Array.isArray(c.messages)) {
      messages = c.messages.map(m => ({
        role: m.role,
        text: m.text || m.content
      })).filter(m => ['user', 'assistant'].includes(m.role) && typeof m.text === 'string')
    }
    return {
      title: String(c.title || c.name || 'Imported conversation'),
      messages
    };
  }).filter(c => c.messages.length);
}
async function plusAction(a) {
  if (a.startsWith('plus-account:')) {
    const provider = a.slice(13);
    if (!await studioConfirm(plusText('Mở đăng nhập chính thức và cho phép nguồn này nhận ngữ cảnh khi được gán cho agent? Có thể sử dụng hạn mức tài khoản.', 'Open official sign-in and allow this provider to receive context when assigned? Account quota may be used.', '公式ログインを開きますか？'))) return;
    return act('account_connect', {
      provider,
      confirmed: true
    })
  }
  if (a.startsWith('plus-account-off:')) return act('team_config', {
    provider: a.slice(17),
    enabled: false
  });
  if (a.startsWith('plus-api-provider:')) {
    $('cloud-advanced')?.remove();
    cloudSelected = a.slice(18);
    cloudAdvancedOpen = true;
    renderPage(true);
    $('cloud-advanced')?.scrollIntoView({
      behavior: 'smooth',
      block: 'nearest'
    });
    return
  }
  if (a === 'plus-api-close') {
    cloudAdvancedOpen = false;
    $('cloud-advanced')?.remove();
    renderPage(true);
    $('content-page').scrollTop = 0;
    return
  }
  if (a === 'plus-media-auto') {
    return act('media_auto_download', {
      enabled: !state.settings.media_auto_download
    })
  }
  if (a === 'plus-media-folder') return act('media_folder');

  if (a === 'plus-windows-connect') {
    if (state.team_cloud?.providers?.copilot_windows?.enabled) return act('team_config', {
      provider: 'copilot_windows',
      enabled: false
    });
    if (!await studioConfirm(plusText('Bật cầu nối thủ công? Bạn tự kiểm tra và gửi yêu cầu trong Copilot Windows, rồi dán phản hồi. Không tự động gửi dữ liệu.', 'Enable manual handoff? You review and submit requests in Copilot yourself, then paste replies. No automatic data transfer.', '手動連携を有効にしますか？'))) return;
    return act('team_config', {
      provider: 'copilot_windows',
      enabled: true,
      consent: true,
      limit: 10
    })
  }

  if (a === 'plus-windows-handoff') {
    const p = state.team_cloud?.providers?.copilot_windows?.pending;
    if (!p) return toast('Không có yêu cầu đang chờ.');
    const d = $('copilot-handoff');
    $('handoff-role').textContent = T(p.role) + ' · ' + new Date(p.expires * 1000).toLocaleTimeString();
    $('handoff-prompt').value = p.prompt;
    $('handoff-reply').value = '';
    d.dataset.request = p.id;
    if (!d.open) d.showModal();
    return
  }
  if (a === 'plus-windows-submit') {
    const d = $('copilot-handoff');
    const p = state.team_cloud?.providers?.copilot_windows?.pending;
    if (!p || p.id !== d.dataset.request) return toast('Yêu cầu đã hết hạn.');
    const text = $('handoff-reply').value;
    if (!text.trim()) return toast('Dán phản hồi JSON trước.');
    return act('copilot_handoff_submit', {
      id: p.id,
      text,
      confirmed: true
    }, () => {
      d.close();
      $('handoff-reply').value = '';
      toast('Đã chuyển phản hồi cho engine kiểm tra.')
    })
  }
  if (a === 'plus-windows-copy') {
    const el = $('handoff-prompt');
    el.select();
    try {
      if (navigator.clipboard) await navigator.clipboard.writeText(el.value);
      else document.execCommand('copy');
      toast('Đã sao chép. Bạn tự dán vào Copilot.')
    } catch (e) {
      toast('Nhấn Ctrl+C để sao chép.')
    }
    return
  }
  if (a === 'plus-windows-close') {
    $('copilot-handoff').close();
    return
  }

  if (a === 'plus-import-read') {
    try {
      const f = $('export-file').files[0];
      if (!f || f.size > 50 * 1024 * 1024) throw Error('Chọn tệp JSON dưới 50 MB.');
      imported = parseExport(JSON.parse(await f.text()));
      const sel = $('export-pick');
      sel.replaceChildren();
      imported.forEach((c, i) => {
        const o = document.createElement('option');
        o.value = i;
        o.textContent = c.title + ' · ' + c.messages.length;
        sel.append(o)
      });
      toast(imported.length + ' hội thoại')
    } catch (e) {
      toast(e.message)
    }
    return
  }
  if (a === 'plus-import') {
    const c = imported[Number($('export-pick').value)];
    if (!c) return toast('Chọn hội thoại trước.');
    if (!await studioConfirm(plusText('Nhập hội thoại này vào Studio?', 'Import this conversation?', 'この会話を取り込みますか？'))) return;
    return act('import_conversation', c, () => {
      imported = [];
      setPage('chat')
    })
  }

  if (a === 'plus-budget') return act('settings', {
    rounds: +$('ai-rounds').value,
    max_calls: +$('ai-calls').value
  });
  if (a.startsWith('plus-route:')) {
    const role = a.slice(11);
    return act('team_assign', {
      role,
      provider: $('route-' + role).value
    })
  }
  if (a === 'plus-team-save') {
    if (!$('team-consent').checked) return toast('Cần đồng ý dữ liệu và phí.');
    const d = {
      provider: $('team-provider').value,
      model: $('team-model').value,
      key: $('team-key').value,
      limit: $('team-limit').value,
      tokens: $('team-tokens').value,
      enabled: true,
      consent: true
    };
    $('team-key').value = '';
    $('team-consent').checked = false;
    return act('team_config', d, () => {
      cloudAdvancedOpen = false;
      $('cloud-advanced')?.remove();
      renderPage(true);
      $('content-page').scrollTop = 0
    })
  }
  if (a === 'plus-team-off') return act('team_config', {
    provider: $('team-provider').value,
    enabled: false
  });
  if (a === 'plus-team-toggle') {
    if (!state.team_cloud.enabled && !await studioConfirm(plusText('Cho phép các agent đã gán cloud gửi ngữ cảnh dự án và sử dụng hạn mức trả phí?', 'Allow assigned cloud agents to send project context and consume paid quota?', 'クラウド送信と課金を許可しますか？'))) return;
    return act('team_toggle', {
      enabled: !state.team_cloud.enabled
    })
  }
  if (a === 'plus-remote-permissions') {
    const commands = $('remote-command').checked,
      terminal = $('remote-terminal').checked;
    if (commands && !await studioConfirm(plusText('Cho điện thoại đã ghép nối gửi nhiệm vụ, đọc bản xem trước hội thoại' + (terminal ? ' và cho agent chạy terminal với quyền tài khoản Windows?' : '?'), 'Allow paired phone to submit tasks and view conversation previews' + (terminal ? ' and allow terminal execution?' : '?'), '端末からのタスクを許可しますか？'))) return;
    return act('remote_permissions', {
      commands,
      terminal
    })
  }
  if (a === 'plus-study-toggle') return act('study_toggle', {
    enabled: !state.study.enabled
  });
  if (a === 'plus-study-refresh') return act('study_refresh');
  if (a === 'plus-study-clear') {
    if (await studioConfirm(plusText('Xóa kho tài liệu đã lưu?', 'Clear the reference cache?', '資料を消去しますか？'))) return act('study_clear');
    return
  }
  if (a.startsWith('plus-agent:')) {
    const role = a.slice(11);
    return act('model_assign', {
      role,
      name: $('agent-' + role).value
    })
  }
  if (a === 'plus-remote-toggle') return act(state.companion.enabled ? 'companion_disable' : 'companion_enable');
  if (a === 'plus-copy-token' || a === 'plus-copy-command') {
    const e = $(a === 'plus-copy-token' ? 'pair-token' : 'serve-cmd');
    if (navigator.clipboard) await navigator.clipboard.writeText(e.value);
    else {
      e.select();
      document.execCommand('copy')
    }
    toast(plusText('Đã sao chép', 'Copied', 'コピー済み'));
    return
  }
  if (a === 'plus-cloud-save') {
    const key = $('cloud-key').value;
    const d = {
      enabled: true,
      provider: $('cloud-provider').value,
      model: $('cloud-model').value,
      key,
      consent: $('cloud-consent').checked,
      limit: $('cloud-limit').value,
      tokens: $('cloud-tokens').value
    };
    $('cloud-key').value = '';
    $('cloud-consent').checked = false;
    return act('cloud_config', d)
  }
  if (a === 'plus-cloud-off') {
    if ($('cloud-key')) $('cloud-key').value = '';
    return act('cloud_config', {
      enabled: false
    })
  }
  if (a.startsWith('plus-provider:')) return act('provider_open', {
    provider: a.slice(14)
  });
}

function plusRender() {
  if (!state) return;
  const p = state.team_cloud?.providers?.copilot_windows?.pending;
  const badge = $('handoff-indicator');
  if (badge) {
    badge.hidden = !p;
    badge.title = p ? 'Copilot Windows · ' + T(p.role) : ''
  }
  const d = $('copilot-handoff');
  if (d?.open && (!p || d.dataset.request !== p.id)) d.close();
  const sel = $('chat-provider');
  if (sel) {
    const old = sel.value || 'local',
      team = state.team_cloud || {},
      list = [
        ['local', 'Local'], ...(team.enabled ? [
          ['hybrid', 'Hybrid · AI Team']
        ] : []), ...Object.entries(team.providers || {}).filter(([id, v]) => v.enabled).map(([id, v]) => [id, ({
          openai: 'GPT API',
          anthropic: 'Claude',
          gemini: 'Gemini',
          deepseek: 'DeepSeek',
          mistral: 'Mistral',
          codex: 'ChatGPT / Codex',
          copilot: 'GitHub Copilot',
          copilot_windows: 'Copilot Windows · Manual'
        })[id] || id])
      ];
    const key = JSON.stringify(list);
    if (sel.dataset.options !== key) {
      sel.replaceChildren(...list.map(([v, n]) => {
        const o = document.createElement('option');
        o.value = v;
        o.textContent = n;
        return o
      }));
      sel.value = list.some(([v]) => v === old) ? old : 'local';
      sel.dataset.options = key
    }
    sel.title = sel.selectedOptions[0]?.textContent || 'Local';
    $('cloud-history-wrap').hidden = sel.value === 'local';
  }
  const title = $('native-title');
  if (title) title.textContent = 'AI Dev Studio';
}
window.addEventListener('pywebviewready', () => {
  document.body.classList.add('native');
  $('native-controls').hidden = false;
  document.querySelectorAll('[data-native]').forEach(b => b.onclick = async () => {
    const method = b.dataset.native;
    if (method === 'close' && state?.busy) {
      toast(plusText('Tác vụ đang chạy; hãy thu nhỏ hoặc tạm dừng.', 'Task running; minimize or pause first.', 'タスク実行中'));
      return
    }
    if (method === 'close' && !await studioConfirm(plusText('Đóng AI Dev Studio?', 'Close AI Dev Studio?', '終了しますか？'))) return;
    await window.pywebview.api[method]()
  })
});

function nativeMediaSection(s) {
  const m = s.local_media || {},
    models = m.models || {};
  return section(plusText('Model sáng tạo tích hợp', 'Integrated creative models', '生成モデル'), 'palette', `<p class="muted">${esc(plusText('Tự gọi từ hội thoại Local hoặc trong tác vụ xây dựng. Không cần ComfyUI hay workflow JSON. Model tải lần đầu khi cần, sau đó dùng offline.','Called automatically from local chat or build. No ComfyUI or JSON workflow. Weights download on first use.','必要時に自動使用。'))}</p><div class="connection-grid media-grid">${Object.entries(models).map(([k,v])=>`<article class="connection-card"><div class="connection-heading"><span class="model-icon">${icon(k==='image'?'palette':k==='audio'?'music':'file')}</span><strong>${esc({image:'Image',audio:'Audio',video:'Video'}[k])}</strong></div><small>${esc(v.id)}</small><span class="connection-status ${v.cached?'good':''}">${esc(v.cached?'Đã tạo thành công / cache':'Chưa có cache xác nhận')}</span></article>`).join('')}</div><p class="subtle">${m.runtime?'Runtime đã cài':'Runtime cần Python 3.11/3.12 · INSTALL_MEDIA_RUNTIME.bat nếu thiếu'} · ${esc(plusText('Cần ổ trống, tải nhiều GB; kiểm tra giấy phép model trước khi dùng thương mại.','Requires disk space, several GB downloads; check model licenses before commercial use.','容量とライセンスを確認。'))}</p><div class="button-row">${btn(s.settings.media_auto_download?'Tự tải: Bật':'Tự tải: Tắt','download','plus-media-auto','secondary',s.busy)}${btn('Mở thư mục kết quả','folder','plus-media-folder')}</div>`)
}
