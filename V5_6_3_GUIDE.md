# V5.6.3 – Verified Git Sync

- Auto Push: giữ nguyên điều kiện kiểm thử đạt, quyền truy cập và ba đích main/branch/auto. Kiểm chứng SHA nhánh remote sau push, không dựa riêng vào exit code.
- Báo cáo số tệp thay đổi trong nhiệm vụ, SHA và nhánh đích. Push nhánh không có thay đổi không chứng minh triển khai thành công.
- Câu hỏi trạng thái GitHub và câu nối tiếp “đã thử lại chưa” sau câu hỏi trạng thái GitHub chạy kiểm tra Git thật (ls-remote), không gọi AI. Không tự push khi chỉ hỏi trạng thái.
- Khi nhiệm vụ đang chạy hoặc không có Internet, không xác nhận trạng thái mới từ báo cáo cũ.
- Không tự retry push không xác định hoặc vượt quy tắc bảo vệ nhánh. Kiểm thử thất bại vẫn chặn Auto Push.
- Chưa kiểm thử Windows native/Ollama thật hoặc push vào GitHub thật. Đã kiểm tra Git bare remote cục bộ, mô phỏng model. 193 bài kiểm thử, 192 đạt, 1 bỏ qua.

## Nâng cấp
Đóng app cũ, sao lưu %LOCALAPPDATA%\AI Dev Studio, giải nén, chạy START_STUDIO.bat. Kiểm tra V5.6.3, chạy RUN_TESTS.bat rồi BUILD_INSTALLER.bat. Không xóa workspace cũ.
