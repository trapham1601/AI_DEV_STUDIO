# AI Dev Studio 5.9 — Steering & Independent Tools

## Mục tiêu
Tiếp tục xây dựng engine độc lập, lấy công năng Codex làm chuẩn. Không yêu cầu Codex CLI, không tự kích hoạt AI trả phí. Không cam kết chất lượng suy luận ngang Codex khi chưa có benchmark thực.

## Cài đặt
1. Dừng tác vụ V5.8 tại checkpoint; sao lưu `%LOCALAPPDATA%\AI Dev Studio`.
2. Giải nén V5.9, chạy `RUN_TESTS.bat`, `START_STUDIO.bat`.
3. Kiểm tra thanh bên trái V5.9.0; sau đó `BUILD_INSTALLER.bat`.
4. Ollama và các model đã tải vẫn sử dụng được. Không chuyển quyền hoặc nguồn cloud tự động. Nên dùng nhiệm vụ mới để thử V5.9.

## Steering — đổi yêu cầu khi tác vụ đang chạy
Nhập nội dung bổ sung/thay đổi vào ô chat, nhấn **Điều chỉnh** (trong vùng tiến độ) thay vì gửi để xếp hàng. Xác nhận. Khi worker tới checkpoint an toàn, nó bỏ response/hành động chưa thực thi của kế hoạch cũ và lập lại kế hoạch; giữ thay đổi đã thực hiện, lịch sử công cụ, số lượt AI đã sử dụng, quyền ban đầu và chính sách Git. Kết quả test cũ không được dùng làm kết quả test mới. Không tự hoàn tác thay đổi đã thực hiện: yêu cầu cụ thể nếu cần. Tối đa 5 lần/tác vụ, một điều chỉnh chờ. Lệnh terminal hoặc suy luận đã bắt đầu không được ngắt giữa chừng; khi tool chưa xác định tác dụng phụ, vẫn cần quy trình phục hồi checkpoint.

## Subagents
Agent có tool `delegate_review`: tối đa hai reviewer độc lập đọc trích đoạn 1–4 file mỗi reviewer, chỉ local, không gọi cloud, không tool lồng nhau, không tự sửa code. Tối đa 3 batch/tác vụ; số lượt được trừ vào ngân sách chung. Có trạng thái và kết quả ở panel tiến độ. Hai lời gọi được điều phối đồng thời bằng threads; Ollama có thể tuần tự hóa suy luận do GPU/bộ nhớ. Không hứa tăng tốc. Kết quả reviewer là ý kiến, không thay thế test thật. Chưa chạy nhiều tác vụ ghi song song hoặc tự hợp nhất worktree.

## Git review
GitHub → Review từng hunk. Xem vùng thêm/xóa, chọn Hoàn tác vùng này và xác nhận. Chỉ hỗ trợ vùng văn bản UTF-8 của file tracked, sửa chưa stage; không sửa index hoặc push. Token gắn với diff và byte file; nếu thay đổi sau khi mở review, phải mở lại. New/delete/rename/binary/mode changes chưa hỗ trợ. Cần kiểm thử lại sau khi hoàn tác; kết quả test cũ là lịch sử, không xác nhận mã hiện tại.

## MCP cục bộ
Cài đặt → Quản lý MCP. Đăng ký tên server và command JSON array (đường dẫn tuyệt đối đến chương trình tin cậy, không dùng BAT/shell). Ví dụ `["C:/path/python.exe", "C:/trusted/server.py"]` nếu đã có server tương thích. Không đưa API key hoặc mật khẩu vào command. Chỉ thực thi sau xác nhận. Khám phá tools, xem schema (preview), nhập JSON object và xác nhận mỗi lần gọi tool. Đây là bridge legacy STDIO handshake hỗ trợ 2024-11-05 đến 2025-11-25, không phải full MCP plugin SDK. Server có quyền Windows của người dùng; không phải sandbox. Không tự cài MCP từ repo, không tự gọi MCP từ model, không hỗ trợ OAuth, HTTP transport, modern lifecycle 2026-07-28, resources/prompts. Nếu timeout, không tự gọi lại vì tool có thể đã gây tác dụng phụ.

## Nghiệm thu
- `TEST_RESULTS_V59.txt`: 223 bài chạy, 222 đạt, 1 Windows 8.3 bỏ qua. Có sửa file và chạy unittest thật, kiểm thử steering với model giả lập, parallel mock barrier, Git diff thật, tiến trình MCP STDIO test thật.
- `UI_TEST_RESULTS_V59.txt`: Chromium qua App dispatch; steering, revert hunk thật, MCP panel, hàng đợi V5.8. Không phải Windows WebView2 native.
- `RUN_AGENT_BENCHMARK.bat`: benchmark 3 nhiệm vụ thật bằng Ollama; chưa chạy tại môi trường đóng gói vì không có Ollama/trọng số. Đây không phải chứng nhận ngang Codex.
- `CODEX_ACCEPTANCE.md`: các công năng còn thiếu. Sandbox OS, multi-worker ghi song song, mục tiêu dài hạn, MCP agent tự gọi, cải thiện ngữ nghĩa và fine-tuning vẫn chưa hoàn thành.
