# AI Dev Studio V5.7 — Independent Agent Foundation

Đây là bản nâng cấp độc lập từ V5.6.3. Không cần Codex CLI để sử dụng chế độ Local. Các kết nối Cloud hiện có vẫn là tùy chọn, không phải điều kiện bắt buộc.

## Thay đổi đã triển khai

- `task_context.py`: phân giải yêu cầu ngắn như `bước 3` dựa trên tiêu đề bước có thật trong lịch sử hội thoại của cùng workspace. Không tìm thấy thì báo rõ, không bịa kế hoạch. Chỉ chế độ Auto hoặc Build và quyền ghi phù hợp mới thực thi. Nội dung bước được lưu trong request của job.
- `bước 3 đâu`, `bước 3 xong chưa`: đọc trạng thái job đã ghi nhận thay vì gọi model suy đoán. Các job của workspace khác không được dùng.
- Lệnh xây dựng tiếp nối yêu cầu thay đổi file thật. Nếu không có thay đổi, không công nhận hoàn thành. Kiểm thử và GitHub vẫn theo chính sách V5.6.3.
- Mỗi kết quả xây dựng có báo cáo từ dữ liệu runtime: số file thay đổi, mã thoát kiểm thử, SHA đồng bộ nếu đã xác minh và trở ngại nếu có. Báo cáo không được dùng để khẳng định đúng toàn bộ yêu cầu chỉ vì test đạt.
- Lỗi gọi Cloud, phản hồi trống, lỗi khởi chạy và worker kết thúc không có câu trả lời đều có phản hồi rõ trong chat thay vì chỉ ghi thông báo. Không tự đổi từ Local sang Cloud trả phí.
- Giữ giao diện, theme, Model Hub, Research, Android Companion, media, quyền truy cập, checkpoint và ba chế độ Git sync của phiên bản trước.

## Kiểm thử trên máy người dùng

1. Sao lưu `%LOCALAPPDATA%\AI Dev Studio`, đặc biệt workspace hiện đang có thay đổi chưa push. Tạm dừng nhiệm vụ và đóng ứng dụng cũ.
2. Giải nén, chạy `RUN_TESTS.bat`, sau đó chạy `START_STUDIO.bat`. Xác nhận sidebar hiển thị V5.7.0.
3. Trong workspace thử nghiệm, chọn Local, Auto, Workspace hoặc Full Access. Yêu cầu lập một kế hoạch có các tiêu đề `Bước 1: ...`, `Bước 2: ...`, `Bước 3: ...`.
4. Gõ `bước 3`. Kiểm tra có hoạt động thực tế và báo cáo file/test; không dùng dự án quan trọng để thử lần đầu. Gõ `bước 3 đâu` để kiểm tra trạng thái.
5. Thử Cloud riêng nếu muốn; xác nhận lỗi provider được hiển thị trong chat. Không cần API hoặc tài khoản Codex khi chạy Local.
6. Khi đã kiểm tra hoạt động thật trên Windows, chạy `BUILD_INSTALLER.bat`. Bộ cài đặt nằm trong thư mục `installer`.

## Tiêu chuẩn chức năng tham chiếu Codex — chưa tuyên bố tương đương

| Nhóm năng lực | Trạng thái thực tế | Điều kiện để đạt |
|---|---|---|
| Tạo dự án, đọc/sửa mã nguồn, terminal | Có engine hiện hữu | Thử với nhiều dự án thật, kiểm tra diff và test độc lập |
| Nhiệm vụ tiếp nối | Cải tiến trong V5.7 | Cần intent theo ngữ nghĩa, kế hoạch bền vững có trạng thái từng việc, không chỉ tiêu đề đánh số |
| Vòng đời nhiệm vụ và báo lỗi | Cải tiến trong V5.7 | Cần thử lỗi tiến trình, hủy, mất điện, tranh chấp tác vụ, khôi phục thật trên Windows |
| Kiểm chứng và Git | Có quy trình kiểm thử + xác minh SHA | Kiểm thử các dự án và GitHub remote thật; phân biệt đủ tiêu chí yêu cầu với chỉ chạy test xanh |
| Context | Có lịch sử và checkpoint, còn giới hạn ký tự | Cần compact context có cấu trúc, tìm kiếm ngữ nghĩa và bộ nhớ task dài hạn |
| Điều phối nhiều agent | Có vai trò cố định | Cần planner theo độ khó, phân công động, chọn công cụ và ngân sách theo nhiệm vụ |
| Cách ly thực thi | Chưa có sandbox cấp OS | Cần sandbox thực tế, worktree riêng và quyền công cụ nhất quán |
| Skills và mở rộng công cụ | Chưa có hệ thống tương đương đầy đủ | Cần giao diện công cụ thống nhất, skills, kiểm tra quyền và đánh giá plugin |
| Suy luận ngang Codex | Chưa xác minh | Cần benchmark dự án thật trên model local thực, đo độ đúng, tỷ lệ hoàn thành và thời gian |
| Huấn luyện model | Chưa có fine-tuning | Cần dữ liệu đã kiểm chứng, pipeline train/eval, phiên bản và rollback |

## Giới hạn kiểm thử

203 bài được chạy: 202 đạt, 1 bài dành riêng Windows được bỏ qua trên Linux. 10 bài mới bao gồm xử lý bước đánh số, trạng thái, phân biệt workspace, lỗi worker/Cloud/khởi chạy và báo cáo kiểm chứng. Phần model dùng giả lập ở các bài liên quan; một số bài kế thừa thực thi Git và test Python thật trong repository cục bộ. Chưa chạy model thật, Windows native, API cloud thật hay thử trực tiếp trên Smarthome. Chưa có APK hay Setup.exe được biên dịch mới trong gói nguồn này. Không cam kết 100% công năng hoặc chất lượng suy luận Codex.
