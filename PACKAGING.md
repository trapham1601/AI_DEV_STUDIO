# V5.6 packaging note

Build Windows bundles `media_runtime_entry.py` as worker data and `INSTALL_MEDIA_RUNTIME.bat` into installed app. Heavy AI dependencies are installed into a separate user data venv on demand; media weights are not embedded in Setup.exe. See V5_6_GUIDE.md.

# AI Dev Studio V5.4 — AI Hub & Mobile Command

**Tài liệu hiện hành:** [V5_4_GUIDE.md](V5_4_GUIDE.md). Phiên bản 5.4.0 dùng WebView2; AI Hub, Android Companion (mã nguồn), Cloud Team và tối ưu workflow. Windows: START_STUDIO.bat, BUILD_INSTALLER.bat. Android: BUILD_ANDROID.bat hoặc Android Studio. Nội dung phía dưới là tài liệu các phiên bản cũ; ưu tiên hướng dẫn V5.4 khi có khác biệt.

---

# Đóng gói V5.3 — lưu ý bổ sung

Desktop mới dùng pywebview 6.2+ / Python.NET 3.2+ và Microsoft Edge WebView2 Runtime. START_STUDIO.bat tự cài dependency nếu thiếu. BUILD_WINDOWS.bat đóng gói WebView + web assets; BUILD_INSTALLER.bat tạo bộ cài 5.3.0. Đọc V5_3_GUIDE.md trước. Nếu thiếu WebView2 Runtime, cài từ https://developer.microsoft.com/microsoft-edge/webview2/ . Windows native chưa được kiểm thử ở đây.

# Đóng gói AI Dev Studio V5 trên Windows

## Chuẩn bị

- Windows 10/11 x64, Python x64 (khuyến nghị 3.12 hoặc 3.13), Inno Setup 6. Microsoft Edge phải được cài để mở cửa sổ App Mode (fallback trình duyệt mặc định nếu không tìm thấy Edge).
- Ollama, Git, GitHub CLI là ứng dụng ngoài, không nhúng model vào installer. Python độc lập có thể vẫn cần cho dự án Python được AI xây dựng.
- Kết nối Internet khi build để tải thư viện PyInstaller, Pillow, psutil và pypdf.

## Các lệnh

1. Mở thư mục mã nguồn V5, chạy `START_STUDIO.bat` (chạy thử UI mới) và đóng lại.
2. Chạy `BUILD_INSTALLER.bat`. Bản vá tìm ISCC trong PATH, Windows Registry hoặc đường dẫn thủ công vẫn được tích hợp.
3. Script tạo môi trường build, cài thư viện, chạy `python -m unittest -v`, đóng gói `app_v5.py` cùng web assets và worker riêng, chạy smoke test API/UI host + worker thật, rồi gọi Inno Setup.
4. Sau thông báo `INSTALLER READY` chạy:

    `installer\AI_Dev_Studio_V5_Setup.exe`

5. Cài vào thư mục mặc định hoặc chọn ổ khác, tích Desktop shortcut nếu muốn. AppId của V4 được giữ để hỗ trợ nâng cấp. Phiên bản mới là 5.2.0.

Thay vì installer, `BUILD_WINDOWS.bat` tạo thư mục `dist\AIDevStudio\AIDevStudio.exe`, phải sao chép cả thư mục chứa `_internal` và `worker` nếu dùng portable.

Ứng dụng V5 dùng HTML/CSS trong Edge App Mode, không dùng Electron/Tauri hay Python Tkinter để vẽ giao diện chính. PyInstaller chỉ đóng gói host Python và assets; Edge là thành phần runtime ngoài (thường có trên Windows). Một cửa sổ trình duyệt riêng dùng profile cục bộ và API loopback được bảo vệ bằng token ngẫu nhiên mỗi phiên; không host ra LAN. Nếu không tìm thấy Edge, host mở trình duyệt mặc định và cần bấm Exit trong giao diện khi muốn thoát.

## Dữ liệu cũ

Tạm dừng và đóng bản V5.1 hoặc phiên bản trước khi cài. Sao lưu `%LOCALAPPDATA%\AI Dev Studio`. Installer không xóa dữ liệu, model hoặc workspace. V5 đọc metadata/automation/checkpoint cũ, có dữ liệu phiên chat và tùy chọn UI riêng. Không mở V4 và V5 cùng lúc. Nếu đã cài ở thư mục ngoài Downloads, có thể xóa thư mục build sau khi xác nhận V5 khởi động được.

## Nếu lỗi

- Inno Setup không tìm thấy: nhập đường dẫn đầy đủ tới `ISCC.exe` khi được hỏi, hoặc `set ISCC_EXE=C:\...\ISCC.exe` trước khi gọi script.
- Lỗi test: giữ nguyên kiểm thử, xem tên test/traceback; không bypass để tạo installer giả thành công.
- Không mở app: kiểm tra Edge, log `%LOCALAPPDATA%\AI Dev Studio\startup-error-v5.log`; thử `START_STUDIO.bat` từ mã nguồn để thấy lỗi console. `python app_v5.py --browser` dùng trình duyệt mặc định.
- Model không phản hồi: kiểm tra Ollama, RAM, model, giới hạn context và Nhật ký; không phải lỗi bộ cài.

Bộ cài V5 cần được biên dịch và xác minh thực tế trên Windows của bạn. Chưa có Setup.exe biên dịch sẵn trong ZIP.
