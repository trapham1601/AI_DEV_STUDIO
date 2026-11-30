# AI Dev Studio 5.5 — Connected Media Workspace

## Nâng cấp
Đóng bản cũ; sao lưu `%LOCALAPPDATA%\AI Dev Studio` (workspace, lịch, hội thoại, checkpoint). Giải nén bản 5.5, chạy `START_STUDIO.bat` để thử trước; đóng ứng dụng rồi chạy `BUILD_INSTALLER.bat`. Bộ cài được tạo trong `installer\AI_Dev_Studio_V5_Setup.exe`. Model Ollama đã cài vẫn dùng được. Mã nguồn và công cụ build, chưa phải EXE Windows biên dịch sẵn.

## 1. GitHub trong chat
- Chọn Auto (khuyến nghị). Gửi `lấy dữ liệu từ GitHub về`; nếu chưa có remote, Studio hỏi URL. Dán `https://github.com/owner/repo` (URL repository gốc, không phải URL file/branch).
- Worker chạy Git clone thực sự vào workspace mới, không ghi đè workspace hiện tại, không chạy mã vừa tải, không tải submodule/LFS tự động. Phản hồi gồm remote, commit SHA và file được lập chỉ mục. GitHub private cần tài khoản được cấp quyền; dùng GitHub CLI `gh auth login`, `gh auth status`, `gh auth setup-git` trên PC nếu cần.
- Sau khi clone, hỏi `Phân tích mã nguồn dự án` hoặc `Đọc file main.py`: Studio dùng tool list/read/search để cung cấp mã nguồn thực cho model, không phải dựa vào tri thức huấn luyện. Giới hạn 8 lượt đọc cho mỗi truy vấn; nếu không đủ bằng chứng, báo chưa hoàn thành. Lệnh `Hãy sửa lỗi trong mã nguồn dự án` dùng quy trình xây dựng và các quyền hiện hành. Chọn Xây dựng nếu câu tự động phân loại chưa đúng.
- Agent dùng công cụ chung của host để thao tác file. Không tự cung cấp token cho AI. Cloud Team đã bật và agent được gán cloud thì ngữ cảnh có thể gửi tới nhà cung cấp theo quyền đã xác nhận. Các quy tắc Auto Push V5.2 vẫn áp dụng.

## 2. Đăng nhập tài khoản AI
Trong AI Hub > Cloud: thẻ ChatGPT / Codex hoặc GitHub Copilot > Đăng nhập / liên kết > xác nhận. Phải cài CLI chính thức, native executable trên PATH của Windows trước (mở lại Studio sau khi thay PATH).
- Codex: https://developers.openai.com/codex/cli/ ; kiểm tra `codex login status`. Studio gọi `codex login` nếu cần, xác nhận đăng nhập ChatGPT, dùng CLI ở chế độ read-only với thư mục tạm để nhận đề xuất JSON. Studio thực thi công cụ theo quyền riêng của nó. Không lấy token hoặc mật khẩu. Quota tài khoản áp dụng. Không bảo đảm mọi gói đều được cấp quyền truy cập Codex.
- GitHub Copilot: https://docs.github.com/en/copilot/concepts/agents/about-copilot-cli ; đăng nhập chính thức qua `copilot login`. Liên kết CLI không đồng nghĩa với suy luận đã được kiểm chứng; lần gọi đầu tiên có thể gặp hạn mức hoặc thiếu quyền.
- Gán nguồn cho agent trong Agent & Research, bật Cloud Team. Khi mở phiên Studio mới có thể cần bấm liên kết lại; CLI giữ phiên đăng nhập theo chính sách riêng. Ngắt nguồn trong Studio không đăng xuất tài khoản khỏi CLI.
- Claude, Gemini, GPT API, DeepSeek, Mistral: cấu hình API nâng cao, vì không có đường tích hợp gói tài khoản cá nhân thích hợp đã xác minh cho ứng dụng này. ChatGPT Plus không tự cấp API key. Microsoft Copilot Windows vẫn dùng cầu nối có người duyệt. Không tự trích xuất cookie, mật khẩu hay token; không tự đồng bộ toàn bộ lịch sử dịch vụ. Không tự chuyển sang API trả phí khi local lỗi.

## 3. Media Studio (hình ảnh, âm thanh, video)
Studio gửi workflow tương ứng tới ComfyUI qua localhost, không dùng model văn bản để giả lập file media. Đây là adapter, không phải bộ trọng số media tích hợp sẵn.
1. Cài ComfyUI từ https://docs.comfy.org/installation/ và chạy máy chủ local, mặc định 8188.
2. Cài trọng số và node tương thích với GPU cho từng loại hình ảnh, âm thanh hoặc video. Chỉ cài từ nguồn tin cậy; kiểm tra giấy phép, bộ nhớ, dung lượng và yêu cầu phần cứng. Nếu muốn không mất API phí, tránh workflow sử dụng node cloud/API. Custom node có thể thực thi code, mạng, tính phí.
3. Chọn workflow hoạt động trong ComfyUI, có đầu vào text và node lưu output. Đặt text cần thay thế thành `{{PROMPT}}`; xuất Save (API Format), không phải JSON bố cục editor. Với ảnh, có mẫu `media_workflows/image_sd_template.json` để tham khảo; thay checkpoint bằng tên thực có sẵn và kiểm thử trong ComfyUI. Âm thanh/video cần graph riêng tùy model, không có graph phổ quát.
4. Vào AI Hub > Media, chọn loại, cổng, dán JSON hoặc chọn file và Đọc JSON. Lưu workflow sau khi kiểm tra. Muốn agent sử dụng asset trong dự án, tích “Cho agent lập trình tạo asset trong workspace” rồi lưu.
5. Trong Auto hoặc Xây dựng, gửi ví dụ `Tạo hình ảnh robot xanh`, `Tạo âm thanh thông báo`, `Tạo video giới thiệu 5 giây`. Tệp thực được tải về thư mục dữ liệu `media/<job>` và hiển thị đường dẫn. Với dự án xây dựng, agent coder/tester có thể gọi `generate_media` khi đã bật quyền, tệp nằm `assets/generated/<id>`.

Giới hạn: 8 tệp/lần gọi, 128 MiB/tệp, chờ tối đa 30 phút; khi dừng Studio, job đang chạy trong ComfyUI có thể tiếp tục, cần dừng bên đó nếu muốn. Kiểm tra header định dạng và SHA-256, chưa phải kiểm định chất lượng nội dung. Workflow cài đặt được không đồng nghĩa runtime đã sẵn sàng. Không tự tải hàng GB model. Ảnh/audio/video có thể tốn VRAM/RAM, đặc biệt video. Chưa hỗ trợ hiểu hình/âm thanh/video đầu vào thông qua adapter này.

## 4. Kiểm thử và giới hạn
157 bài Python đạt, 1 Windows-only bỏ qua; Chromium kiểm tra bố cục/checkbox, đăng nhập CLI giả lập, cấu hình media, responsive. Clone Git thực trên repository fixture cục bộ (không phải repository của bạn); read tool thực, model giả lập; HTTP thực tới máy chủ mô phỏng ComfyUI, header fixture chứ không phải media AI thực. Chưa thử WebView2/installer Windows, suy luận Ollama/Codex/Copilot thật hoặc GPU/ComfyUI thật. Không đảm bảo chất lượng/tốc độ ngang Codex cloud; các model local nhỏ vẫn có giới hạn. Terminal chưa sandbox cấp hệ điều hành. Chỉ dùng nguồn tin cậy, không chạy dự án lạ bằng Full Access.
