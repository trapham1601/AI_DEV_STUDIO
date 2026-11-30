# AI Dev Studio V6.1 — Hướng dẫn tích hợp và sao chép hội thoại

## Mở hướng dẫn
- Sidebar → **Hướng dẫn** (biểu tượng sách), hoặc nhấn F1, hoặc nhập `/help` trong chat và Enter. Đây là lệnh UI, không gọi model và không gửi dữ liệu ra ngoài.
- Tìm kiếm theo tên lệnh hoặc chức năng, hỗ trợ từ khóa tiếng Việt không dấu. Chọn nhóm để cuộn tới nội dung; chọn **Chèn vào chat** để điền ví dụ (không tự gửi và không tự bật quyền). Nếu đã có bản nháp, ứng dụng hỏi trước khi thay.
- Hướng dẫn dùng giao diện theme hiện tại, hỗ trợ Việt/Anh/Nhật.

## Lệnh chính
| Lệnh | Công dụng |
|---|---|
| `/help` | Mở hướng dẫn |
| `/goal <mục tiêu>` | Tạo mục tiêu dài hạn |
| `/goal` | Xem trạng thái |
| `/goal pause` | Dừng lượt tiếp theo |
| `/goal resume` | Tiếp tục mục tiêu tạm dừng khi rảnh |
| `/goal clear` | Xóa mục tiêu khi rảnh; giữ file và checkpoint |

Goal V6.0/V6.1 cần workspace có test, Local, quyền Terminal, Workspace hoặc Full Access và tắt Auto Push. Tối đa 3 lượt trong tổng ngân sách AI. Đọc [V6_0_GUIDE.md](V6_0_GUIDE.md) để biết giới hạn phục hồi và kiểm chứng. Không có thêm slash command giả định.

## Sao chép
- Kéo chuột qua văn bản trong tin nhắn, code hoặc nhật ký rồi Ctrl+C. Trong lúc kéo/đang chọn trong hội thoại, bản cập nhật hiển thị mới được hoãn để không mất vùng chọn; khi bỏ chọn, lần poll tiếp theo cập nhật lại. Worker vẫn chạy.
- Biểu tượng Copy dưới cả tin nhắn của bạn và AI sao chép nguyên văn (Markdown gốc). Biểu tượng Copy trên code block sao chép riêng mã. Biểu tượng Copy trên thanh tiêu đề sao chép toàn bộ hội thoại hiện tại, gồm vai trò và thời điểm.
- Chỉ hiện thông báo thành công khi Clipboard API hoặc cơ chế dự phòng báo thành công. Không gửi nội dung clipboard ra ngoài.
- Native Shell bật `text_select=True`, giữ `easy_drag=False`; chỉ title bar là vùng kéo cửa sổ.

## Cập nhật
Đóng bản cũ, sao lưu AppData, giải nén V6.1, chạy `START_STUDIO.bat`. Kiểm tra WORKSPACE / V6.1.0. Sau đó `BUILD_INSTALLER.bat` nếu muốn tạo bộ cài. Không cần tải model lại. V6.1 là nâng cấp giao diện và hướng dẫn; không thay đổi engine AI, dữ liệu checkpoint hoặc chính sách Git.

## Kiểm chứng
Kiểm thử Python cấu hình native bằng mock và kiểm thử Chromium với App dispatcher thật. Thao tác kéo chọn thực tế, sự kiện Ctrl+C và nội dung copy, tìm kiếm, chèn lệnh không gửi, phím F1 và `/help` đã được kiểm tra trong Chromium. Chưa thử trực tiếp WebView2 trên Windows hoặc biên dịch installer; không có suy luận model trong kiểm thử UI.
