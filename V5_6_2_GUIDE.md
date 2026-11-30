# AI Dev Studio V5.6.2 — Context-aware execution

## Lỗi đã sửa
- Câu `hãy hiện thực hóa các đề xuất bạn đưa ra nãy giờ` trước đây rơi vào chat thuần văn bản, không có công cụ. Auto và Xây dựng nay nhận diện yêu cầu triển khai tiếp nối.
- Lệnh nối tiếp lấy mục tiêu và đề xuất từ lượt trước trong cuộc trò chuyện hiện tại; bỏ qua các lượt yêu cầu triển khai nối tiếp trước đó. Tin nhắn mới được gắn workspace để hạn chế dùng nhầm dữ liệu giữa dự án. Tin nhắn cũ không có metadata workspace vẫn chỉ được lấy từ phiên hội thoại đang chọn.
- Không tự nâng quyền Chỉ đọc hoặc tự chọn Cloud. Nếu người dùng chủ động chọn Trao đổi, hệ thống hướng dẫn chuyển chế độ mà không gọi model để giả vờ thực thi.
- Nếu không tìm thấy đề xuất hoặc vượt ngân sách 5.400 ký tự tổng của mục tiêu/câu lệnh/đề xuất, yêu cầu chọn nhóm cụ thể. Không tự bịa dự án hoặc bỏ bớt đề xuất một cách im lặng.
- Nhiệm vụ nối tiếp yêu cầu thay đổi mã nguồn đã được xác nhận; nếu không có thay đổi, không xác nhận đã triển khai hoặc auto push. Điều này không chứng minh tất cả đề xuất đã được thực hiện. Kiểm thử thành công vẫn là điều kiện cần của trạng thái verified.
- Chat Local thêm chỉ dẫn trả lời đúng yêu cầu, không giả lập lượt người dùng, không nhắc lại hướng dẫn hệ thống và giữ ngữ cảnh trước khi nối tiếp phản hồi dài. Thêm stop sequences cho một số dấu phân vai thường gặp; không bảo đảm loại bỏ mọi trường hợp model sinh nội dung lạc đề. Cloud chat nhận chỉ dẫn tương tự.

## Cách dùng
1. Dừng nhiệm vụ cũ, sao lưu `%LOCALAPPDATA%\AI Dev Studio`, đóng app.
2. Giải nén bản mới, chạy `START_STUDIO.bat`, kiểm tra sidebar V5.6.2.
3. Chọn dự án Smarthome và hội thoại có đề xuất gốc. Nếu lịch sử đã bị lạc đề hoặc đề xuất quá dài, tạo cuộc trò chuyện mới trong dự án, yêu cầu đánh giá và triển khai từng nhóm cụ thể.
4. Chọn Tự động hoặc Xây dựng, chọn nguồn Local hoặc Hybrid theo kết nối và quyền đã cấp, sau đó gửi yêu cầu. Xem nhật ký/terminal và Git Diff để xác nhận thao tác thực tế. Chỉ bật Auto Push nếu muốn đồng bộ và đã cấp quyền.
5. Chạy `RUN_TESTS.bat`, rồi `BUILD_INSTALLER.bat` để tạo bộ cài Windows. Không cần tải lại model.

## Xác minh
186 bài chạy: 185 đạt, 1 bỏ qua (Windows-specific), trên Linux. 10 bài mới gồm định tuyến đúng câu trong ảnh, giữ đề xuất, bỏ qua lần trả lời sai, chặn quyền chỉ đọc, kiểm tra workspace, không báo hoàn thành khi không thay đổi, giữ ngữ cảnh khi nối tiếp, thực thi sửa file và unittest thật với model giả lập. Chưa chạy model Ollama thật, API cloud thật, Windows native hoặc bộ cài trên Windows. Đây là cải tiến engine điều phối, không phải huấn luyện lại trọng số 4 model. Không bảo đảm chất lượng bằng Codex hoặc ChatGPT. Kho kiến thức và benchmark trước đó vẫn được giữ; không thay đổi trọng số model.
