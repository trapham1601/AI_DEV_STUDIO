'use strict';
const $ = id => document.getElementById(id),
  esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  } [c]));
const icons = {
  code: '<path d="m8 6-6 6 6 6m8-12 6 6-6 6m-2-16-4 20"/>',
  chat: '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l1.5-4A8.5 8.5 0 1 1 21 11.5Z"/><path d="M8 10h8M8 14h5"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  'folder-plus': '<path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM12 11v6m-3-3h6"/>',
  workflow: '<rect x="3" y="3" width="6" height="6" rx="2"/><rect x="15" y="15" width="6" height="6" rx="2"/><path d="M6 9v8a2 2 0 0 0 2 2h7M9 6h8a2 2 0 0 1 2 2v7"/>',
  layers: '<path d="m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 16l10 5 10-5"/>',
  github: '<path d="M9 19c-4 1.5-4-2-6-2.5m12 5v-4a3.5 3.5 0 0 0-1-2.5c3.3-.4 6.5-1.6 6.5-7A5.5 5.5 0 0 0 19 4.2c.1-.4.6-2-.2-3.2 0 0-1.5-.5-4.7 1.8a16 16 0 0 0-4.2 0C6.7.5 5.2 1 5.2 1 4.4 2.2 4.9 3.8 5 4.2a5.5 5.5 0 0 0-1.5 3.8c0 5.4 3.2 6.6 6.5 7a3.5 3.5 0 0 0-1 2.5v4" transform="translate(0 1) scale(.98)"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="m10 2-.7 3-2 .9-2.7-1.5-2 3.5 2.4 2v2.2L2.6 14l2 3.5 2.7-1.5 2 .9.7 3h4l.7-3 2-.9 2.7 1.5 2-3.5-2.4-1.9V10l2.4-2.1-2-3.5-2.7 1.5-2-.9L14 2z" transform="translate(0 1)"/>',
  monitor: '<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4"/>',
  chevron: '<path d="m9 18 6-6-6-6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  history: '<path d="M3 11a9 9 0 1 1 3 7m-3-13v6h6M12 7v5l4 2"/>',
  terminal: '<rect x="2" y="3" width="20" height="18" rx="3"/><path d="m6 8 4 4-4 4m7 0h5"/>',
  'panel-left': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  'panel-right': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12a2 2 0 0 0 4 0"/>',
  shield: '<path d="M12 3 3 7v5c0 5 9 9 9 9s9-4 9-9V7zM9 12l2 2 4-4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
  sliders: '<path d="M4 5h16M4 12h16M4 19h16"/><circle cx="8" cy="5" r="2" fill="currentColor"/><circle cx="15" cy="12" r="2" fill="currentColor"/><circle cx="10" cy="19" r="2" fill="currentColor"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  'arrow-up': '<path d="M12 20V4m-7 7 7-7 7 7"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1"/>',
  'git-branch': '<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="6" r="2"/><path d="M6 7v10m12-9c0 5-4 5-12 5"/>',
  'check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  x: '<path d="m6 6 12 12M18 6 6 18"/>',
  play: '<path d="m8 5 12 7-12 7z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  power: '<path d="M12 2v10m5-7a9 9 0 1 1-10 0"/>',
  spark: '<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z"/>',
  user: '<circle cx="12" cy="8" r="3"/><path d="M5 20v-2a7 7 0 0 1 14 0v2"/>',
  bug: '<path d="M8 6a4 4 0 0 1 8 0v10a4 4 0 0 1-8 0ZM3 9h5m8 0h5M3 14h5m8 0h5M5 20l3-3m8 0 3 3M9 3 7 1m8 2 2-2M12 7v13"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
  file: '<path d="M6 3h8l5 5v13H6zM14 3v5h5M9 13h7m-7 4h7"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h2m4 0h2m-8 3h2"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/>',
  refresh: '<path d="M20 7a9 9 0 0 0-15-1L2 9m0-6v6h6m-4 8a9 9 0 0 0 15 1l3-3m0 6v-6h-6"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  palette: '<path d="M12 3a9 9 0 1 0 0 18h2a2 2 0 0 0 1-4 1.5 1.5 0 0 1 1-3h2a3 3 0 0 0 3-3 9 9 0 0 0-9-8Z"/><circle cx="7" cy="10" r="1"/><circle cx="11" cy="6" r="1"/><circle cx="16" cy="8" r="1"/>'
};

function icon(n) {
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[n]||icons.spark}</svg>`
}

function hydrate(el = document) {
  el.querySelectorAll('[data-icon]').forEach(x => {
    if (!x.querySelector(':scope > svg')) x.insertAdjacentHTML('afterbegin', icon(x.dataset.icon))
  })
}
// The UI language and model language are independent of technical identifiers.
const tr = {
  vi: {
    newChat: 'Cuộc trò chuyện mới',
    workspace: 'KHÔNG GIAN LÀM VIỆC',
    chat: 'Hội thoại',
    projects: 'Dự án',
    automation: 'Tự động hóa',
    models: 'Model & Agent',
    settings: 'Cài đặt',
    recent: 'GẦN ĐÂY',
    readonly: 'Chỉ đọc',
    buildMode: 'Xây dựng',
    chatMode: 'Trao đổi',
    terminalPermission: 'Cho phép chạy lệnh',
    autoPush: 'Tự push khi test đạt',
    testCmd: 'Lệnh kiểm thử (JSON array)',
    chatAgent: 'Agent trao đổi',
    composerNote: 'Enter gửi · Shift + Enter xuống dòng',
    logs: 'Nhật ký',
    tests: 'Kiểm thử',
    evidence: 'Nguồn',
    run: 'Chạy',
    overview: 'TỔNG QUAN',
    prompt: 'Mô tả ý tưởng hoặc yêu cầu của bạn…',
    idea: 'Không gian ý tưởng',
    noProject: 'Chưa chọn dự án',
    ready: 'Sẵn sàng',
    running: 'Đang xử lý',
    pausing: 'Đang lưu checkpoint',
    error: 'Cần kiểm tra',
    you: 'Bạn',
    architect: 'Kiến trúc sư',
    coder: 'Lập trình viên',
    debugger: 'Gỡ lỗi',
    tester: 'Build & Test',
    researcher: 'Nghiên cứu',
    auditor: 'Kiểm chứng',
    verifier: 'Đánh giá cuối',
    assistant: 'AI Dev Studio',
    welcome: 'Bạn muốn xây dựng',
    welcome2: 'điều gì hôm nay?',
    welcomeText: 'Bắt đầu với ý tưởng, một thư mục trống hoặc dự án đang phát triển. Đội ngũ agent sẽ cùng bạn biến yêu cầu thành mã nguồn.',
    ideaCard: 'Bắt đầu từ ý tưởng',
    ideaDesc: 'Tạo dự án mới từ mô tả của bạn',
    openCard: 'Mở mã nguồn',
    openDesc: 'Nhập thư mục hoặc GitHub',
    researchCard: 'Nghiên cứu kỹ thuật',
    researchDesc: 'Trao đổi hoặc tìm tài liệu',
    resumeCard: 'Tiếp tục công việc',
    resumeDesc: 'Khôi phục checkpoint đã lưu',
    installed: 'Đã cài',
    missing: 'Chưa cài',
    unknown: 'Chưa kiểm tra',
    blocked: 'Bị chặn',
    download: 'Tải',
    refresh: 'Kiểm tra',
    allModels: 'Tải model còn thiếu',
    modelHint: 'Các trọng số chạy cục bộ qua Ollama. Trạng thái được kiểm tra trực tiếp.',
    device: 'Thiết bị',
    github: 'GitHub',
    noData: 'Chưa có dữ liệu',
    files: 'Tệp thay đổi',
    next: 'Lịch sắp tới',
    none: 'Không có',
    seeAll: 'Xem chi tiết',
    sources: 'nguồn',
    account: 'Tài khoản',
    permission: 'Quyền thực thi',
    verified: 'Test đạt · đã review',
    reviewed_unverified: 'Đã review · chưa có test xác nhận',
    incomplete: 'Chưa hoàn tất',
    paused: 'Đã lưu checkpoint',
    newProject: 'Tạo dự án mới',
    projectName: 'Tên dự án',
    source: 'Đường dẫn thư mục hoặc URL GitHub',
    import: 'Nhập / Clone',
    importHint: 'Tạo bản sao để bảo vệ mã nguồn gốc.',
    open: 'Mở',
    save: 'Lưu',
    lang: 'Ngôn ngữ',
    theme: 'Giao diện',
    profile: 'Cấu hình model',
    cpu: 'Chỉ dùng CPU',
    radius: 'Bo góc',
    blur: 'Độ mờ kính',
    accent: 'Màu nhấn',
    schedule: 'Lập lịch',
    scheduleName: 'Tên chuỗi',
    steps: 'Mỗi dòng là một bước (tối đa 50)',
    due: 'Thời gian chạy',
    repeat: 'Lặp lại',
    once: 'Một lần',
    daily: 'Hằng ngày',
    weekly: 'Hằng tuần',
    scheduler: 'Bật bộ lập lịch khi ứng dụng mở',
    runNow: 'Chạy ngay',
    remove: 'Xóa',
    checkpoints: 'Checkpoint',
    notifications: 'Thông báo',
    resume: 'Tiếp tục',
    login: 'Đăng nhập',
    gitHint: 'Git thao tác trên nhánh AI riêng. Tự push chỉ khi có remote và test đạt.',
    gitReview: 'Xem diff',
    gitCommit: 'Commit',
    gitPush: 'Push',
    gitPull: 'Pull',
    gitPR: 'Pull request',
    status: 'Trạng thái',
    testResult: 'Kết quả kiểm thử',
    noTest: 'Chưa có lệnh kiểm thử bắt buộc.',
    noEvidence: 'Chưa có bằng chứng đã truy xuất.',
    commandHint: 'Nhập argv JSON, không dùng shell.',
    fullConfirm: 'Full Access cho phép chạy lệnh và dùng Internet với quyền tài khoản Windows. Đây không phải sandbox. Chỉ dùng cho workspace tin cậy. Tiếp tục?',
    stopConfirm: 'Buộc dừng có thể làm thao tác đang chạy chưa hoàn tất. Tiếp tục?',
    retryConfirm: 'Lệnh cũ có thể đã chạy một phần. Chấp nhận chạy lại?',
    confirmGit: 'Xác nhận thao tác Git?',
    confirmTerminal: 'Cho phép thực thi lệnh này?',
    noProjectHint: 'Chế độ Xây dựng sẽ tự tạo workspace khi chưa có dự án.',
    chatHint: 'Chế độ Trao đổi không chỉnh sửa file.',
    fileList: 'Mã nguồn',
    rounds: 'Vòng sửa lỗi',
    calls: 'Giới hạn lượt AI',
    cancel: 'Đóng',
    reset: 'Tùy chỉnh',
    runStatus: 'Đang chạy',
    finish: 'Hoàn tất'
  },
  en: {
    newChat: 'New conversation',
    workspace: 'WORKSPACE',
    chat: 'Conversation',
    projects: 'Projects',
    automation: 'Automation',
    models: 'Models & agents',
    settings: 'Settings',
    recent: 'RECENT',
    readonly: 'Read only',
    buildMode: 'Build',
    chatMode: 'Discuss',
    terminalPermission: 'Allow commands',
    autoPush: 'Auto push after tests',
    testCmd: 'Test command (JSON array)',
    chatAgent: 'Discussion agent',
    composerNote: 'Enter sends · Shift + Enter adds a line',
    logs: 'Logs',
    tests: 'Tests',
    evidence: 'Evidence',
    run: 'Run',
    overview: 'OVERVIEW',
    prompt: 'Describe your idea or task…',
    idea: 'Idea space',
    noProject: 'No project selected',
    ready: 'Ready',
    running: 'Working',
    pausing: 'Saving checkpoint',
    error: 'Needs attention',
    you: 'You',
    architect: 'Architect',
    coder: 'Developer',
    debugger: 'Debugger',
    tester: 'Build & Test',
    researcher: 'Researcher',
    auditor: 'Evidence auditor',
    verifier: 'Final verifier',
    assistant: 'AI Dev Studio',
    welcome: 'What will you',
    welcome2: 'build today?',
    welcomeText: 'Start with an idea, an empty folder or an existing codebase. Your agents turn your request into working code.',
    ideaCard: 'Start from an idea',
    ideaDesc: 'Create a project from your description',
    openCard: 'Open a codebase',
    openDesc: 'Import a folder or GitHub repository',
    researchCard: 'Technical research',
    researchDesc: 'Discuss or find documentation',
    resumeCard: 'Continue your work',
    resumeDesc: 'Restore a saved checkpoint',
    installed: 'Installed',
    missing: 'Not installed',
    unknown: 'Unchecked',
    blocked: 'Blocked',
    download: 'Download',
    refresh: 'Refresh',
    allModels: 'Download missing models',
    modelHint: 'Weights run locally with Ollama. Installation status is checked directly.',
    device: 'Device',
    github: 'GitHub',
    noData: 'No data yet',
    files: 'Changed files',
    next: 'Upcoming schedule',
    none: 'None',
    seeAll: 'View details',
    sources: 'sources',
    account: 'Account',
    permission: 'Permissions',
    verified: 'Tests passed · reviewed',
    reviewed_unverified: 'Reviewed · no confirmed tests',
    incomplete: 'Incomplete',
    paused: 'Checkpoint saved',
    newProject: 'Create project',
    projectName: 'Project name',
    source: 'Folder path or GitHub URL',
    import: 'Import / Clone',
    importHint: 'A copy protects the original source.',
    open: 'Open',
    save: 'Save',
    lang: 'Language',
    theme: 'Appearance',
    profile: 'Model profile',
    cpu: 'CPU only',
    radius: 'Corner radius',
    blur: 'Glass blur',
    accent: 'Accent color',
    schedule: 'Schedule',
    scheduleName: 'Workflow name',
    steps: 'One step per line (max 50)',
    due: 'Run time',
    repeat: 'Repeat',
    once: 'Once',
    daily: 'Daily',
    weekly: 'Weekly',
    scheduler: 'Enable scheduler while app is open',
    runNow: 'Run now',
    remove: 'Remove',
    checkpoints: 'Checkpoints',
    notifications: 'Notifications',
    resume: 'Resume',
    login: 'Sign in',
    gitHint: 'Git works on a separate AI branch. Auto push requires a remote and passing tests.',
    gitReview: 'View diff',
    gitCommit: 'Commit',
    gitPush: 'Push',
    gitPull: 'Pull',
    gitPR: 'Pull request',
    status: 'Status',
    testResult: 'Test result',
    noTest: 'No required test command recorded.',
    noEvidence: 'No retrieved evidence yet.',
    commandHint: 'Enter a JSON argv array, no shell.',
    fullConfirm: 'Full Access allows commands and Internet access as your Windows user. It is not an OS sandbox. Use only trusted workspaces. Continue?',
    stopConfirm: 'Force stop may leave an unfinished action. Continue?',
    retryConfirm: 'The interrupted command may already have run partly. Retry?',
    confirmGit: 'Confirm Git operation?',
    confirmTerminal: 'Allow execution of this command?',
    noProjectHint: 'Build mode creates a workspace when needed.',
    chatHint: 'Discuss mode does not edit files.',
    fileList: 'Source files',
    rounds: 'Repair rounds',
    calls: 'AI call limit',
    cancel: 'Close',
    reset: 'Customize',
    runStatus: 'Running',
    finish: 'Complete'
  },
  ja: {
    newChat: '新しい会話',
    workspace: 'ワークスペース',
    chat: '会話',
    projects: 'プロジェクト',
    automation: '自動化',
    models: 'モデルとエージェント',
    settings: '設定',
    recent: '最近',
    readonly: '読み取り専用',
    buildMode: '開発',
    chatMode: '相談',
    terminalPermission: 'コマンド実行を許可',
    autoPush: 'テスト成功後に自動 push',
    testCmd: 'テストコマンド (JSON 配列)',
    chatAgent: '相談エージェント',
    composerNote: 'Ctrl + Enter で送信 · ログは別表示',
    logs: 'ログ',
    tests: 'テスト',
    evidence: '根拠資料',
    run: '実行',
    overview: '概要',
    prompt: 'アイデアや作業内容を入力…',
    idea: 'アイデア空間',
    noProject: 'プロジェクト未選択',
    ready: '準備完了',
    running: '処理中',
    pausing: 'チェックポイント保存中',
    error: '要確認',
    you: 'あなた',
    architect: '設計',
    coder: '開発',
    debugger: 'デバッグ',
    tester: 'ビルドとテスト',
    researcher: '調査',
    auditor: '検証',
    verifier: '最終レビュー',
    assistant: 'AI Dev Studio',
    welcome: '今日は何を',
    welcome2: '作りますか？',
    welcomeText: 'アイデア、空のフォルダー、既存コードから開発を始めましょう。',
    ideaCard: 'アイデアから開始',
    ideaDesc: '説明からプロジェクトを作成',
    openCard: 'コードを開く',
    openDesc: 'フォルダーまたは GitHub',
    researchCard: '技術調査',
    researchDesc: '資料を調べる・相談する',
    resumeCard: '作業を再開',
    resumeDesc: '保存済みチェックポイント',
    installed: 'インストール済み',
    missing: '未インストール',
    unknown: '未確認',
    blocked: '停止中',
    download: 'ダウンロード',
    refresh: '更新',
    allModels: '不足モデルを取得',
    modelHint: 'Ollama でローカル実行。インストール状態を直接確認します。',
    device: 'デバイス',
    github: 'GitHub',
    noData: 'データなし',
    files: '変更ファイル',
    next: '次の予定',
    none: 'なし',
    seeAll: '詳細を見る',
    sources: '資料',
    account: 'アカウント',
    permission: '権限',
    verified: 'テスト成功・レビュー済み',
    reviewed_unverified: 'レビュー済み・テスト未確認',
    incomplete: '未完了',
    paused: '保存済み',
    newProject: 'プロジェクト作成',
    projectName: 'プロジェクト名',
    source: 'フォルダーまたは GitHub URL',
    import: 'インポート / Clone',
    importHint: '元のコードを保護するためコピーします。',
    open: '開く',
    save: '保存',
    lang: '言語',
    theme: '外観',
    profile: 'モデル構成',
    cpu: 'CPU のみ',
    radius: '角の丸み',
    blur: 'ぼかし',
    accent: 'アクセント色',
    schedule: 'スケジュール',
    scheduleName: 'ワークフロー名',
    steps: '1行1ステップ（最大50）',
    due: '実行日時',
    repeat: '繰り返し',
    once: '一度',
    daily: '毎日',
    weekly: '毎週',
    scheduler: 'アプリ起動中にスケジュールを実行',
    runNow: '今すぐ実行',
    remove: '削除',
    checkpoints: 'チェックポイント',
    notifications: '通知',
    resume: '再開',
    login: 'ログイン',
    gitHint: 'AI 専用ブランチを使用。自動 push にはリモートとテスト成功が必要です。',
    gitReview: '差分を見る',
    gitCommit: 'Commit',
    gitPush: 'Push',
    gitPull: 'Pull',
    gitPR: 'Pull request',
    status: '状態',
    testResult: 'テスト結果',
    noTest: '必須テストは未実行です。',
    noEvidence: '資料はまだありません。',
    commandHint: 'JSON の argv 配列を入力。シェル不可。',
    fullConfirm: 'Full Access は Windows ユーザー権限でコマンドとネット接続を許可します。OS サンドボックスではありません。続けますか？',
    stopConfirm: '強制停止すると処理が中断される場合があります。続けますか？',
    retryConfirm: '中断されたコマンドを再実行しますか？',
    confirmGit: 'Git 操作を実行しますか？',
    confirmTerminal: 'コマンドを実行しますか？',
    noProjectHint: '開発モードで必要に応じて新規作成します。',
    chatHint: '相談モードではファイルを編集しません。',
    fileList: 'ソースファイル',
    rounds: '修正回数',
    calls: 'AI 呼び出し上限',
    cancel: '閉じる',
    reset: 'カスタム',
    runStatus: '実行中',
    finish: '完了'
  }
};
const palettes = {
  nebula: {
    name: 'Obsidian Nebula',
    bg: '#0c0d19',
    shell: 'rgba(17,18,32,.76)',
    panel: 'rgba(30,30,49,.68)',
    panel2: 'rgba(45,44,66,.52)',
    text: '#f1f0fa',
    muted: '#b0aec4',
    faint: '#86869c',
    line: '#b9b3df22',
    accent: '#aa8bff',
    accent2: '#7152d2',
    gradient: 'linear-gradient(130deg,#7855db,#5940b1)'
  },
  graphite: {
    name: 'Graphite Pro',
    bg: '#111214',
    shell: 'rgba(24,25,28,.83)',
    panel: 'rgba(35,36,40,.77)',
    panel2: 'rgba(53,55,61,.55)',
    text: '#f6f6f7',
    muted: '#b7bac3',
    faint: '#8c909c',
    line: '#b6bec51e',
    accent: '#a6c4ff',
    accent2: '#668ad4',
    gradient: 'linear-gradient(135deg,#4468ae,#344d8d)'
  },
  lavender: {
    name: 'Lavender Frost',
    bg: '#eee9f7',
    shell: 'rgba(252,249,255,.72)',
    panel: 'rgba(255,255,255,.65)',
    panel2: 'rgba(220,207,242,.50)',
    text: '#292237',
    muted: '#655a76',
    faint: '#756b85',
    line: '#72609629',
    accent: '#6946bc',
    accent2: '#8868cc',
    gradient: 'linear-gradient(130deg,#8554ca,#6543a9)',
    light: true
  },
  pearl: {
    name: 'Pearl Light',
    bg: '#e9edf4',
    shell: 'rgba(255,255,255,.77)',
    panel: 'rgba(255,255,255,.7)',
    panel2: 'rgba(213,224,239,.6)',
    text: '#253047',
    muted: '#53637b',
    faint: '#667690',
    line: '#65799f26',
    accent: '#395eaa',
    accent2: '#4b78ce',
    gradient: 'linear-gradient(130deg,#4e75c6,#345496)',
    light: true
  },
  ocean: {
    name: 'Deep Ocean',
    bg: '#081922',
    shell: 'rgba(14,31,41,.77)',
    panel: 'rgba(22,47,61,.67)',
    panel2: 'rgba(43,70,83,.55)',
    text: '#e9f7fc',
    muted: '#aac4d0',
    faint: '#89a3b4',
    line: '#8ad5e522',
    accent: '#70dce7',
    accent2: '#3494c0',
    gradient: 'linear-gradient(130deg,#267fa9,#20637e)'
  },
  aurora: {
    name: 'Aurora',
    bg: '#110d20',
    shell: 'rgba(25,20,42,.78)',
    panel: 'rgba(42,31,64,.7)',
    panel2: 'rgba(62,43,83,.57)',
    text: '#f8f0fc',
    muted: '#c5b0d4',
    faint: '#a18caf',
    line: '#d1a7e62c',
    accent: '#ed9bf2',
    accent2: '#9b5be3',
    gradient: 'linear-gradient(130deg,#aa4fb7,#7242bc)'
  },
  forest: {
    name: 'Forest Night',
    bg: '#101c19',
    shell: 'rgba(20,34,29,.8)',
    panel: 'rgba(31,51,42,.73)',
    panel2: 'rgba(45,70,57,.56)',
    text: '#e8f5ed',
    muted: '#a8c5b5',
    faint: '#89a695',
    line: '#a2d0b323',
    accent: '#86d5a3',
    accent2: '#3c9e77',
    gradient: 'linear-gradient(130deg,#318d70,#21654e)'
  },
  rose: {
    name: 'Rose Quartz',
    bg: '#f4e9ee',
    shell: 'rgba(255,250,252,.8)',
    panel: 'rgba(255,255,255,.66)',
    panel2: 'rgba(238,211,226,.54)',
    text: '#442a3b',
    muted: '#76586a',
    faint: '#856a7a',
    line: '#a2688828',
    accent: '#9e427d',
    accent2: '#bd6391',
    gradient: 'linear-gradient(130deg,#ad558e,#883e70)',
    light: true
  }
};
Object.assign(tr.vi, {
  autoMode: 'Tự động',
  composerNote: 'Enter để gửi · Shift + Enter xuống dòng',
  autoPush: 'Auto Push · tự chuẩn bị repo riêng tư & test',
  autoHint: 'Tự động phân biệt hỏi đáp và yêu cầu xây dựng',
  modelHub: 'Kho model',
  modelHint: 'Chọn model local bất kỳ theo vai trò. Danh mục tự cập nhật khi có mạng.'
});
Object.assign(tr.en, {
  autoMode: 'Auto',
  composerNote: 'Enter to send · Shift + Enter for newline',
  autoPush: 'Auto Push · private repo & tests',
  autoHint: 'Automatically route chat or build',
  modelHub: 'Model hub'
});
Object.assign(tr.ja, {
  autoMode: '自動',
  composerNote: 'Enter で送信 · Shift + Enter で改行',
  autoPush: '自動 push · 非公開 repo とテスト',
  autoHint: '会話と開発を自動振り分け',
  modelHub: 'モデルハブ'
});
Object.assign(tr.vi, {
  selectMessages: 'Chọn tin nhắn',
  cancelSelection: 'Hủy chọn',
  deleteSelected: 'Xóa đã chọn',
  deleteMessage: 'Xóa tin nhắn',
  deleteChat: 'Xóa hội thoại',
  renameChat: 'Đổi tên hội thoại',
  deleteConfirm: 'Xóa nội dung hội thoại đã chọn? Mã nguồn, checkpoint, lịch tự động và nhật ký tác vụ vẫn được giữ.',
  continueReply: 'Tiếp tục trả lời',
  interruptedReply: 'Phản hồi chưa hoàn tất',
  syncMode: 'Đích Auto Push',
  syncBranch: 'Nhánh riêng',
  syncMain: 'Ghi đè main',
  syncAuto: 'AI tự quyết định',
  syncHint: 'Main: thay nội dung, giữ lịch sử và tạo nhánh sao lưu. Auto: AI đề xuất, kiểm tra rủi ro trước khi chọn.',
  syncConfirm: 'Cho phép thay nội dung main bằng bản đã kiểm thử? Main cũ sẽ được lưu trong nhánh sao lưu. Quyền này áp dụng khi bật Auto Push cho nhiệm vụ.',
  syncSelected: 'Đã chọn đích đồng bộ',
  noDeleteBusy: 'Tạm dừng hoặc hoàn tất tác vụ trước khi xóa.'
});
Object.assign(tr.en, {
  selectMessages: 'Select messages',
  cancelSelection: 'Cancel selection',
  deleteSelected: 'Delete selected',
  deleteMessage: 'Delete message',
  deleteChat: 'Delete chat',
  renameChat: 'Rename chat',
  deleteConfirm: 'Delete selected chat content? Source files, checkpoints, schedules and job logs are retained.',
  continueReply: 'Continue answer',
  interruptedReply: 'Incomplete response',
  syncMode: 'Auto Push target',
  syncBranch: 'Separate branch',
  syncMain: 'Replace main',
  syncAuto: 'AI decides',
  syncHint: 'Main replaces the tree, preserves history and creates a backup. Auto checks risk before choosing.',
  syncConfirm: 'Allow replacing main with the tested snapshot? The previous main is saved in a backup branch. This applies to tasks with Auto Push enabled.',
  syncSelected: 'Sync target selected',
  noDeleteBusy: 'Pause or finish the task before deleting.'
});
Object.assign(tr.ja, {
  selectMessages: 'メッセージを選択',
  cancelSelection: '選択を解除',
  deleteSelected: '選択を削除',
  deleteMessage: 'メッセージを削除',
  deleteChat: '会話を削除',
  renameChat: '会話名を変更',
  deleteConfirm: '選択した会話を削除しますか？ソース、チェックポイント、ログとスケジュールは保持します。',
  continueReply: '回答を続ける',
  interruptedReply: '未完了の回答',
  syncMode: 'Push 先',
  syncBranch: '別ブランチ',
  syncMain: 'main を上書き',
  syncAuto: 'AI が判断',
  syncHint: 'main の履歴を保持しバックアップを作成します。自動ではリスクを検査します。',
  syncConfirm: 'テスト済みの内容で main を更新しますか？以前の main はバックアップに保存します。',
  syncSelected: 'Push 先を設定しました',
  noDeleteBusy: 'タスクを停止または完了してください。'
});
icons.trash = '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>';
icons.edit = '<path d="m14 5 5 5M4 20l4-1 13-13-4-4L4 15z"/>';
icons.select = '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8 12 3 3 5-6"/>';
let selecting = false,
  selectedMessages = new Set(),
  recentKey = '',
  pushMode = 'branch';
let state = null,
  page = 'chat',
  dock = 'terminal',
  renderKey = '',
  pageKey = '',
  selectedSession = null,
  fullConfirmed = false,
  requestInFlight = false,
  toastTimer = null,
  modelProfile = null;
const key = document.querySelector('meta[name=studio-key]').content;
Object.assign(tr.vi, {
  researchLab: 'Research & Agent Lab',
  companionPage: 'Giám sát từ xa',
  cloudPage: 'AI kết nối',
  cloudHistory: 'Gửi cả lịch sử hội thoại (tùy chọn)',
  cancelDialog: 'Hủy',
  cloud: 'Cloud AI'
});
Object.assign(tr.en, {
  researchLab: 'Research & Agent Lab',
  companionPage: 'Companion',
  cloudPage: 'Connected AI',
  cloudHistory: 'Include chat history (optional)',
  cancelDialog: 'Cancel',
  cloud: 'Cloud AI'
});
Object.assign(tr.ja, {
  researchLab: '調査・エージェント',
  companionPage: 'リモート監視',
  cloudPage: '接続AI',
  cloudHistory: '会話履歴を含める（任意）',
  cancelDialog: 'キャンセル',
  cloud: 'クラウドAI'
});

function T(k) {
  const l = state?.settings?.language;
  return (tr[l === 'auto' ? 'vi' : l] || tr.vi)[k] || tr.en[k] || k
}
const roleIcon = {
  architect: 'layers',
  coder: 'code',
  debugger: 'bug',
  tester: 'terminal',
  researcher: 'globe',
  auditor: 'shield',
  verifier: 'check-circle',
  assistant: 'spark',
  user: 'user'
};
const roleModel = {
  researcher: 'architect',
  auditor: 'debugger',
  verifier: 'architect'
};
// V6.2: help is local, works offline, and never invokes AI or changes permissions.
icons.book = '<path d="M12 6v15M3 4h5a4 4 0 0 1 4 3 4 4 0 0 1 4-3h5v15h-5a4 4 0 0 0-4 2 4 4 0 0 0-4-2H3z"/>';
Object.assign(tr.vi, {
  helpPage: 'Hướng dẫn',
  helpShortcut: 'Lệnh & hướng dẫn · F1',
  copyMessage: 'Sao chép tin nhắn',
  copyConversation: 'Sao chép cuộc trò chuyện',
  copied: 'Đã sao chép',
  copyFailed: 'Không thể sao chép. Hãy bôi đen và nhấn Ctrl+C.'
});
Object.assign(tr.en, {
  helpPage: 'Help',
  helpShortcut: 'Commands & help · F1',
  copyMessage: 'Copy message',
  copyConversation: 'Copy conversation',
  copied: 'Copied',
  copyFailed: 'Copy failed. Select text and press Ctrl+C.'
});
Object.assign(tr.ja, {
  helpPage: '使い方',
  helpShortcut: 'コマンドとヘルプ · F1',
  copyMessage: 'メッセージをコピー',
  copyConversation: '会話をコピー',
  copied: 'コピーしました',
  copyFailed: 'コピーできません。テキストを選択して Ctrl+C を押してください。'
});
const helpGroups = [{
  title: ['Bắt đầu & điều khiển', 'Getting started', '基本操作'],
  ic: 'chat',
  items: [{
    cmd: '/help',
    d: ['Mở hướng dẫn ngay trong ứng dụng, không gọi AI.', 'Open this guide without an AI call.', 'AIを呼び出さずにヘルプを開きます。']
  }, {
    cmd: 'Enter / Shift + Enter',
    d: ['Enter gửi yêu cầu; Shift + Enter xuống dòng. Ctrl + K tạo hội thoại mới; F1 mở hướng dẫn.', 'Enter sends; Shift + Enter adds a line. Ctrl + K creates a chat; F1 opens help.', 'Enter で送信、Shift + Enter で改行。Ctrl + K で新規会話、F1 でヘルプ。']
  }, {
    cmd: 'Local / Hybrid / Cloud',
    d: ['Local chỉ dùng model trên máy; Hybrid dùng đội đã phân công; nguồn Cloud cần kết nối và có thể mất phí.', 'Local uses on-device models; Hybrid uses assigned agents; Cloud needs a connection and may incur fees.', 'Local は端末内モデル、Hybrid は割り当てたチーム、Cloud は接続と料金が必要な場合があります。']
  }, {
    cmd: 'Auto / Xây dựng / Trao đổi',
    d: ['Tự động phân loại; Xây dựng dùng công cụ; Trao đổi chỉ trả lời, không sửa file.', 'Auto routes requests; Build uses tools; Discuss answers without editing files.', 'Auto は自動分類、Build はツールを使用、Discuss はファイルを編集しません。']
  }, {
    cmd: 'Read Only / Workspace / Full Access',
    d: ['Chỉ đọc không sửa file; Workspace cấp quyền tùy chọn; Full Access cho chạy lệnh theo quyền Windows, không phải sandbox.', 'Read only cannot edit; Workspace uses configured permissions; Full Access runs as your Windows user, not in a sandbox.', '読み取り専用は編集不可。Workspace は設定された権限、Full Access は Windows ユーザー権限で実行（サンドボックスなし）。']
  }]
}, {
  title: ['Mục tiêu dài hạn · Goal', 'Long-running goals', '長期目標'],
  ic: 'workflow',
  items: [{
    cmd: '/goal <mục tiêu>',
    example: ['/goal Sửa lỗi kết nối và vượt qua các bài kiểm thử hiện có', '/goal Fix connection failures and pass the existing tests', '/goal 接続エラーを修正し既存テストを通過する'],
    d: ['Tạo mục tiêu dài hạn. Cần workspace có test, Local, Workspace hoặc Full Access, quyền Terminal và tắt Auto Push. Tối đa 3 lượt trong ngân sách AI.', 'Create a persistent goal. Requires an existing testable workspace, Local, Workspace or Full Access, terminal permission and Auto Push off. Up to 3 attempts within the AI budget.', 'テスト可能なワークスペース、Local、Workspace または Full Access、ターミナル許可、Auto Push オフが必要。AI予算内で最大3回。']
  }, {
    cmd: '/goal',
    example: '/goal',
    d: ['Xem mục tiêu, trạng thái, số lượt và kết quả kiểm thử.', 'View goal, state, attempts and tests.', '目標・状態・試行回数・テストを確認。']
  }, {
    cmd: '/goal pause',
    example: '/goal pause',
    d: ['Dừng các lượt tiếp theo; không ngắt lệnh đang chạy. Dùng Stop để tạm dừng worker tại checkpoint.', 'Pause subsequent attempts, not a running command. Stop pauses the worker at a checkpoint.', '次の試行を停止。実行中のコマンドは中断しません。Stop でチェックポイント停止。']
  }, {
    cmd: '/goal resume',
    example: '/goal resume',
    d: ['Tiếp tục mục tiêu đang tạm dừng khi rảnh. Nếu worker bị gián đoạn, dùng Checkpoint để phục hồi.', 'Resume a paused goal when idle. Recover an interrupted worker using Checkpoint.', '待機中に一時停止した目標を再開。中断した worker は Checkpoint で復旧。']
  }, {
    cmd: '/goal clear',
    example: '/goal clear',
    d: ['Xóa mục tiêu khi rảnh, không xóa mã nguồn hoặc checkpoint.', 'Clear the goal when idle; preserve source and checkpoints.', '待機中に目標を削除。ソースとチェックポイントは保持。']
  }]
}, {
  title: ['Lập trình & kế hoạch', 'Coding & planning', '開発と計画'],
  ic: 'code',
  items: [{
    cmd: 'Tạo dự án / Create project',
    example: ['Hãy tạo một ứng dụng Python quản lý công việc, viết mã nguồn và kiểm thử.', 'Build a Python task manager with source code and tests.', 'Python のタスク管理アプリを作成しテストしてください。'],
    d: ['Chế độ Xây dựng có thể tự tạo workspace khi chưa chọn dự án.', 'Build can create a workspace if none is selected.', 'Build はプロジェクト未選択時にワークスペースを作成できます。']
  }, {
    cmd: 'Review / Phân tích',
    example: ['Xem toàn bộ mã nguồn và đề xuất những điểm cần nâng cấp, chưa sửa file.', 'Review the codebase and recommend improvements without editing files.', 'コードをレビューし、編集せず改善点を提案してください。'],
    d: ['Yêu cầu đánh giá chỉ đọc; báo cáo có thể chỉ bao phủ một phần dự án.', 'Read-only review; the report may cover only part of the project.', '読み取り専用レビュー。レポートの対象範囲は限定される場合があります。']
  }, {
    cmd: 'Bước 3 / Bước 3 đâu?',
    example: ['bước 3', 'step 3', 'bước 3'],
    d: ['Thực hiện hoặc hỏi trạng thái bước đã có trong kế hoạch đúng hội thoại và workspace. Không có kế hoạch thì không tự bịa.', 'Execute or ask about an existing plan step in the current chat and workspace. No invented steps.', '現在の会話とワークスペースの計画ステップを実行・確認します。']
  }, {
    cmd: 'Queue / Steering',
    d: ['Gửi yêu cầu mới để xếp hàng; nhấn Điều chỉnh ở vùng tiến độ để đổi mục tiêu tại checkpoint. Không tự hoàn tác file đã sửa.', 'Send to queue; use Adjust in progress panel to steer at a checkpoint. Existing edits are retained.', '送信でキューに追加。進捗の調整ボタンでチェックポイント時に方向変更。既存編集は保持。']
  }, {
    cmd: 'Automation / Tự động hóa',
    d: ['Tự động hóa → Lập lịch: mỗi dòng là một bước (tối đa 50), đặt thời gian và chu kỳ; bật bộ lập lịch. Ứng dụng phải đang mở.', 'Automation → Schedule: one step per line (max 50), choose time and recurrence, enable scheduler. App must be running.', 'Automation で1行1ステップ（最大50）、時刻と繰り返しを設定しスケジューラを有効化。アプリの起動が必要。']
  }, {
    cmd: 'Checkpoint / Continue',
    d: ['Nhấn Stop để lưu checkpoint; mở biểu tượng lịch sử và chọn Tiếp tục. Xác nhận nếu cần chạy lại lệnh chưa rõ kết quả.', 'Use Stop to save a checkpoint; open history and select Resume. Confirm retry of uncertain commands.', 'Stop で保存し、履歴から再開。不明なコマンドの再実行は確認が必要。']
  }]
}, {
  title: ['GitHub & kiểm thử', 'GitHub & testing', 'GitHub とテスト'],
  ic: 'github',
  items: [{
    cmd: 'Clone GitHub',
    example: 'https://github.com/OWNER/REPOSITORY',
    d: ['Thay OWNER/REPOSITORY bằng repo thực; hoặc Dự án → Nhập / Clone. Chỉ đọc repo có quyền truy cập.', 'Replace OWNER/REPOSITORY with your repo; or use Projects → Import / Clone. Access rights apply.', 'OWNER/REPOSITORY を実際のリポジトリに変更。アクセス権が必要。']
  }, {
    cmd: 'Đã push lên GitHub chưa?',
    example: ['Đã push lên GitHub chưa?', 'Has the code been pushed to GitHub?', 'GitHub push status?'],
    d: ['Kiểm tra trạng thái đồng bộ. Đối chiếu nhánh đích, SHA và số file thay đổi; nhánh không đổi không có code mới.', 'Check sync status, target branch, SHA and changed files; unchanged branches contain no new code.', '同期先、SHA、変更ファイルを確認。同一ブランチに新しいコードはありません。']
  }, {
    cmd: 'Auto Push · Branch / Main / Auto',
    d: ['Tự commit/push sau khi kiểm thử đạt. Branch giữ main; Main cập nhật cây file và sao lưu; Auto đánh giá rủi ro. Cần GitHub đã xác thực và remote hợp lệ.', 'Commit/push after passing tests. Branch preserves main; Main updates the tree and backs it up; Auto assesses risk. Requires valid GitHub authentication and remote.', 'テスト成功後に commit/push。Branch は main を保持、Main はバックアップして更新、Auto はリスク評価。認証と remote が必要。']
  }, {
    cmd: '["python", "-m", "unittest", "discover"]',
    d: ['Ví dụ lệnh JSON trong thiết lập kiểm thử hoặc Terminal. Chọn đúng framework dự án; không chạy lệnh không tin cậy.', 'Example JSON command for test settings or Terminal. Use the actual test framework; only trusted commands.', 'テスト設定またはターミナルの JSON コマンド例。適切なフレームワークと信頼できるコマンドを使用。']
  }, {
    cmd: '/verify / /build / /test',
    example: '/verify',
    d: ['Chạy build/test thật trên workspace hiện tại với quyền Terminal. Không gọi model, không sửa code hoặc push; xem kết quả từng lệnh.', 'Run real build/test in the current workspace with terminal permission. No model, edits or push.', '現在のワークスペースでビルド・テストを実行。AIやpushは使用しません。']
  }, {
    cmd: '/verify status',
    example: '/verify status',
    d: ['Đọc biên nhận build/test gần nhất của đúng workspace, không gọi AI.', 'Read the latest real verification receipt without a model.', '実際の検証記録を表示します。']
  }, {
    cmd: '/verify retry',
    example: '/verify retry',
    d: ['Chạy lại lượt build/test trước của workspace khi đã cấp quyền; không nối văn bản giả vào báo cáo cũ.', 'Run the previous verification again with permission.', '許可を得て再検証します。']
  }, {
    cmd: 'Worktree / Review hunk',
    d: ['Dự án → Worktree mới từ HEAD đã commit; GitHub → Review từng hunk để hoàn tác phần văn bản chưa stage. Kiểm thử lại sau khi sửa.', 'Projects → new worktree from committed HEAD; GitHub → hunk review to revert unstaged text changes. Retest afterward.', 'Projects でコミット済み HEAD の worktree。GitHub で未ステージの差分を部分取消。変更後は再テスト。']
  }]
}, {
  title: ['Công cụ AI & xử lý lỗi', 'AI tools & troubleshooting', 'AIツールと問題解決'],
  ic: 'layers',
  items: [{
    cmd: 'AI Hub / Models / Agent & Research / Cloud',
    d: ['Tải và đổi model, gán agent, kiểm tra cloud, chỉnh vòng sửa lỗi và tổng lượt AI. Research là quyền nghiên cứu, không bắt buộc ở mọi tác vụ.', 'Install and assign models, connect cloud, set repair rounds and call budget. Research grants access, not mandatory on every task.', 'モデル取得・割当、クラウド接続、修正回数とAI予算の設定。Research は権限であり必須ではありません。']
  }, {
    cmd: 'Local media',
    example: ['Tạo một ảnh minh họa robot trợ lý AI.', 'Generate an illustration of an AI assistant robot.', 'AIアシスタントのロボット画像を生成してください。'],
    d: ['Yêu cầu tạo ảnh, âm thanh hoặc video ngay trong chat. Local tải runtime và trọng số khi cần; tốc độ và khả năng tùy phần cứng.', 'Request images, audio or video in chat. Local downloads runtime and weights on demand; capability depends on hardware.', 'チャットで画像・音声・動画を依頼。必要時に実行環境と重みを取得。性能はハードウェア次第。']
  }, {
    cmd: 'MCP / AGENTS.md / SKILL.md',
    d: ['Cài đặt → Quản lý MCP: công cụ cục bộ cần xác nhận thủ công. AGENTS.md và Skills là hướng dẫn dự án; chưa phải hệ sinh thái đầy đủ.', 'Settings → MCP manager: local tools require manual confirmation. AGENTS.md and Skills provide project instructions; partial support.', 'Settings の MCP 管理は手動確認が必要。AGENTS.md と Skills はプロジェクト指示（部分対応）。']
  }, {
    cmd: 'Companion',
    d: ['Mục Giám sát từ xa: bật Companion, ghép nối qua Tailscale HTTPS, cấp quyền trên PC. Máy tính phải hoạt động.', 'Companion: enable, pair over Tailscale HTTPS, grant permissions on PC. Keep the PC running.', 'Companion を有効化し Tailscale HTTPS でペアリング。PC で権限を設定し稼働を維持。']
  }, {
    cmd: 'Bôi đen / Ctrl + C / Copy',
    d: ['Kéo chuột chọn văn bản hoặc code; Ctrl+C sao chép vùng chọn. Biểu tượng Copy dưới tin nhắn sao chép bản gốc; trên thanh tiêu đề sao chép toàn bộ hội thoại.', 'Drag to select text or code; Ctrl+C copies selection. Message Copy copies original text; top toolbar copies the entire conversation.', 'ドラッグで選択、Ctrl+C でコピー。メッセージのコピーは原文、上部のコピーは会話全体。']
  }, {
    cmd: 'Terminal / Nhật ký / Kiểm thử / Nguồn',
    d: ['Nếu AI chậm hoặc không thực hiện đúng, mở dock để xem log, test và nguồn. Stop lưu checkpoint; không coi lời AI là bằng chứng đã hoàn thành.', 'For slow or incorrect tasks, open the dock for logs, tests and sources. Stop saves a checkpoint; AI claims are not proof of completion.', '遅延や不具合時は dock でログ・テスト・情報源を確認。Stop で保存。AI の主張だけでは完了の証拠になりません。']
  }]
}];

function helpLang() {
  return state?.settings?.language === 'ja' ? 2 : state?.settings?.language === 'en' ? 1 : 0
}

function helpText(a) {
  return Array.isArray(a) ? a[helpLang()] : a
}

function helpPage() {
  const tx = (vi, en, ja) => helpText([vi, en, ja]);
  return `<div class="guide-page">${pageHead(T('helpPage'),tx('Sổ tay sử dụng AI Dev Studio · V6.2','AI Dev Studio handbook · V6.2','AI Dev Studio ハンドブック · V6.2'))}<div class="guide-hero"><div class="guide-emblem">${icon('book')}</div><div><strong>${esc(tx('Tìm chức năng hoặc câu lệnh','Find commands and features','コマンドと機能を検索'))}</strong><p>${esc(tx('Chọn Chèn vào chat để điền ví dụ; không tự gửi hoặc thay đổi quyền.','Insert an example into chat without sending or changing permissions.','例を入力欄に挿入。自動送信や権限変更は行いません。'))}</p></div></div><label class="guide-search">${icon('search')}<input id="guide-query" type="search" aria-label="Search help" placeholder="${esc(tx('Tìm kiếm: goal, GitHub, copy…','Search: goal, GitHub, copy…','検索: goal, GitHub, copy…'))}"></label><div class="guide-index">${helpGroups.map((g,i)=>`<button class="chip" data-guide-section="${i}">${icon(g.ic)}${esc(helpText(g.title))}</button>`).join('')}</div><p id="guide-empty" hidden>${esc(tx('Không tìm thấy nội dung phù hợp.','No matching topics.','該当する項目がありません。'))}</p>${helpGroups.map((g,i)=>`<section class="page-section guide-group" id="guide-group-${i}"><h2>${icon(g.ic)}${esc(helpText(g.title))}</h2>${g.items.map((m,j)=>`<article class="guide-item" data-guide-item="${i}:${j}"><div class="guide-description"><code>${esc(m.cmd)}</code><p>${esc(helpText(m.d))}</p></div><div class="guide-actions">${m.example?`<button class="secondary" data-guide-insert="${i}:${j}" title="${esc(helpText(m.example))}">${icon('arrow')}${esc(tx('Chèn vào chat','Insert','挿入'))}</button><button class="icon-button" data-guide-copy="${i}:${j}" title="${esc(T('copyMessage'))}" aria-label="${esc(T('copyMessage'))}">${icon('copy')}</button>`:''}</div></article>`).join('')}</section>`).join('')}</div>`
}

function filterHelp() {
  const q = $('guide-query');
  if (!q) return;
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').toLowerCase();
  const terms = norm(q.value.trim()).split(/\s+/).filter(Boolean);
  let found = 0;
  document.querySelectorAll('.guide-group').forEach(g => {
    let count = 0;
    g.querySelectorAll('.guide-item').forEach(item => {
      const [i, j] = item.dataset.guideItem.split(':').map(Number);
      const m = helpGroups[i].items[j],
        hay = norm([helpText(helpGroups[i].title), m.cmd, helpText(m.d), helpText(m.example) || ''].join(' '));
      item.hidden = !terms.every(t => hay.includes(t));
      if (!item.hidden) count++
    });
    g.hidden = !count;
    found += count
  });
  $('guide-empty').hidden = !!found
}
async function guideInsert(value) {
  const prompt = $('prompt');
  if (prompt.value.trim() && !await studioConfirm(helpText(['Thay nội dung đang soạn bằng ví dụ này?', 'Replace the current draft with this example?', '現在の下書きをこの例に置き換えますか？']))) return;
  setPage('chat');
  prompt.value = value;
  prompt.focus()
}

function copyConversation() {
  if (!state) return;
  const messages = state.session.messages || [];
  if (!messages.length) {
    toast(T('noData'));
    return
  }
  copyText(messages.map(m => `${T(m.role==='user'?'you':m.role==='system'?'status':m.role)}${m.time?' · '+time(m.time):''}\n${m.text||''}`).join('\n\n---\n\n'))
}

function wireHelp() {
  document.addEventListener('input', e => {
    if (e.target.id === 'guide-query') filterHelp()
  });
  document.addEventListener('click', e => {
    const item = e.target.closest('[data-guide-insert],[data-guide-copy],[data-guide-section]');
    if (!item) return;
    if (item.dataset.guideSection !== undefined) {
      const group = $('guide-group-' + item.dataset.guideSection);
      if (group?.hidden) {
        $('guide-query').value = '';
        filterHelp()
      }
      group?.scrollIntoView({
        block: 'start',
        behavior: 'smooth'
      });
      return
    }
    const [i, j] = (item.dataset.guideInsert ?? item.dataset.guideCopy).split(':').map(Number), value = helpText(helpGroups[i].items[j].example);
    if (item.dataset.guideInsert !== undefined) guideInsert(value);
    else copyText(value)
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'F1' && !e.isComposing) {
      e.preventDefault();
      if (state) setPage('help')
    }
  });
  $('copy-conversation').onclick = copyConversation
}

function toast(s) {
  $('toast').textContent = s;
  $('toast').classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $('toast').classList.remove('visible'), 5000)
}
async function api(action, data = {}) {
  const r = await fetch('/api', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Studio-Key': key
    },
    body: JSON.stringify({
      action,
      data
    })
  });
  const x = await r.json();
  if (!x.ok) throw Error(x.error);
  return x.result
}
async function act(action, data = {}, success) {
  if (requestInFlight) return;
  requestInFlight = true;
  try {
    const r = await api(action, data);
    if (r?.session) {
      state = r;
      render()
    }
    if (success) await success(r)
  } catch (e) {
    toast(e.message)
  } finally {
    requestInFlight = false
  }
}

function textLocale() {
  document.documentElement.lang = state.settings.language === 'auto' ? 'vi' : state.settings.language;
  document.querySelectorAll('[data-t]').forEach(e => {
    const s = T(e.dataset.t);
    if (e.dataset.icon) {
      const svg = e.querySelector('svg');
      e.replaceChildren();
      if (svg) e.append(svg);
      e.append(document.createTextNode(s))
    } else e.textContent = s
  });
  document.querySelectorAll('[data-ph]').forEach(e => e.placeholder = T(e.dataset.ph))
}

function applyTheme() {
  const s = state.settings,
    p = palettes[s.theme] || palettes.nebula;
  const root = document.documentElement;
  for (const k of ['bg', 'shell', 'panel', 'panel2', 'text', 'muted', 'faint', 'line', 'accent', 'accent2', 'gradient']) root.style.setProperty('--' + k, p[k]);
  const a = s.accent || p.accent;
  root.style.setProperty('--accent', a);
  if (a !== p.accent) root.style.setProperty('--gradient', `linear-gradient(130deg,color-mix(in srgb,${a} 68%,#211544),color-mix(in srgb,${a} 48%,#17102d))`);
  root.style.setProperty('--radius', s.radius + 'px');
  root.style.setProperty('--blur', s.blur + 'px');
  root.style.setProperty('color-scheme', p.light ? 'light' : 'dark');
  root.style.setProperty('--good', p.light ? '#18784e' : '#64d9aa');
  root.style.setProperty('--warn', p.light ? '#985918' : '#f4b975');
  root.style.setProperty('--bad', p.light ? '#b3314e' : '#ff8a9b')
}

function btn(label, ic, action, cls = 'secondary', disabled = false) {
  return `<button class="${cls}" data-act="${esc(action)}" ${disabled?'disabled':''}>${icon(ic)}${esc(label)}</button>`
}

function card(title, ic, body, extra = '') {
  return `<div class="inspector-card"><div class="card-head">${icon(ic)}<strong>${esc(title)}</strong>${extra}</div>${body}</div>`
}

function mini(k, v) {
  return `<div class="mini-line"><span>${esc(k)}</span><span>${esc(v)}</span></div>`
}

function link(k, action) {
  return `<button class="soft-link" data-act="${esc(action)}">${esc(k)}${icon('arrow')}</button>`
}

function gb(x) {
  return x ? `${(x/1073741824).toFixed(1)} GiB` : '—'
}

function time(s) {
  try {
    return new Date(s).toLocaleTimeString(document.documentElement.lang, {
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch {
    return ''
  }
}

function modelState(n) {
  if (/^(openai|anthropic|gemini|deepseek|mistral|copilot)\//.test(n)) return {
    label: 'Cloud',
    cls: 'good'
  };
  const m = state.models[n] || {};
  const d = state.downloads[n];
  if (d && state.current?.op === 'setup' && d.status !== 'success') {
    return {
      label: d.total ? `${Math.min(100,Math.round(d.completed/d.total*100))}%` : d.status,
      cls: 'warn'
    }
  }
  if (m.state === 'installed') return {
    label: T('installed'),
    cls: 'good'
  };
  if (m.state === 'missing') return {
    label: T('missing'),
    cls: 'warn'
  };
  return {
    label: T(m.state || 'unknown'),
    cls: ''
  }
}

function reportStatus(s) {
  return T(s || 'noData')
}
let inspectorKey = '';

function renderInspector() {
  const ss = state,
    key = JSON.stringify([ss.agent, ss.models, ss.model_names, ss.effective_models, ss.team_cloud, ss.downloads, ss.github, ss.device, ss.report, ss.automations, ss.sync_label, ss.session.root, ss.settings.language, ss.projects]);
  if (key === inspectorKey) return;
  inspectorKey = key;
  const s = state,
    p = s.projects.find(x => x.root === s.session.root),
    r = s.report || {},
    models = Object.entries(s.effective_models || s.model_names).slice(0, 4),
    active = s.agent && s.model_names[s.agent] ? s.agent : roleModel[s.agent] || s.agent;
  let rows = models.map(([role, n]) => {
    const m = modelState(n);
    return `<div class="model-row ${active===role?'active':''}"><span class="model-icon">${icon(roleIcon[role])}</span><div class="model-info"><strong>${esc(T(role))}</strong><small>${esc(n)}</small></div><span class="state-pill ${active===role?'good':m.cls}">${esc(active===role?T('running'):m.label)}</span></div>`
  }).join('');
  const g = s.github,
    gs = g.state === 'connected' ? 'good' : g.state === 'signed_out' ? 'warn' : '';
  const next = s.automations.filter(a => a.state === 'queued' || a.state === 'running').sort((a, b) => a.due.localeCompare(b.due))[0];
  const c = r.changes || {};
  const files = [...(c.added || []), ...(c.modified || []), ...(c.deleted || [])];
  const d = s.device,
    rs = r.research || {};
  let mem = d.ram ? `${gb(d.ram.total-d.ram.available)} / ${gb(d.ram.total)}` : '—';
  let graph = d.ram ? `<div class="meter"><i style="width:${Math.max(0,Math.min(100,d.ram.percent))}%"></i></div>` : '';
  $('inspector-content').innerHTML = card(T('models'), 'layers', rows + link(T('seeAll'), 'page:models')) + card('GitHub', 'github', `<div class="small-status"><span class="state-pill ${gs}">${esc(g.label)}</span></div>${mini('Branch',p?.meta?.branch||'—')}<p>${esc(s.sync_label||'')}</p>${r.sync_details?.target?mini(T('syncMode'),r.sync_details.target):''}${r.sync_details?.backup?mini('Backup',r.sync_details.backup):''}${link(T('seeAll'),'page:github')}`) + card(T('automation'), 'calendar', next ? `<p><strong>${esc(next.name)}</strong></p>${mini(T('next'),new Date(next.due).toLocaleString())}${mini(T('status'),`${next.index+1}/${next.steps.length}`)}${link(T('seeAll'),'page:automation')}` : `<p>${esc(T('none'))}</p>${link(T('schedule'),'page:automation')}`) + card(T('files'), 'git-branch', `<div class="changes-numbers"><span class="plus">+${(c.added||[]).length}</span><span>~${(c.modified||[]).length}</span><span class="minus">−${(c.deleted||[]).length}</span></div>${files.slice(0,3).map(f=>`<p>${icon('file')} ${esc(f)}</p>`).join('')}${link(T('seeAll'),'dock:git')}`) + card(T('evidence'), 'globe', `<p>${rs.sources?.length||0} ${esc(T('sources'))}</p>${rs.sources?.slice(0,2).map(x=>`<p>${esc(x.title||x.url)}</p>`).join('')||''}${link(T('seeAll'),'dock:evidence')}`) + card(T('device'), 'monitor', `<p>${esc(d.name||T('unknown'))}</p>${mini('RAM',mem)}${graph}${mini('GPU',d.gpu?.[0]?.name||'—')}${link(T('seeAll'),'page:device')}`);
}
async function copyText(s) {
  s = String(s ?? '');
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(s);
      toast(T('copied'));
      return true
    }
  } catch (e) {}
  return fallbackCopy(s)
}

function fallbackCopy(s) {
  const sel = window.getSelection(),
    ranges = [];
  if (sel)
    for (let i = 0; i < sel.rangeCount; i++) ranges.push(sel.getRangeAt(i).cloneRange());
  const active = document.activeElement,
    x = document.createElement('textarea');
  x.value = s;
  x.style.cssText = 'position:fixed;left:0;top:0;opacity:0;pointer-events:none;';
  document.body.append(x);
  let ok = false;
  try {
    x.focus({
      preventScroll: true
    });
    x.select();
    ok = document.execCommand('copy') === true
  } catch (e) {} finally {
    x.remove();
    if (active?.isConnected) active.focus({
      preventScroll: true
    });
    if (sel && ranges.length) {
      sel.removeAllRanges();
      for (const r of ranges) sel.addRange(r)
    }
  }
  toast(T(ok ? 'copied' : 'copyFailed'));
  return ok
}
// Keep selection and mouse drags intact while a streaming reply is being refreshed.
let chatPointer = false;

function chatTextSelected() {
  const sel = window.getSelection(),
    ms = $('messages');
  return !!(sel && !sel.isCollapsed && sel.rangeCount && sel.getRangeAt(0).intersectsNode(ms))
}
$('messages').addEventListener('pointerdown', e => {
  if (e.button === 0 && !e.target.closest('button,input,audio,video')) chatPointer = true
});
window.addEventListener('pointerup', () => {
  chatPointer = false
});
window.addEventListener('pointercancel', () => {
  chatPointer = false
});
window.addEventListener('blur', () => {
  chatPointer = false
});

function copyMessageButton(m) {
  const copy = document.createElement('button');
  copy.type = 'button';
  copy.className = 'icon-button copy-message';
  copy.title = T('copyMessage');
  copy.setAttribute('aria-label', copy.title);
  copy.innerHTML = icon('copy');
  copy.onclick = () => copyText(m.text);
  return copy
}
// Safe DOM-only Markdown subset; never execute model-generated HTML or load remote media.
function inlineMD(parent, text) {
  let pos = 0;
  const re = /(`[^`\n]+`|\*\*[^*\n]+\*\*|__[^_\n]+__|\*[^*\n]+\*|\[[^\]\n]+\]\(https?:\/\/[^)\s]+\))/g;
  for (const m of text.matchAll(re)) {
    parent.append(document.createTextNode(text.slice(pos, m.index)));
    const v = m[0];
    let e;
    if (v.startsWith('`')) {
      e = document.createElement('code');
      e.textContent = v.slice(1, -1)
    } else if (v.startsWith('**') || v.startsWith('__')) {
      e = document.createElement('strong');
      e.textContent = v.slice(2, -2)
    } else if (v.startsWith('*')) {
      e = document.createElement('em');
      e.textContent = v.slice(1, -1)
    } else {
      e = document.createElement('a');
      e.textContent = v.slice(1, v.indexOf(']'));
      e.href = v.slice(v.indexOf('](') + 2, -1);
      e.target = '_blank';
      e.rel = 'noopener noreferrer'
    }
    parent.append(e);
    pos = m.index + v.length
  }
  parent.append(document.createTextNode(text.slice(pos)))
}

function prose(parent, text) {
  let list = null,
    para = null;
  const lines = String(text).replace(/\r\n/g, '\n').split('\n');
  for (let i = 0; i < lines.length; i++) {
    let line = lines[i];
    if (/^\s*```/.test(line)) {
      list = para = null;
      const lang = line.trim().slice(3),
        code = [];
      while (++i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i]);
      const b = document.createElement('div');
      b.className = 'codeblock';
      const bar = document.createElement('div');
      bar.className = 'codebar';
      const label = document.createElement('span');
      label.textContent = lang || 'code';
      const copy = document.createElement('button');
      copy.className = 'icon-button';
      copy.innerHTML = icon('copy');
      copy.title = T('copyMessage');
      copy.setAttribute('aria-label', copy.title);
      copy.onclick = () => copyText(code.join('\n'));
      bar.append(label, copy);
      const pre = document.createElement('pre');
      pre.textContent = code.join('\n');
      b.append(bar, pre);
      parent.append(b);
      continue
    }
    if (!line.trim()) {
      list = para = null;
      continue
    }
    const heading = line.match(/^(#{1,6})\s+(.+)$/),
      boldHead = line.match(/^\*\*(.+?)\*\*:?\s*$/),
      item = line.match(/^\s*([-+*]|\d+\.)\s+(.+)$/);
    if (heading || boldHead) {
      list = para = null;
      const e = document.createElement('h3');
      inlineMD(e, heading ? heading[2] : boldHead[1]);
      parent.append(e)
    } else if (item) {
      para = null;
      const tag = /^\d/.test(item[1]) ? 'OL' : 'UL';
      if (!list || list.tagName !== tag) {
        list = document.createElement(tag);
        if (tag === 'OL') list.start = parseInt(item[1], 10);
        parent.append(list)
      }
      const li = document.createElement('li');
      inlineMD(li, item[2]);
      list.append(li)
    } else {
      list = null;
      if (!para) {
        para = document.createElement('p');
        parent.append(para)
      } else para.append(document.createTextNode('\n'));
      inlineMD(para, line)
    }
  }
}

function clearSelection() {
  selecting = false;
  selectedMessages.clear();
  renderKey = ''
}

function refreshSelection() {
  const n = selectedMessages.size;
  $('selection-count').textContent = String(n);
  $('delete-selected').disabled = !n || state.busy;
  $('select-messages').title = T(selecting ? 'cancelSelection' : 'selectMessages');
  $('select-messages').classList.toggle('selected', selecting);
  $('selection-bar').hidden = !selecting
}
async function deleteMessages(ids) {
  if (state.busy) return toast(T('noDeleteBusy'));
  if (!ids.length || !await studioConfirm(T('deleteConfirm'))) return;
  return act('delete_messages', {
    session: state.session.id,
    ids
  }, () => {
    clearSelection();
    render()
  })
}

function messageControl(m) {
  const box = document.createElement('div');
  box.className = 'message-actions';
  box.append(copyMessageButton(m));
  if (!m.streaming && m.id) {
    const del = document.createElement('button');
    del.className = 'icon-button delete-message';
    del.innerHTML = icon('trash');
    del.title = T('deleteMessage');
    del.disabled = state.busy;
    del.onclick = () => deleteMessages([m.id]);
    box.append(del);
    if (selecting) {
      const check = document.createElement('input');
      check.type = 'checkbox';
      check.className = 'message-check';
      check.checked = selectedMessages.has(m.id);
      check.setAttribute('aria-label', T('selectMessages'));
      check.onchange = () => {
        check.checked ? selectedMessages.add(m.id) : selectedMessages.delete(m.id);
        refreshSelection()
      };
      box.append(check)
    }
  }
  return box
}

function renderChat() {
  const x = state.session,
    ms = $('messages'),
    conv = $('conversation');
  if (selectedSession !== x.id) clearSelection();
  const k = JSON.stringify([x.id, x.messages, state.settings.language, selecting, state.busy]);
  refreshSelection();
  if (k === renderKey) return;
  if (selectedSession === x.id && (chatPointer || chatTextSelected())) return;
  renderKey = k;
  const bottom = conv.scrollHeight - conv.scrollTop - conv.clientHeight < 120 || selectedSession !== x.id;
  ms.replaceChildren();
  if (!x.messages.length) {
    ms.innerHTML = `<div class="empty"><div class="orb">${icon('spark')}</div><h1>${esc(T('welcome'))}<br><em>${esc(T('welcome2'))}</em></h1><p>${esc(T('welcomeText'))}</p><div class="quick-grid">${[['spark','ideaCard','ideaDesc','idea'],['folder','openCard','openDesc','page:projects'],['globe','researchCard','researchDesc','research-idea'],['history','resumeCard','resumeDesc','modal:checkpoints']].map(([ic,title,desc,a])=>`<button class="quick-card" data-act="${a}">${icon(ic)}<strong>${esc(T(title))}</strong><small>${esc(T(desc))}</small></button>`).join('')}</div></div>`
  } else
    for (const m of x.messages) {
      if (m.role === 'system') {
        const el = document.createElement('div');
        el.className = 'system-message';
        el.innerHTML = icon('check-circle');
        const sp = document.createElement('span');
        sp.textContent = m.kind === 'report' ? reportStatus(m.text) : m.text;
        el.append(sp, messageControl(m));
        ms.append(el);
        continue
      }
      const user = m.role === 'user',
        el = document.createElement('article');
      el.className = 'message ' + (user ? 'user' : 'assistant');
      const av = document.createElement('span');
      av.className = 'avatar';
      av.innerHTML = icon(roleIcon[m.role] || 'spark');
      const mc = document.createElement('div');
      mc.className = 'message-content';
      const meta = document.createElement('div');
      meta.className = 'message-meta';
      const strong = document.createElement('strong');
      strong.textContent = m.provider && m.provider !== 'import' ? m.provider.toUpperCase() + ' · ' + (m.model || 'API') : T(user ? 'you' : m.role);
      const ts = document.createElement('span');
      ts.textContent = time(m.time);
      meta.append(strong, ts);
      const b = document.createElement('div');
      b.className = 'bubble';
      prose(b, m.text);
      mc.append(meta, b);
      if (Array.isArray(m.media)) {
        for (const f of m.media) {
          if (!/^[\w-]+$/.test(f.job) || !/^[-\w]+\.(png|jpg|webp|wav|mp3|mp4|webm)$/.test(f.name)) continue;
          const ext = f.name.split('.').pop(),
            tag = ['png', 'jpg', 'webp'].includes(ext) ? 'img' : ['wav', 'mp3'].includes(ext) ? 'audio' : 'video',
            preview = document.createElement(tag);
          preview.className = 'media-preview';
          preview.src = '/media-output/' + encodeURIComponent(f.job) + '/' + encodeURIComponent(f.name) + '?key=' + encodeURIComponent(key);
          if (tag === 'img') {
            preview.alt = 'AI generated image';
            preview.loading = 'lazy'
          } else {
            preview.controls = true;
            preview.preload = 'metadata'
          }
          b.append(preview)
        }
      }
      const actions = messageControl(m);
      if (!user) {
        if (!m.streaming && !['execution_receipt', 'source_analysis'].includes(m.kind) && !m.text.startsWith('**Kết quả thực thi:')) {
          const more = document.createElement('button');
          more.className = m.incomplete ? 'secondary continuation' : 'icon-button continue-icon';
          more.title = T('continueReply');
          if (m.incomplete) more.textContent = T('continueReply');
          else more.innerHTML = icon('arrow');
          more.disabled = state.busy;
          more.onclick = () => act('send', {
            prompt: 'Continue response',
            mode: 'chat',
            role: Object.hasOwn(state.model_names, m.role) ? m.role : 'architect',
            continue_id: m.id
          });
          actions.append(more);
          if (m.incomplete) {
            const status = document.createElement('span');
            status.className = 'incomplete-note';
            status.textContent = T('interruptedReply');
            mc.append(status)
          }
        }
      }
      mc.append(actions);
      el.append(av, mc);
      ms.append(el)
    }
  if (bottom) requestAnimationFrame(() => conv.scrollTop = conv.scrollHeight);
  selectedSession = x.id
}

function renderRecent() {
  const el = $('recent');
  const k = JSON.stringify([state.sessions, state.session.id, state.busy, state.settings.language]);
  if (k === recentKey) return;
  recentKey = k;
  el.replaceChildren();
  for (const x of state.sessions) {
    const row = document.createElement('div');
    row.className = 'recent-row ' + (x.id === state.session.id ? 'active' : '');
    const open = document.createElement('button');
    open.className = 'recent-open';
    open.dataset.act = 'session:' + x.id;
    open.disabled = state.busy;
    open.title = x.title + ' · ' + x.created;
    open.innerHTML = icon('chat');
    const name = document.createElement('span');
    name.className = 'recent-name';
    const strong = document.createElement('span');
    strong.textContent = x.title === 'Cuộc trò chuyện mới' ? T('newChat') : x.title;
    const small = document.createElement('small');
    small.textContent = (x.created ? new Date(x.created).toLocaleString() : '—') + ' · ' + x.id.slice(0, 4);
    name.append(strong, small);
    open.append(name);
    row.append(open);
    for (const [ic, title, fn] of [
        ['edit', 'renameChat', async () => {
          const title = await studioPrompt(T('renameChat'), x.title);
          if (title?.trim()) act('rename_chat', {
            id: x.id,
            title: title.trim()
          })
        }],
        ['trash', 'deleteChat', async () => {
          if (await studioConfirm(T('deleteConfirm'))) act('delete_chat', {
            id: x.id
          }, () => {
            clearSelection();
            render()
          })
        }]
      ]) {
      const b = document.createElement('button');
      b.className = 'recent-action icon-button';
      b.title = T(title);
      b.setAttribute('aria-label', T(title));
      b.innerHTML = icon(ic);
      b.disabled = state.busy;
      b.onclick = fn;
      row.append(b)
    }
    el.append(row)
  }
}

function render() {
  if (!state) return;
  plusRender();
  applyTheme();
  textLocale();
  const s = state,
    p = s.projects.find(x => x.root === s.session.root);
  $('project-name').textContent = p?.name || T('idea');
  $('branch-name').textContent = p?.meta?.branch || (p ? T('fileList') : T('noProject'));
  $('status-text').textContent = T(s.status === 'idle' ? 'ready' : s.status === 'running' ? 'running' : s.status);
  $('status-dot').style.background = s.status === 'error' ? 'var(--bad)' : s.busy ? 'var(--accent)' : 'var(--good)';
  $('device-name').textContent = s.device.name || T('device');
  $('device-sub').textContent = s.device.os || 'Device profile';
  $('notification-dot').hidden = !s.notifications.length;
  $('send').disabled = false;
  $('pause').disabled = !s.busy;
  $('working').hidden = !s.busy;
  $('working-text').textContent = s.current?.review_progress || (s.status === 'pausing' ? T('pausing') : s.agent ? T(s.agent) + ' · ' + T('running') : T('running'));
  $('copy-conversation').title = T('copyConversation');
  $('copy-conversation').setAttribute('aria-label', T('copyConversation'));
  $('mode-note').textContent = $('mode').value === 'auto' ? T('autoHint') : $('mode').value === 'chat' ? T('chatHint') : T('noProjectHint');
  if (modelProfile === null) {
    $('access').value = s.settings.access === 'full' ? 'workspace' : s.settings.access;
    $('research').setAttribute('aria-pressed', String(s.settings.research));
    $('auto-push').checked = s.settings.auto_push;
    modelProfile = s.settings.profile;
    pushMode = s.settings.sync_mode || 'branch';
    $('sync-mode').value = pushMode
  }
  for (const o of $('chat-agent').options) {
    o.textContent = T(o.value) + ' · ' + (s.model_names[o.value] || '')
  }
  renderRecent();
  renderChat();
  renderHarness();
  renderInspector();
  renderDock();
  if (page !== 'chat') renderPage();
  hydrate()
}

function pageHead(title, desc = '') {
  return `<div class="page-heading"><div><h1>${esc(title)}</h1>${desc?`<p>${esc(desc)}</p>`:''}</div></div>`
}

function section(title, ic, content) {
  return `<section class="page-section"><h2>${icon(ic)}${esc(title)}</h2>${content}</section>`
}

function field(k, id, type = 'text', val = '', ph = '') {
  return `<label class="field"><span>${esc(T(k))}</span><input id="${id}" type="${type}" value="${esc(val)}" placeholder="${esc(ph)}"></label>`
}

function opt(vals, v) {
  return vals.map(([id, name]) => `<option value="${esc(id)}" ${id===v?'selected':''}>${esc(name)}</option>`).join('')
}

function modelHub(s, busy) {
  const names = [...new Set([...Object.keys(s.models).filter(n => s.models[n].state === 'installed'), ...(s.catalog?.names || [])])].sort();
  const candidate = field('source', 'hub-name', 'text', '', 'qwen3:8b / hf.co/owner/model:tag');
  return section(T('modelHub'), 'layers', `<p class="muted">Ollama + Hugging Face GGUF · ${esc(s.catalog?.time?new Date(s.catalog.time*1000).toLocaleString():'—')} · ${names.length} model. Chỉ dùng model local; dung lượng và VRAM phụ thuộc model. ${esc((s.catalog?.errors||[]).join(' · '))}</p><div class="action-row">${field('source','hub-query','text','','Tìm model')}${btn('Tìm / Cập nhật','refresh','hub-refresh','secondary',s.catalog_busy)}</div><label class="field">Model có sẵn / danh mục<select id="hub-pick">${opt([['','—'],...names.map(n=>[n,n])],'')}</select></label>${candidate}<label class="field">Vai trò<select id="hub-role">${opt(Object.keys(s.agent_models||s.model_names).map(n=>[n,T(n)]),'coder')}</select></label><div class="action-row">${btn('Tải model','download','hub-pull','secondary',busy)}${btn('Gán vai trò','check-circle','hub-assign','primary',busy)}${btn('So sánh','cpu','hub-benchmark','secondary',busy)}${btn('Khôi phục preset','refresh','hub-reset','secondary',busy)}</div><label><input id="hub-auto-catalog" type="checkbox" ${s.settings.catalog_auto?'checked':''}> Tự cập nhật danh mục mỗi 6 giờ</label><br><label><input id="hub-auto-upgrade" type="checkbox" ${s.settings.auto_upgrade?'checked':''}> Tự đánh giá ứng viên đã cài và đổi nếu đạt (mỗi ngày)</label><p class="muted">Benchmark chỉ kiểm tra 4 câu mẫu và thời gian phản hồi; không chứng minh chất lượng trên mọi dự án. Chọn model rồi bấm So sánh để đăng ký ứng viên.</p>${Object.entries(s.benchmarks||{}).map(([r,b])=>` < p > $ {
      esc(T(r))
    }: $ {
      esc(b.old.name)
    }
    $ {
      b.old.score
    }
    /${b.old.total} · ${b.old.seconds}s → ${esc(b.new.name)} ${b.new.score}/$ {
      b.new.total
    }·
    $ {
      b.new.seconds
    }
    s· $ {
      b.better ? 'Đạt ngưỡng' : 'Giữ model hiện tại'
    } < /p>`).join('')}`)+section('Bộ nhớ dự án','history',`<p>${s.learned||0} kết quả kiểm thử đạt đã lưu. Không huấn luyện lại trọng số.</p > < label > < input id = "hub-learning"
    type = "checkbox"
    $ {
      s.settings.learning ? 'checked' : ''
    } > Dùng kết quả trước để hỗ trợ nhiệm vụ sau < /label><div class="action-row">${btn('Xóa bộ nhớ','x','learning-clear','secondary',busy)}</div > `)}
function hubName(){return $('hub-name').value.trim()||$('hub-pick').value}
function renderPage(force=false){const s=state,el=$('content-page');if(!s||page==='chat')return;if(page==='help'){const k='help:'+helpLang();if(force||pageKey!==k){pageKey=k;el.innerHTML=helpPage();hydrate(el)}return}const k=JSON.stringify([page,s.settings,s.busy,page==='models'?[s.models,s.downloads,s.current,s.catalog,s.catalog_busy,s.benchmarks,s.local_media]:page==='projects'?s.projects:page==='automation'?s.automations:page==='github'?s.github:page==='device'?s.device:page==='research'?[s.study,s.agent_metrics,s.agent_models,s.effective_models,s.team_cloud,s.agent,s.models,s.report,s.live_stages,s.live_tool]:page==='remote'?s.companion:page==='cloud'?[s.cloud,s.team_cloud,s.account_connections]:null]);if(!force&&(k===pageKey||(page==='cloud'&&[...el.querySelectorAll('input[type=password]')].some(e=>e.value))))return;const draft={};el.querySelectorAll('input,textarea,select').forEach(e=>{if(e.id&&!['password','file'].includes(e.type))draft[e.id]=e.type==='checkbox'?e.checked:e.value});pageKey=k;const busy=s.busy;let html='';if(['research','remote','cloud','media'].includes(page)){html=plusPage(page,s)}else if(page==='projects'){html=pageHead(T('projects'),T('importHint'))+` < div class = "page-grid" > $ {
      section(T('newProject'), 'folder-plus', field('projectName', 'new-name') + btn(T('newProject'), 'plus', 'new-project', 'primary', busy))
    }
    $ {
      section(T('import'), 'github', field('source', 'import-source', 'text', '', 'D:\\Projects\\… / https://github.com/…') + btn(T('import'), 'folder', 'import', 'primary', busy))
    } < /div>`+`<div style="height:15px"></div > `+section(T('projects'),'folder',s.projects.length?s.projects.map((p,i)=>` < div class = "item-row" > < div class = "model-icon" > $ {
      icon('folder')
    } < /div><div><strong>${esc(p.name)}</strong > < small > $ {
      esc(p.root)
    } < /small></div > $ {
      p.meta?.branch ? btn('Worktree mới', 'git-branch', 'worktree:' + i, 'secondary', busy) : ''
    }
    $ {
      btn(T('open'), 'arrow', 'project:' + i, 'secondary', busy)
    } < /div>`).join(''):`<p>${esc(T('none'))}</p > `)+section(T('fileList'),'file',btn(T('refresh'),'refresh','files','secondary',!s.session.root||busy)+` < div class = "file-list"
    id = "file-list" > < /div>`)}else if(page==='models'){html=pageHead(T('models'),T('modelHint'))+section(T('profile'),'layers',`<label class="field"><select id="model-profile">${opt([['lite','Lite · 8 GB'],['balanced','Balanced · 16 GB'],['power','Power · 48–64 GB']],s.settings.profile)}</select > < /label><div class="action-row">${btn(T('refresh'),'refresh','inventory','secondary',busy)}${btn(T('allModels'),'download','setup','primary',busy)}${btn(T('tests'),'check-circle','check-models','secondary',busy)}</div > `)+section(T('models'),'cpu',Object.entries(s.model_names).map(([role,n])=>{const m=modelState(n),dl=s.downloads[n];return ` < div class = "item-row" > < span class = "model-icon" > $ {
      icon(roleIcon[role])
    } < /span><div><strong>${esc(n)}</strong > < small > $ {
      esc(T(role))
    }·
    $ {
      esc(gb(s.models[n]?.size))
    } < /small>${dl?.total&&s.current?.op==='setup'?`<div class="meter"><i style="width:${Math.max(0,Math.min(100,dl.completed/dl.total * 100))
} % "></i></div>`:''}</div><span class="
state - pill $ {
  m.cls
}
">${esc(m.label)}</span>${btn(T('download'),'download','pull-model:'+n,'secondary',busy||s.models[n]?.state==='installed')}</div>`}).join(''))+modelHub(s,busy)+nativeMediaSection(s)}else if(page==='github'){html=pageHead('GitHub',T('gitHint'))+section(T('account'),'github',`<p>${esc(s.github.label)}</p><div class="
action - row ">${btn(T('login'),'github','auth','primary',s.auth_busy)}${btn(T('refresh'),'refresh','refresh-info')}</div>`)+section('Repository','git-branch',`<p>${esc(s.projects.find(p=>p.root===s.session.root)?.meta?.remote||'—')}</p><p>${esc(s.sync_label||'')}</p><div class="
action - row ">${btn('Review từng hunk','git-branch','review-hunks','secondary',busy||!s.session.root)}${[['review','gitReview'],['commit','gitCommit'],['push','gitPush'],['pull','gitPull'],['pr','gitPR']].map(([a,k])=>btn(T(k),'git-branch','git:'+a,'secondary',busy||!s.session.root)).join('')}</div>`+(s.session.root&&!s.projects.find(p=>p.root===s.session.root)?.meta?.branch?field('source','new-remote','text','','https://github.com/owner/empty-repo')+btn('Connect empty repository','git-branch','connect-git','secondary',busy):''))}else if(page==='automation'){let dt=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16);html=pageHead(T('automation'))+section(T('schedule'),'calendar',`<label><input type="
checkbox " id="
scheduler " ${s.settings.scheduler?'checked':''}> ${esc(T('scheduler'))}</label>`+field('scheduleName','schedule-name')+`<label class="
field "><span>${esc(T('steps'))}</span><textarea rows="
5 " id="
schedule - steps "></textarea></label>`+field('due','due','datetime-local',dt)+`<label class="
field ">${esc(T('repeat'))}<select id="
repeat ">${opt([['once',T('once')],['daily',T('daily')],['weekly',T('weekly')]],'once')}</select></label>`+btn(T('save'),'calendar','save-schedule','primary',busy))+section(T('automation'),'workflow',s.automations.map(a=>`<div class="
item - row "><span class="
model - icon ">${icon('workflow')}</span><div><strong>${esc(a.name)}</strong><small>${esc(a.state)} · ${a.index}/${a.steps.length} · ${esc(new Date(a.due).toLocaleString())}</small><small>${esc(a.message)}</small></div><div class="
action - row ">${btn(T('runNow'),'play','schedule-run:'+a.id,'secondary',busy||a.state!=='queued')}${btn(T('remove'),'x','schedule-delete:'+a.id,'danger',busy)}</div></div>`).join('')||`<p>${esc(T('none'))}</p>`)}else if(page==='device'){const d=s.device;html=pageHead(T('device'))+section(d.name||T('unknown'),'monitor',mini('OS',d.os||'—')+mini('CPU',d.cpu||'—')+mini('Cores / threads',`${d.physical||'—'} / ${d.logical||'—'}`)+mini('RAM',gb(d.ram?.total))+mini('RAM free',gb(d.ram?.available))+mini('Disk free',gb(d.disk?.free))+btn(T('refresh'),'refresh','refresh-info'))+section('GPU','cpu',(d.gpu||[]).map(g=>mini(g.name,`${g.vram} · ${g.driver}`)).join('')||`<p>${esc(T('noData'))}</p>`)+section('Tools','terminal',Object.entries(d.tools||{}).map(([k,v])=>mini(k,v)).join(''))}else if(page==='settings'){const p=s.settings;html=pageHead(T('settings'))+section(T('theme'),'palette',`<div class="
theme - grid ">${Object.entries(palettes).map(([id,a])=>`<button class="
theme - swatch $ {
  id === p.theme ? 'active' : ''
}
" data-act="
theme: $ {
  id
}
"><div class="
sample " style="
background: $ {
  a.bg
}
"><i style="
background: $ {
  a.accent
}
"></i><i style="
background: $ {
  a.panel2
};
border: 1 px solid $ {
  a.line
}
"></i></div><span>${esc(a.name)}</span></button>`).join('')}</div>`+`<label class="
field ">${esc(T('accent'))}<input id="
accent - color " type="
color " value="
$ {
  esc(p.accent)
}
"></label><label class="
field ">${esc(T('radius'))}<input id="
radius " type="
range " min="
8 " max="
32 " value="
$ {
  p.radius
}
"></label><label class="
field ">${esc(T('blur'))}<input id="
blur " type="
range " min="
0 " max="
40 " value="
$ {
  p.blur
}
"></label>`)+section(T('lang'),'globe',`<label class="
field "><select id="
language ">${opt([['vi','Tiếng Việt'],['en','English'],['ja','日本語'],['auto','Auto (AI)']],p.language)}</select></label><label><input id="
cpu " type="
checkbox " ${p.cpu?'checked':''}> ${esc(T('cpu'))}</label>`+btn(T('save'),'check-circle','save-settings','primary',busy))+section('MCP','workflow',`<p>Kết nối công cụ MCP cục bộ tin cậy. Khám phá và gọi thủ công với xác nhận riêng.</p>${btn('Quản lý MCP','workflow','mcp-panel','secondary')}`)}if(['models','research','cloud','media'].includes(page))html=aiHubNav(page)+html;el.innerHTML=html;for(const [id,v] of Object.entries(draft)){const e=$(id);if(e&&page!=='settings'&&id!=='model-profile'&&id!=='scheduler'&&!['pair-token','serve-cmd','remote-command','remote-terminal'].includes(id)&&!['hub-auto-catalog','hub-auto-upgrade','hub-learning'].includes(id)){if(e.type==='checkbox')e.checked=v;else e.value=v}}hydrate(el)}

function setPage(p) {
  if (p !== 'chat') {
    chatPointer = false;
    const sel = window.getSelection();
    if (chatTextSelected()) sel.removeAllRanges()
  }
  page = p;
  pageKey = '';
  $('content-page').scrollTop = 0;
  $('chat-page').hidden = p !== 'chat';
  $('content-page').hidden = p === 'chat';
  document.querySelectorAll('.nav-item').forEach(x => x.classList.toggle('active', (x.dataset.page === p || (x.dataset.page === 'models' && ['research', 'cloud', 'media'].includes(p)))));
  if (p !== 'chat') {
    $('content-page').replaceChildren();
    renderPage(true)
  }
  if (p === 'device' || p === 'github') act('refresh_info');
  if (p === 'models' && !state.busy && !Object.keys(state.models).length) act('inventory')
}

function openDock(k) {
  dock = k;
  $('dock').hidden = false;
  document.querySelectorAll('[data-dock]').forEach(x => x.classList.toggle('selected', x.dataset.dock === k));
  renderDock()
}
let dockKey = '';

function renderDock() {
  if (!state || $('dock').hidden) return;
  const r = state.report || {},
    text = state.logs[dock] || '';
  const k = JSON.stringify([dock, text, r, state.settings.language]);
  if (k === dockKey) return;
  dockKey = k;
  $('terminal-input').hidden = dock !== 'terminal';
  const b = $('dock-body');
  b.replaceChildren();
  if (dock === 'evidence') {
    if (!r.research?.sources?.length) b.textContent = T('noEvidence');
    else
      for (const e of r.research.sources) {
        const x = document.createElement('div');
        x.className = 'notice';
        const strong = document.createElement('strong');
        strong.textContent = e.title || e.url;
        const p = document.createElement('p');
        p.textContent = `${e.id} · ${e.url}\n${e.excerpt||''}`;
        p.style.whiteSpace = 'pre-wrap';
        x.append(strong, p);
        b.append(x)
      }
  } else {
    const pre = document.createElement('pre');
    pre.textContent = dock === 'tests' ? (r.test ? `exit: ${r.test.exit_code}\n${r.test.output||''}` : T('noTest')) : dock === 'git' ? (text || JSON.stringify(r.changes || {}, null, 2)) : text || T('noData');
    b.append(pre)
  }
  b.scrollTop = b.scrollHeight
}

function modal(k) {
  $('modal-title').textContent = T(k);
  const b = $('modal-body');
  if (k === 'checkpoints') b.innerHTML = state.checkpoints.map(c => `<div class="item-row"><span class="model-icon">${icon('history')}</span><div><strong>${esc(c.task)}</strong><small>${esc(c.phase)} · ${esc(c.id)}${c.pending?' · '+esc(c.pending):''}</small></div>${btn(T('resume'),'play','resume:'+c.id,'primary',state.busy)}</div>`).join('') || `<p>${esc(T('none'))}</p>`;
  else b.innerHTML = state.notifications.slice().reverse().map(n => `<div class="notice ${esc(n.level)}">${esc(time(n.time))} · ${esc(n.text)}</div>`).join('') || `<p>${esc(T('none'))}</p>`;
  if (!$('modal').open) $('modal').showModal();
  hydrate(b)
}

function resetAccess() {
  fullConfirmed = false;
  if ($('access').value === 'full') {
    $('access').value = 'workspace';
    $('allow-terminal').checked = false;
    $('research').setAttribute('aria-pressed', 'false');
    $('auto-push').checked = false;
    $('access').parentElement.classList.remove('full')
  }
}

function permissionData() {
  const access = $('access').value,
    full = access === 'full';
  if (full && !fullConfirmed) {
    throw Error('Chọn lại Full Access để cấp quyền phiên này.')
  }
  const t = $('test-cmd').value.trim();
  return {
    access,
    full_confirmed: fullConfirmed,
    research: $('research').getAttribute('aria-pressed') === 'true',
    terminal: $('allow-terminal').checked,
    auto_push: $('auto-push').checked,
    sync_mode: $('sync-mode').value,
    test_text: t,
    research_packages: access === 'readonly' ? [] : ($('allowed-packages')?.value || '').split('\n').map(x => x.trim()).filter(Boolean),
    research_artifacts_text: access === 'workspace' ? ($('allowed-files')?.value || '[]') : '[]'
  }
}
async function send() {
  if (!state) return;
  const prompt = $('prompt').value.trim();
  if (!prompt) return;
  if (prompt.toLowerCase() === '/help') {
    $('prompt').value = '';
    setPage('help');
    return
  }
  try {
    const source = $('chat-provider').value || 'local',
      mode = $('mode').value;
    const d = mode === 'chat' ? {} : permissionData();
    await act('send', {
      prompt,
      mode,
      source,
      include_history: $('cloud-history').checked,
      role: $('chat-agent').value,
      ...d
    }, () => {
      $('prompt').value = '';
      setPage('chat')
    })
  } catch (e) {
    toast(e.message)
  }
}
async function action(a) {
  if (!state) return;
  if (a === 'steer') {
    const text = $('prompt').value.trim();
    if (!text) return toast('Nhập điều chỉnh vào ô chat trước.');
    if (await studioConfirm('Điều chỉnh nhiệm vụ đang chạy tại checkpoint an toàn? Quyền và ngân sách không đổi.')) return act('steer', {
      text
    }, () => {
      $('prompt').value = ''
    });
    return
  }
  if (a === 'review-hunks') return showHunks();
  if (a === 'mcp-panel') return showMcp();
  if (a.startsWith('inbox-remove:')) return act('inbox_remove', {
    id: a.slice(13)
  });
  if (a.startsWith('inbox-run:')) return act('inbox_run', {
    id: a.slice(10)
  });
  if (a.startsWith('worktree:')) {
    if (await studioConfirm('Tạo worktree riêng từ HEAD đã commit? Thay đổi chưa commit không được sao chép.')) return act('worktree', {
      root: state.projects[+a.slice(9)].root
    }, () => setPage('chat'));
    return
  }
  if (a.startsWith('plus-')) return plusAction(a);
  if (a.startsWith('page:')) return setPage(a.slice(5));
  if (a.startsWith('dock:')) return openDock(a.slice(5));
  if (a.startsWith('modal:')) return modal(a.slice(6));
  if (a.startsWith('session:')) {
    resetAccess();
    return act('select_chat', {
      id: a.slice(8)
    }, () => setPage('chat'))
  }
  if (a.startsWith('project:')) {
    resetAccess();
    return act('select_project', {
      root: state.projects[+a.slice(8)].root
    }, () => setPage('chat'))
  }
  if (a.startsWith('theme:')) {
    const id = a.slice(6);
    return act('settings', {
      theme: id,
      accent: palettes[id].accent
    })
  }
  if (a.startsWith('pull-model:')) return act('setup', {
    model_name: a.slice(11)
  });
  if (a.startsWith('resume:')) {
    const c = state.checkpoints.find(c => c.id === a.slice(7));
    const retry = c.pending === 'command';
    if (retry && !await studioConfirm(T('retryConfirm'))) return;
    $('modal').close();
    return act('resume', {
      id: c.id,
      retry
    }, () => setPage('chat'))
  }
  if (a.startsWith('schedule-run:')) return act('schedule_run', {
    id: a.slice(13)
  }, () => setPage('chat'));
  if (a.startsWith('schedule-delete:')) {
    if (await studioConfirm(T('remove') + '?')) return act('schedule_delete', {
      id: a.slice(16)
    });
    return
  }
  if (a.startsWith('git:')) {
    let op = a.slice(4);
    if (op !== 'review' && !await studioConfirm(T('confirmGit'))) return;
    return act('git', {
      op,
      confirmed: true
    }, () => openDock('git'))
  }
  switch (a) {
    case 'hub-refresh':
      return act('catalog', {
        query: $('hub-query').value
      });
    case 'hub-pull':
      return act('setup', {
        model_name: hubName()
      });
    case 'hub-assign':
      return act('model_assign', {
        role: $('hub-role').value,
        name: hubName()
      });
    case 'hub-benchmark':
      return act('model_benchmark', {
        role: $('hub-role').value,
        name: hubName(),
        auto: $('hub-auto-upgrade').checked
      });
    case 'hub-reset':
      return act('model_reset');
    case 'learning-clear':
      if (await studioConfirm('Xóa bộ nhớ kết quả đã học?')) return act('learning_clear');
      break;
    case 'idea':
      $('mode').value = 'build';
      $('prompt').focus();
      break;
    case 'research-idea':
      $('mode').value = 'build';
      $('access').value = 'readonly';
      $('allow-terminal').checked = false;
      $('auto-push').checked = false;
      fullConfirmed = false;
      $('research').setAttribute('aria-pressed', 'true');
      $('prompt').focus();
      break;
    case 'new-project':
      resetAccess();
      return act('new_project', {
        name: $('new-name').value
      }, () => setPage('chat'));
    case 'import':
      resetAccess();
      return act('import', {
        source: $('import-source').value
      }, () => setPage('chat'));
    case 'inventory':
      return act('inventory');
    case 'setup':
      return act('setup');
    case 'check-models':
      return act('check');
    case 'refresh-info':
      return act('refresh_info');
    case 'auth':
      return act('auth');
    case 'connect-git':
      if (await studioConfirm(T('confirmGit'))) return act('connect_git', {
        remote: $('new-remote').value,
        confirmed: true
      });
      break;
    case 'save-settings':
      return act('settings', {
        accent: $('accent-color').value,
        radius: +$('radius').value,
        blur: +$('blur').value,
        language: $('language').value,
        cpu: $('cpu').checked
      });
    case 'save-schedule':
      try {
        return act('schedule', {
          name: $('schedule-name').value,
          steps: $('schedule-steps').value.split('\n').map(s => s.trim()).filter(Boolean),
          due: $('due').value,
          repeat: $('repeat').value,
          ...permissionData()
        })
      } catch (e) {
        toast(e.message)
      }
      break;
    case 'files':
      return act('files', {}, r => {
        const list = $('file-list');
        list.replaceChildren();
        for (const f of r.files) {
          const b = document.createElement('button');
          b.textContent = f;
          b.onclick = () => act('read_file', {
            path: f
          }, r => {
            $('modal-title').textContent = r.path;
            const pre = document.createElement(r.editable ? 'textarea' : 'pre');
            if (r.editable) {
              pre.value = r.content;
              pre.rows = 18;
              pre.style.width = '100%';
              pre.style.fontFamily = 'Consolas,monospace'
            } else pre.textContent = r.content;
            $('modal-body').replaceChildren(pre);
            if (r.editable) {
              const save = document.createElement('button');
              save.className = 'primary';
              save.textContent = T('save');
              save.onclick = async () => {
                if (await studioConfirm(T('save') + '?')) act('save_file', {
                  path: r.path,
                  content: pre.value,
                  confirmed: true
                }, () => $('modal').close())
              };
              $('modal-body').append(save)
            }
            $('modal').showModal()
          });
          list.append(b)
        }
      })
  }
}
document.addEventListener('click', e => {
  const a = e.target.closest('[data-act]');
  if (a) {
    action(a.dataset.act);
    return
  }
  const p = e.target.closest('[data-page]');
  if (p) {
    setPage(p.dataset.page);
    return
  }
  const o = e.target.closest('[data-open]');
  if (o) {
    modal(o.dataset.open);
    return
  }
  const d = e.target.closest('[data-dock]');
  if (d) openDock(d.dataset.dock)
});
$('new-chat').onclick = () => {
  resetAccess();
  act('new_chat', {}, () => setPage('chat'))
};
$('send').onclick = send;
$('pause').onclick = async () => {
  const force = state.status === 'pausing' || state.current?.op !== 'run';
  if (!force || await studioConfirm(T('stopConfirm'))) act('pause', {
    force
  })
};
$('access').onchange = () => {
  fullConfirmed = false;
  const v = $('access').value;
  if (v === 'full') {
    fullConfirmed = true;
    $('allow-terminal').checked = true;
    $('research').setAttribute('aria-pressed', 'true');
    toast('Full Access đã bật · Terminal không sandbox, chỉ dùng với dự án tin cậy.')
  }
  if (v === 'readonly') {
    $('allow-terminal').checked = false;
    $('auto-push').checked = false
  }
  $('access').parentElement.classList.toggle('full', $('access').value === 'full');
  $('access').title = $('access').value === 'full' ? T('fullConfirm') : ''
};
$('research').onclick = () => {
  const yes = $('research').getAttribute('aria-pressed') === 'true';
  if ($('access').value === 'full' && yes) {
    toast('Full Access requires Research');
    return
  }
  $('research').setAttribute('aria-pressed', String(!yes))
};
$('mode').onchange = () => {
  $('mode-note').textContent = $('mode').value === 'auto' ? T('autoHint') : $('mode').value === 'chat' ? T('chatHint') : T('noProjectHint')
};
$('advanced').onclick = () => $('advanced-box').hidden = !$('advanced-box').hidden;
$('terminal-toggle').onclick = () => {
  $('dock').hidden ? openDock('terminal') : $('dock').hidden = true
};
$('dock-close').onclick = () => $('dock').hidden = true;
const toggleInspector = () => document.querySelector('.shell').classList.toggle('no-inspector');
$('inspector-toggle').onclick = toggleInspector;
$('hide-inspector').onclick = toggleInspector;
$('collapse-nav').onclick = () => document.querySelector('.shell').classList.toggle('nav-collapsed');
$('mobile-nav').onclick = $('collapse-nav').onclick;
$('modal-close').onclick = () => $('modal').close();
$('run-terminal').onclick = async () => {
  try {
    const argv = JSON.parse($('terminal-command').value);
    if (await studioConfirm(T('confirmTerminal'))) act('terminal', {
      argv,
      confirmed: true
    })
  } catch (e) {
    toast(T('commandHint'))
  }
};
$('exit').onclick = () => act('exit', {}, () => toast('AI Dev Studio closed'));
$('chat-provider').onchange = () => plusRender();
document.addEventListener('change', e => {
  if (e.target.id === 'hub-auto-catalog') act('settings', {
    catalog_auto: e.target.checked
  });
  if (e.target.id === 'hub-auto-upgrade') act('settings', {
    auto_upgrade: e.target.checked
  });
  if (e.target.id === 'hub-learning') act('settings', {
    learning: e.target.checked
  });
  if (e.target.id === 'hub-pick' && e.target.value) $('hub-name').value = e.target.value;
  if (e.target.id === 'model-profile') act('settings', {
    profile: e.target.value
  });
  if (e.target.id === 'scheduler') act('settings', {
    scheduler: e.target.checked
  })
});
$('prompt').addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
    e.preventDefault();
    if (!e.repeat) send()
  }
});
$('auto-push').onchange = () => {
  if ($('auto-push').checked) {
    if ($('access').value === 'readonly') $('access').value = 'workspace';
    $('allow-terminal').checked = true;
    toast(T('syncSelected') + ' · ' + $('sync-mode').selectedOptions[0].textContent)
  }
};
document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.key === 'Enter' && e.target !== $('prompt')) {
    e.preventDefault();
    send()
  }
  if (e.ctrlKey && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    $('new-chat').click()
  }
});
$('select-messages').onclick = () => {
  if (state.busy) return toast(T('noDeleteBusy'));
  selecting = !selecting;
  selectedMessages.clear();
  renderKey = '';
  renderChat()
};
$('delete-selected').onclick = () => deleteMessages([...selectedMessages]);
$('select-all-messages').onclick = () => {
  for (const m of state.session.messages)
    if (m.id) selectedMessages.add(m.id);
  renderKey = '';
  renderChat()
};
$('sync-mode').onchange = async () => {
  const v = $('sync-mode').value;
  if (v === 'main' && !await studioConfirm(T('syncConfirm'))) {
    $('sync-mode').value = pushMode;
    return
  }
  pushMode = v;
  act('sync_preference', {
    mode: v
  }, () => toast(T('syncSelected')))
};
wireHelp();
hydrate();
async function poll() {
  try {
    if (!requestInFlight) {
      state = await api('state');
      render()
    }
  } catch (e) {
    if (!state) toast(e.message)
  } finally {
    setTimeout(poll, state?.current?.op === 'chat' ? 400 : 1500)
  }
}
poll();

function renderHarness() {
  const h = document.getElementById('harness-panel');
  if (!h || !state) return;
  const q = state.inbox || [],
    p = state.task_progress || {},
    g = state.goal,
    k = JSON.stringify([q, p, g, state.busy, state.settings.language]);
  if (h.dataset.key === k) return;
  h.dataset.key = k;
  const stages = (p.stages || []).filter(x => x.state !== 'pending');
  const plan = p.plan || [],
    subs = p.subagents || [],
    canSteer = state.current?.op === 'run' && !p.done;
  h.hidden = !g && !q.length && !stages.length && !plan.length && !canSteer;
  h.innerHTML = (g ? `<details class="harness-progress" open><summary>Goal · ${esc(g.state)} · ${g.attempts}/${g.max_attempts} lượt · ${g.calls}/${g.max_calls} AI</summary><p>${esc(g.objective)}</p><small>${esc(g.reason)} · ${esc(g.test.join(' '))}</small><p><small>/goal pause · /goal resume · /goal clear</small></p></details>` : '') + (canSteer ? `<div class="harness-steer"><span>Nhập yêu cầu mới vào ô chat để điều chỉnh nhiệm vụ đang chạy.</span>${btn('Điều chỉnh','refresh','steer','secondary')}</div>` : '') + (p.steering?.length ? `<details><summary>Mục tiêu đã điều chỉnh · ${p.steering.length}</summary><p>${esc(p.goal||'')}</p></details>` : '') + (subs.length ? `<details><summary>Subagents · ${subs.length}</summary>${subs.map(x=>`<div class="harness-queued"><span>${esc(x.role)} · ${esc(x.task)} · ${esc(x.state)}<small>${esc(x.summary||x.error||'')}</small></span></div>`).join('')}</details>` : '') + (stages.length ? `<div class="harness-progress"><strong>Tiến độ · vòng ${esc(p.round)} · ${esc(p.calls)} lượt AI</strong><div class="harness-stages">${stages.map(x=>`<span title="${esc(x.state)}" class="harness-stage ${esc(x.state)}">${esc(T(x.role))} · ${esc(x.state)}</span>`).join('')}</div></div>` : '') + (q.length ? `<div class="harness-inbox"><strong>Hàng đợi · ${q.length}</strong>${q.map(x=>`<div class="harness-queued"><span>${esc(x.prompt)} <small>· ${esc(({queued:'Đang chờ',held:'Tạm giữ',failed:'Lỗi'})[x.state]||x.state)}</small></span>${!state.busy?btn('Chạy','play','inbox-run:'+x.id,'secondary'):''}${btn('Xóa','x','inbox-remove:'+x.id,'secondary')}</div>`).join('')}</div>` : '') + (plan.length ? `<div class="harness-inbox"><strong>Kế hoạch của Agent (chưa phải bằng chứng kiểm thử)</strong>${plan.map((x,i)=>`<div title="${esc(x.criteria)}">${i+1}. ${esc(x.title)} · ${esc(x.state)}</div>`).join('')}</div>` : '');
  hydrate(h);
}

async function showHunks() {
  const root = state.session.root;
  return act('review_hunks', {}, r => {
    const b = $('modal-body');
    $('modal-title').textContent = 'Review · Git diff';
    b.replaceChildren();
    const info = document.createElement('p');
    info.textContent = 'Chỉ hoàn tác một vùng thay đổi văn bản chưa stage. Không commit/push. Sau khi sửa, hãy kiểm thử lại.';
    b.append(info);
    if (r.partial || r.skipped?.length) {
      const el = document.createElement('p');
      el.textContent = `Một số thay đổi không hỗ trợ hoặc chưa được hiển thị: ${(r.skipped||[]).map(x=>x.path+' — '+x.reason).join('; ')}`;
      b.append(el)
    }
    for (const h of r.hunks || []) {
      const section = document.createElement('section');
      section.className = 'hunk-review';
      const title = document.createElement('strong');
      title.textContent = h.path + ' · ' + h.header;
      const pre = document.createElement('pre');
      for (const line of h.text.split('\n')) {
        const row = document.createElement('span');
        row.className = line.startsWith('+') ? 'diff-add' : line.startsWith('-') ? 'diff-del' : '';
        row.textContent = line + '\n';
        pre.append(row)
      }
      const button = document.createElement('button');
      button.className = 'secondary';
      button.textContent = 'Hoàn tác vùng này';
      button.onclick = async () => {
        if (state.session.root !== root) return toast('Workspace đã đổi.');
        if (await studioConfirm('Hoàn tác đúng vùng đang xem? Không thay đổi các vùng khác.')) await act('revert_hunk', {
          root,
          path: h.path,
          id: h.id,
          confirmed: true
        }, () => {
          toast('Đã hoàn tác; mở lại Review để kiểm tra.');
          $('modal').close()
        })
      };
      section.append(title, pre, button);
      b.append(section)
    }
    if (!r.hunks?.length) {
      const p = document.createElement('p');
      p.textContent = 'Không có vùng thay đổi văn bản phù hợp.';
      b.append(p)
    }
    if (!$('modal').open) $('modal').showModal()
  })
}

function showMcp() {
  const b = $('modal-body');
  $('modal-title').textContent = 'MCP · Công cụ cục bộ';
  b.replaceChildren();
  const note = document.createElement('p');
  note.textContent = 'Chỉ đăng ký chương trình bạn tin cậy. MCP chạy với quyền tài khoản Windows, không có sandbox. Không nhập API key vào command. Studio chưa tự cho agent gọi công cụ.';
  b.append(note);

  function input(label, value, multi = false) {
    const wrap = document.createElement('label');
    wrap.className = 'field';
    const el = document.createElement(multi ? 'textarea' : 'input');
    el.value = value;
    el.placeholder = label;
    if (multi) el.rows = 3;
    wrap.append(document.createTextNode(label), el);
    b.append(wrap);
    return el
  }

  function button(text, fn, disabled = false) {
    const el = document.createElement('button');
    el.className = 'secondary';
    el.textContent = text;
    el.disabled = disabled;
    el.onclick = fn;
    b.append(el);
    return el
  }
  const name = input('Tên server', '');
  const command = input('Command JSON array (đường dẫn tuyệt đối)', '', true);
  button('Đăng ký server', async () => {
    try {
      const argv = JSON.parse(command.value);
      if (await studioConfirm('Đăng ký chương trình MCP này? Chỉ thực thi khi bạn xác nhận.')) await act('mcp_register', {
        name: name.value.trim(),
        argv,
        confirmed: true
      }, showMcp)
    } catch (e) {
      toast(e.message)
    }
  }, state.busy);
  const servers = document.createElement('select');
  for (const n of state.mcp_servers || []) {
    const o = document.createElement('option');
    o.value = n;
    o.textContent = n;
    servers.append(o)
  }
  b.append(servers);
  const r = state.mcp_result || {};
  if (r.server) servers.value = r.server;
  button('Khám phá công cụ', async () => {
    if (await studioConfirm('Khởi chạy MCP server đã đăng ký?')) await act('mcp_discover', {
      name: servers.value,
      confirmed: true
    }, showMcp)
  }, state.busy || !servers.options.length);
  button('Xóa đăng ký', async () => {
    if (await studioConfirm('Xóa đăng ký server?')) await act('mcp_remove', {
      name: servers.value,
      confirmed: true
    }, showMcp)
  }, state.busy || !servers.options.length);
  button('Làm mới kết quả', showMcp);
  if (state.busy) {
    const p = document.createElement('p');
    p.textContent = 'Đang xử lý; nhấn Làm mới kết quả sau khi tác vụ hoàn tất.';
    b.append(p)
  }
  if (r.error) {
    const p = document.createElement('p');
    p.textContent = r.error;
    b.append(p)
  }
  if (r.tools) {
    const select = document.createElement('select');
    for (const t of r.tools) {
      const o = document.createElement('option');
      o.value = t.name;
      o.textContent = t.name;
      select.append(o)
    }
    b.append(select);
    const pre = document.createElement('pre');
    pre.style.whiteSpace = 'pre-wrap';
    const update = () => {
      const t = r.tools.find(t => t.name === select.value);
      pre.textContent = t ? `${t.description}\n${t.schema_preview}` : ''
    };
    select.onchange = update;
    update();
    b.append(pre);
    const args = input('Tham số JSON object', '{}', true);
    button('Gọi công cụ', async () => {
      try {
        const argumentsObject = JSON.parse(args.value);
        if (await studioConfirm('Gọi công cụ MCP ' + select.value + '? Có thể phát sinh tác dụng phụ; không tự thử lại.')) await act('mcp_invoke', {
          name: r.server,
          tool: select.value,
          arguments: argumentsObject,
          confirmed: true
        }, showMcp)
      } catch (e) {
        toast(e.message)
      }
    }, state.busy || !r.tools.length);
    if (r.output) {
      const output = document.createElement('pre');
      output.style.whiteSpace = 'pre-wrap';
      output.textContent = (r.ok ? 'Tool trả kết quả' : 'Tool báo lỗi') + '\n' + r.output + (r.output_partial ? '\n[Đã rút gọn]' : '');
      b.append(output)
    }
  }
  if (!$('modal').open) $('modal').showModal()
}
