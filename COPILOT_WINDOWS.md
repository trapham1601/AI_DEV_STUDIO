# Microsoft Copilot Windows — tham gia đội AI (V5.4.1)

## Ba loại Copilot khác nhau

- Microsoft Copilot Windows (tài khoản cá nhân): cầu nối do người dùng thao tác, không phải API. Microsoft quy định không dùng bot/chương trình để truy cập Copilot cá nhân. Không dùng UI Automation, cookie, token phiên, endpoint nội bộ hoặc scraping để điều khiển dịch vụ.
- GitHub Copilot CLI: adapter thử nghiệm đã có trong V5.4, kết nối bằng công cụ chính thức và tài khoản GitHub, không phải ứng dụng Microsoft Copilot Windows.
- Microsoft 365 Copilot Chat API: lựa chọn tích hợp chính thức cho tài khoản tổ chức phù hợp, không hỗ trợ delegated personal Microsoft account. API beta và các quyền Graph diện rộng; bản này không triển khai adapter doanh nghiệp. Không mặc định gửi dữ liệu công ty.

Nguồn đối chiếu (30/11/2026):
- https://www.microsoft.com/en/copilot/termsofuse
- https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/chat/copilotroot-post-conversations
- https://support.microsoft.com/vi-vn/microsoft-365-copilot/access-microsoft-365-copilot-on-windows

## Kích hoạt

1. AI Hub → Cloud → Microsoft Copilot Windows → Bật Copilot Windows. Xác nhận cầu nối thủ công. Không nhập API key, mật khẩu hoặc model ID.
2. Bật Cloud Team (điều khiển định tuyến toàn bộ nguồn ngoài local). Các nguồn khác chỉ được gọi nếu đã kết nối và gán; không tự bật API trả phí.
3. AI Hub → Agent & Research → chọn vai trò Kiểm chứng (Auditor) hoặc Nghiên cứu (Researcher), chọn nguồn `copilot_windows / manual-review` → Gán nguồn. Có thể gán các vai trò khác; nên chỉ gán một vai trò để tránh phải chuyển nhiều lượt.
4. Giao một nhiệm vụ Xây dựng. Bật Research nếu sử dụng Researcher hoặc Auditor.
5. Khi đến vai trò được gán, nhấn nút “Copilot · Chờ phản hồi” trên thanh tiêu đề. Kiểm tra nội dung, loại bỏ bí mật hoặc mã nguồn không được phép chia sẻ. Sao chép yêu cầu, tự mở Microsoft Copilot Windows, tự đăng nhập vào ứng dụng chính thức nếu cần và dán yêu cầu.
6. Tự sao chép phản hồi JSON, dán vào Studio, kiểm tra rồi nhấn “Xác nhận & chuyển cho agent”. Bộ điều phối kiểm tra JSON, áp dụng các quyền và công cụ hiện tại, sau đó tiếp tục luồng. Nếu JSON chưa hợp lệ, hãy yêu cầu Copilot trả đúng cấu trúc. Các đề xuất không tự chứng minh đã kiểm thử; kết quả kiểm tra thực tế vẫn là căn cứ.

Mỗi lượt chờ tối đa 10 phút; mặc định 10 lượt cho kết nối thủ công, có thể cấu hình giới hạn tại Cloud Team (1–50). Khi quá hạn/hủy, nhiệm vụ dừng và checkpoint vẫn có thể tiếp tục sau khi bật đúng nguồn. Không tự chạy tiếp bằng một model trả phí hoặc giả báo kết quả. Cấu hình nguồn theo phiên ứng dụng; sau khi khởi động lại, cần kết nối và bật Cloud Team trước khi tiếp tục checkpoint. Không dùng vai trò thủ công cho các lịch chạy không có người giám sát; dùng local hoặc adapter API chính thức thay thế. Companion không có quyền tự bật cloud hoặc truy cập nội dung cầu nối.

## Bảo mật và giới hạn

- Không có kết nối mạng từ adapter này đến Copilot, không tự động nhập hoặc đọc cửa sổ, không đồng bộ tài khoản. Nút mở ứng dụng chỉ là launcher do người dùng chọn.
- Phản hồi được người dùng cung cấp, không xác minh danh tính/tài khoản Microsoft hay nguồn gốc nội dung. Không nhập dữ liệu nhạy cảm, bí mật, token, hoặc nội dung không được phép chia sẻ. Kết quả có thể sai; luôn kiểm chứng.
- Không thay đổi các điều kiện GitHub Auto Push, quyền workspace, hoặc sandbox (terminal vẫn không có sandbox cấp hệ điều hành).
- Không cam kết Copilot cá nhân miễn phí không giới hạn. Hạn mức sản phẩm Microsoft vẫn áp dụng.

## Build

Tắt phiên bản cũ, sao lưu `%LOCALAPPDATA%\AI Dev Studio`, giải nén bản mới. Chạy START_STUDIO.bat để thử, BUILD_INSTALLER.bat để biên dịch bộ cài Windows. Phiên bản installer 5.4.1. Android Companion và Ollama không thay đổi.

Kiểm thử: 147 bài Python (146 đạt, 1 bỏ qua riêng Windows), kiểm thử Chromium với cầu nối Python và dữ liệu giả lập. Không có kiểm thử Microsoft Copilot thật hoặc Windows native. Xem TEST_RESULTS.txt và V541_UI_TEST_RESULTS.txt.
