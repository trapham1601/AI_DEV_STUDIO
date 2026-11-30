# V6.2 — Evidence-first Build & Test

Worker build/test độc lập với model; biên nhận không nối bằng chat; /verify, /build, /test, /verify status, /verify retry. Xem [V6_2_GUIDE.md](V6_2_GUIDE.md).

# V6.1 — Integrated Help & Selectable Chat

Mục Hướng dẫn (F1, `/help`), tìm kiếm không dấu, chèn ví dụ vào chat, chọn và sao chép văn bản, code, từng tin nhắn và toàn hội thoại. Xem [V6_1_GUIDE.md](V6_1_GUIDE.md). Giữ nguyên engine V6.0.

# V6.0 — Persistent Goals & Source Retrieval

Xem [V6_0_GUIDE.md](V6_0_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md). Goal cục bộ theo hội thoại, tiếp tục có kiểm soát và biên nhận kiểm thử theo cây mã nguồn; tìm mã nguồn theo từ khóa. Chưa đạt toàn bộ công năng Codex.

# V5.9 — Steering & Independent Tools

Xem [V5_9_GUIDE.md](V5_9_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md). Điều chỉnh nhiệm vụ tại checkpoint, subagent review local có giới hạn, review/hoàn tác từng hunk và MCP STDIO có xác nhận. Đây chưa phải bản tương đương Codex.

# V5.8 — Independent Agent Harness

Đọc [V5_8_GUIDE.md](V5_8_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md) cho chức năng mới, cách nghiệm thu và giới hạn. V5.8 có hàng đợi bền vững, kế hoạch có cấu trúc, tool receipts, hướng dẫn dự án/skills, worktree và benchmark Ollama. Phần bên dưới là nội dung kế thừa của các bản trước.

# 5.6.3

Kiểm chứng SHA remote, sửa trạng thái hội thoại GitHub và báo rõ số tệp thay đổi. Xem V5_6_3_GUIDE.md.

# V5.6.2 — Context-aware execution

Xem [V5_6_2_GUIDE.md](V5_6_2_GUIDE.md) cho lỗi định tuyến triển khai nối tiếp và kết quả kiểm thử mới.

# V5.6.0

- Hợp nhất Cloud Team và chat provider; Local / Hybrid / provider cụ thể.
- Form API theo provider, tự đóng khi lưu; bỏ panel trùng.
- Gỡ tab Media, thêm runtime Diffusers/PyTorch local và tải weights theo nhu cầu, tool media trong build, xem đầu ra trong chat.
- Sửa header AI Hub đè nội dung; giữ UTF-8 Windows.
- Giữ API legacy để tương thích, không hiển thị UI cũ.

# 5.5.0

- GitHub clone/read routing, read-only source agent and verified file paths.
- Account-based official Codex and GitHub Copilot CLI connections; API settings collapsed.
- Media Studio ComfyUI adapter (image/audio/video, explicit configured graph and output validation).
- Responsive layout and input spacing; retained V5.4.1 manual Copilot Windows handoff.
- 157 tests passed / 1 Windows-only skipped; UI tests passed. Runtime/provider/media inference not tested.

# AI Dev Studio V5.4 — AI Hub & Mobile Command

**Tài liệu hiện hành:** [V5_4_GUIDE.md](V5_4_GUIDE.md). Phiên bản 5.4.0 dùng WebView2; AI Hub, Android Companion (mã nguồn), Cloud Team và tối ưu workflow. Windows: START_STUDIO.bat, BUILD_INSTALLER.bat. Android: BUILD_ANDROID.bat hoặc Android Studio. Nội dung phía dưới là tài liệu các phiên bản cũ; ưu tiên hướng dẫn V5.4 khi có khác biệt.

---

# V5.3 Connected Workspace

Native WebView2 shell, internal themed async dialogs, private Companion PWA, idle public-document cache, seven independently configurable agent roles, per-role workflow metrics, optional explicit GPT/Claude API chat, Copilot official app launcher, local export import. See V5_3_GUIDE.md for limitations and setup.

# AI Dev Studio 5.2.0

- Persistent message IDs, single/multi-message deletion, conversation rename/delete, time and short ID for duplicate titles. Project data is retained.
- Safe Markdown rendering. Removed 512-token fixed chat cap and 20,000-character display/storage cutoffs. Automatic continuation on length finish, manual same-message continuation, bounded generation segments.
- Three Auto Push destinations: existing AI branch, explicit main tree replacement with history and atomic backup, or verifier recommendation plus conservative host checks. Explicit user commands override the selected destination. No force push without a SHA lease; main update always preserves ancestry.
- Re-check workspace snapshot hashes before/after commit; record actual sync target and main backup. Auto main fallback only when remote state can be verified unchanged.
- Compact visible Auto Push controls, cached inspector/recent rendering, retained previous offline/model/automation/checkpoint features and Windows installer AppId.
- Windows installer and actual Ollama/GitHub remote still need local verification.

# AI Dev Studio 5.1.0

- Auto mode and instant readiness/Git status; streaming single-model chat, persistent local-only Ollama session.
- Full Access immediately changes local controls; Enter sends, Shift+Enter inserts newline.
- Dynamic role models, local catalogue + public Hugging Face GGUF discovery, model microbenchmark, optional candidate promotion, verified project-memory metadata.
- Auto Push no longer requires manually entered remote/test: discover tests, request real tests if missing, create private repo after successful verification, never overwrite main. Keep Git evidence in separate logs and sidebar.
- Existing sessions, workspace data, model weights and installer AppId retained. Checkpoints keep their original settings. Windows installer must be built locally.
- Limitations: no weight retraining, no cloud-only models, no arbitrary parallel chat during workflow, no guarantee of latency or complete model quality. No real remote push or Windows build in this environment.

## V5.4.1 — Copilot Windows Handoff
- Thêm provider `copilot_windows/manual-review` trong Cloud Team; chuyển yêu cầu và phản hồi thủ công, không truy cập dịch vụ Copilot tự động.
- Hộp thoại nội bộ, thông báo chờ trên thanh tiêu đề, kiểm tra JSON, mã yêu cầu riêng, hết hạn và hủy. Giữ checkpoint khi chưa nhận được phản hồi.
- Sửa giữ trạng thái checkbox đồng ý trong khi giao diện cập nhật; xóa sau khi gửi cấu hình.
- Installer 5.4.1. Xem COPILOT_WINDOWS.md.

## 5.6.1
- Route repository reports to bounded, read-only review; partial findings persisted, timeout and watchdog.
- Deduplicate read-only workflow actions; show review progress.

## V5.7.0

Context-bound numbered steps, visible failure/empty-response receipts, runtime-backed execution reports. 202 passed, 1 skipped (Windows). No claim of Codex parity.
