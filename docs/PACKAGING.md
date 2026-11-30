# Đóng gói AI Dev Studio V6.2 trên Windows

Build Windows bundles `media_runtime_entry.py` as worker data and `INSTALL_MEDIA_RUNTIME.bat` into the installed app. Heavy AI dependencies are installed into a separate user-data venv on demand; model weights are not embedded in Setup.exe.

## Chuẩn bị

- Windows 10/11 x64, Python x64 3.12–3.14 và Inno Setup 6.
- Microsoft Edge/WebView runtime, Ollama và Git là dependency ngoài; model không được nhúng vào installer.
- Kết nối Internet khi build để tải thư viện build và runtime tùy chọn.

## Các lệnh

1. Chạy `START_STUDIO.bat` để kiểm tra UI từ source.
2. Chạy `BUILD_WINDOWS.bat` để tạo portable bundle hoặc `BUILD_INSTALLER.bat` để tạo installer.
3. Chờ script chạy compile, test và smoke checks; không bypass khi test lỗi.
4. Sau thông báo `INSTALLER READY`, chạy installer trong thư mục `installer`.

`BUILD_WINDOWS.bat` tạo thư mục `dist\AIDevStudio\`. Khi phân phối portable phải giữ toàn bộ thư mục `_internal`, worker và web assets.

Ứng dụng dùng HTML/CSS trong Edge App Mode, không dùng Electron/Tauri hay Tkinter để vẽ giao diện chính. PyInstaller chỉ đóng gói host Python và assets; Edge là runtime ngoài. API loopback được bảo vệ bằng token ngẫu nhiên mỗi phiên và không host ra LAN.

## Dữ liệu người dùng

Tạm dừng và đóng ứng dụng trước khi cài bản mới. Sao lưu `%LOCALAPPDATA%\AI Dev Studio`. Installer không xóa model hoặc workspace.

## Nếu lỗi

- Inno Setup không tìm thấy: đặt `ISCC_EXE` tới `ISCC.exe` hoặc cài Inno Setup 6.
- Không mở app: kiểm tra Edge/WebView runtime và `startup-error-v5.log` trong AppData.
- Model không phản hồi: kiểm tra Ollama, RAM/VRAM, model, timeout profile và Nhật ký.
- Test lỗi: giữ nguyên traceback và sửa nguyên nhân; không bypass để tạo installer giả thành công.

Bộ cài cần được build và xác minh thực tế trên Windows của người dùng.
