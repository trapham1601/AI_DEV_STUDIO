# V5.5.1 – Windows UTF-8 hotfix

- 86 implicit Path.read_text/write_text calls changed to explicit UTF-8.
- Windows entry scripts enable UTF-8 for Python; build tests explicitly use `-X utf8`.
- Added two regression tests. No test disabled.
- Installer version 5.5.1; same AppId, no data migration.

## Cách dùng
Đóng Studio. Giải nén bản đầy đủ hoặc chép các file trong bản vá vào thư mục nguồn V5.5 (giữ cấu trúc thư mục và ghi đè file cũ). Chạy RUN_TESTS.bat, sau đó BUILD_INSTALLER.bat. Không cần tải lại model.

Kiểm thử trong Linux/Python 3.13, mô phỏng mặc định CP1252 cho Path.read_text/write_text; chưa chạy Windows/Python 3.14 hoặc biên dịch installer thật.
