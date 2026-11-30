> V3.2.1: sửa chuẩn hóa đường dẫn Windows; xem WINDOWS_FIX.md.

# AI DEV STUDIO V3.2 — Studio UI & Windows packaging

Ứng dụng desktop Windows/Linux viết bằng Python + Tkinter, điều phối 4 model Ollama local. Không cần API key; không sử dụng API AI cloud. Có thể giữ mạng để tải model, cài thư viện, clone/push GitHub. Chi phí điện, phần cứng, mạng và dịch vụ ngoài AI không nằm trong cam kết miễn phí API.

## Khởi động Windows

1. Cài Python 3.11 trở lên (chọn Add Python to PATH, giữ tùy chọn Tcl/Tk): https://www.python.org/downloads/windows/
2. Cài Ollama mới: https://ollama.com/download/windows
3. Nếu cần GitHub, cài Git: https://git-scm.com/download/win và GitHub CLI: https://cli.github.com/
4. Giải nén toàn bộ thư mục, chạy `START_STUDIO.bat`. Không cần cài thêm thư viện Python cho giao diện. `INSTALL_OPTIONAL.bat` cài psutil để hiển thị CPU/RAM.
5. Mục **Cài đặt**: chọn profile, bấm **Tải 4 model**, sau đó **Kiểm tra 4 model**. Chỉ tải lần đầu hoặc đổi profile. Kiểm tra log nếu lỗi. Dung lượng model không nằm trong ZIP.
6. Mục **Nhiệm vụ**: mở thư mục hoặc clone GitHub; nhập nhiệm vụ. Nếu cần test, nhập JSON argv, ví dụ `["python","-m","pytest"]`. Bật quyền terminal nếu cần; chỉ cho dự án đáng tin cậy. Nhấn Chạy 4 AI.

## Profiles (ước lượng, tải model tuần tự)

| Profile | Model architect / coder / debugger / tester | RAM tham khảo |
|---|---|---|
| lite | gemma3:1b / qwen2.5-coder:3b / deepseek-r1:1.5b / qwen3:1.7b | 8 GB trở lên |
| balanced | gemma3:4b / qwen2.5-coder:7b / deepseek-r1:7b / qwen3:4b | 16 GB trở lên |
| power | gemma4:12b / qwen3-coder:30b / deepseek-r1:14b / glm-4.7-flash:latest | ưu tiên 48–64 GB |

Không cần NVIDIA; CPU-only có thể rất chậm. Dung lượng weights và context phụ thuộc phiên bản/quantization. Profile power chưa thử tải trong môi trường phát triển; nếu thiếu model, dùng balanced/lite. Không phải bốn model cloud ban đầu. Model nhỏ có thể trả sai JSON hoặc không hoàn tất dự án lớn.

## GitHub

Đăng nhập trong PowerShell, không nhập token vào prompt:

```powershell
gh auth login
gh auth setup-git
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

- Clone GitHub HTTPS trực tiếp hoặc mở Git repo local sạch, có commit và remote origin HTTPS GitHub. Repository có thay đổi chưa commit sẽ bị từ chối để tránh làm mất công việc. Thư mục không phải Git chỉ được sao chép, không có remote tự động; hãy tạo repository bằng Git/GitHub trước nếu muốn đồng bộ.
- Studio tạo workspace riêng và nhánh `ai/studio-...`. Mã nguồn gốc không bị sửa bởi thao tác file thông thường. Với repo Git, clone lấy commit hiện có; submodule không tự clone, Git LFS không tải blob tự động. Cần thiết lập chúng thủ công nếu dự án sử dụng.
- Tab GitHub: Diff / Status, Commit, Push, Pull --ff-only (nhánh AI đã có trên remote), Tạo Pull Request. PR yêu cầu push trước và gh đã xác thực. Không merge hoặc force push tự động, không push trực tiếp main.
- Auto push mặc định tắt. Nếu bật, phải có remote, quyền terminal và lệnh test rõ ràng; chỉ thử commit/push khi review hoàn tất và lệnh test có exit code 0. Test có thể chưa bao phủ tất cả lỗi hoặc có thể bị AI chỉnh sửa; review diff trước khi push là lựa chọn an toàn hơn. Kiểm tra secret theo mẫu và đường dẫn chỉ là best effort, không bảo đảm phát hiện mọi bí mật. Không gửi repository nhạy cảm ra remote nếu chưa được phép.

## Giao diện và giới hạn

Nhiệm vụ có 4 agent, luồng log trực tiếp, composer và quyền/test có thể thu gọn; Code có cây file và trình soạn thảo text UTF-8 cơ bản; GitHub có diff/status; Terminal/Logs có lệnh dạng argv JSON và output; Models & Settings có profile và tùy chọn CPU; History có báo cáo JSON. Chat riêng hỏi đáp một lượt, không có công cụ file/terminal. Tạm dừng chờ ranh giới thao tác; có thể buộc dừng nếu cần. Chọn Tiếp tục checkpoint để khôi phục đúng phiên V3.1 thay vì Chạy 4 AI (tạo phiên mới). Git có thể dùng để khôi phục thủ công; chưa có nút rollback riêng. Không có Monaco, PySide6, SQLite, GPU/VRAM monitor hoặc EXE đã biên dịch (có script BUILD_WINDOWS.bat); lịch sử lưu JSON cục bộ. Đường dẫn dữ liệu Windows: `%LOCALAPPDATA%\AI Dev Studio`.

**Bảo mật:** Ollama được khởi động server riêng loopback và kiểm tra log local-only (`OLLAMA_NO_CLOUD=1`). Không kết nối cloud AI. Terminal là quyền thực thi mã tùy ý của tài khoản Windows, KHÔNG phải sandbox; chạy lệnh có thể đọc hoặc sửa ngoài workspace, gửi dữ liệu qua mạng, truy cập credential lưu sẵn. Blocklist không phải hàng rào bảo mật; ưu tiên VM và tài khoản không admin. Không chạy terminal tự động với repo không tin cậy. GitHub là truyền mã nguồn qua mạng do người dùng cho phép. Không ngắt Wi-Fi là được. Nếu yêu cầu air-gap, hãy cấu hình firewall/VM riêng và tắt đồng bộ.

## Kiểm thử

Chạy `RUN_TESTS.bat` hoặc `python -m unittest -v`. 26 bài kiểm thử đã chạy ở Linux gồm luồng AI giả lập, quyền file, cấu hình local, Git clone/commit trên repo thử nghiệm, kiểm tra remote/branch và auto-push giả lập. GUI V3.1 smoke test chạy bằng Xvfb (mở ứng dụng và hộp thoại checkpoint). Chưa chạy thực tế trên Windows, chưa tải weights Ollama, chưa đăng nhập hoặc push GitHub thật. Không có cam kết AI sửa thành công mọi dự án.

Tài liệu: https://docs.ollama.com/faq ; https://docs.ollama.com/api ; https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli


## V3.1 — Tiếp tục checkpoint

- Giải nén V3.1 vào thư mục riêng và chạy START_STUDIO.bat. Dữ liệu ứng dụng vẫn ở cùng thư mục V3 (`%LOCALAPPDATA%\AI Dev Studio` trên Windows); không cần tải lại model đã có. Phiên V3 cũ không có checkpoint đủ chi tiết, không thể chuyển thành resume chính xác.
- Khi chạy một nhiệm vụ mới, checkpoint tự lưu tại `jobs/<job>/checkpoint.json` bên ngoài workspace. Lưu cấu hình và quyền ban đầu, vòng, vai trò, bước, phản hồi model hoàn chỉnh, chỉ số thao tác, hai kết quả tool gần nhất (đúng context engine đang sử dụng), kết quả test, ghi chú, hash file và trạng thái Git. Không xóa jobs/workspaces nếu còn cần resume. Checkpoint chứa nội dung mã nguồn và output terminal ở dạng JSON cục bộ không mã hóa; bảo vệ thư mục dữ liệu, không commit/upload checkpoint.
- Bấm **Tạm dừng** để đợi hoàn thành thao tác hiện tại và lưu checkpoint. Có thể bấm **Buộc dừng** nếu bị treo. Sau khi mở lại Studio, bấm **Tiếp tục checkpoint** ở Dashboard hoặc History, chọn phiên và xác nhận quyền. Không cần nhập lại yêu cầu. Không chọn Chạy 4 AI nếu muốn tiếp tục cùng phiên.
- Các thao tác đã được ghi nhận hoàn tất không chạy lại. Nếu bị ngắt giữa một nhóm thao tác, resume từ chỉ số chưa hoàn thành. Các thao tác ghi file dùng journal trước khi sửa, hash trước/sau và thay file nguyên tử. Resume tự kiểm tra trạng thái trước/sau, không áp dụng replace lần hai. Nếu phản hồi model đang được sinh và chưa lưu thì gọi lại model; không lưu KV cache hoặc chuỗi token đang sinh. Giới hạn lượt model/vòng giữ nguyên; nếu đã chạm giới hạn thì cần nhiệm vụ mới, không tự vượt giới hạn.
- Nếu terminal/test bị buộc dừng trước khi ghi kết quả, không thể bảo đảm tác dụng phụ chưa xảy ra; kiểm tra tiến trình và workspace, xác nhận chạy lại nếu phù hợp. Nếu bị ngắt trong commit/push, không tự retry Git; kiểm tra remote và dùng tab GitHub thủ công. Không tự push khi test chưa đạt. Nếu file thuộc phạm vi theo dõi hoặc HEAD/branch/index/remote thay đổi bên ngoài checkpoint, hệ thống từ chối tiếp tục; khôi phục nội dung phù hợp hoặc bắt đầu nhiệm vụ mới. Hash không bao phủ file bị loại trừ (venv, build, secrets...) và không phục hồi trạng thái bên ngoài workspace. Không phải bản backup toàn hệ thống.
- Chưa thể khôi phục nếu tắt máy trước khi tạo checkpoint đầu tiên. Các lần ghi JSON dùng flush/fsync và thay file nguyên tử; không bảo đảm tuyệt đối khi mất điện/hỏng ổ đĩa. Không chạy hai Studio cùng sửa workspace; có khóa giữa các worker nhưng trình chỉnh sửa và chương trình ngoài vẫn có thể sửa file. Terminal vẫn không sandbox.
- Đã chạy 26 unit/integration tests (9 mới), dùng model giả lập và Git local, không dùng Ollama weights thật. Chưa kiểm thử Windows hoặc GitHub remote thật.


## V3.2 — Giao diện và đóng gói

- Thanh điều hướng trái, giao diện tối trung tính, màn hình nhiệm vụ tập trung vào hoạt động và yêu cầu. Nút **Quyền & test** mở cấu hình quyền và lệnh xác minh; Ctrl+Enter chạy nhiệm vụ. Lịch sử và checkpoint vẫn lưu ở thư mục cũ.
- `BUILD_WINDOWS.bat` tạo EXE dạng thư mục, gồm GUI và worker riêng. Xem [PACKAGING.md](PACKAGING.md). Không cần đóng gói lại model.
- Các tính năng V3.1 được giữ nguyên. Chưa có trình soạn thảo Monaco hoặc terminal sandbox.
