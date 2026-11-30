# AI Dev Studio 5.6 — Unified AI & Local Creative

## Nâng cấp
Đóng Studio, sao lưu `%LOCALAPPDATA%\AI Dev Studio`, giải nén vào thư mục mới. Chạy `RUN_TESTS.bat`, `START_STUDIO.bat`, sau đó `BUILD_INSTALLER.bat`. Bộ cài `installer\AI_Dev_Studio_V5_Setup.exe` giữ AppId và dữ liệu ứng dụng cũ. Khóa API chỉ giữ trong phiên; cần kết nối lại khi khởi động lại nếu nhà cung cấp dùng khóa API. Codex/Copilot sử dụng phiên CLI chính thức.

## Một nguồn AI chung cho chat và agent
AI Hub → Cloud: thiết lập mỗi provider một lần, đồng ý dữ liệu/phí, lưu. Form chỉ xuất hiện khi bấm Thiết lập API và tự đóng sau khi lưu thành công. Nút ngắt kết nối nằm ngay trên card. Nhập lịch sử tài khoản vẫn có nhưng nằm trong mục thu gọn. API Cloud cũ không còn hiển thị; endpoint cũ được giữ để tương thích.

Ô chọn nguồn dưới chat:
- **Local**: suy luận Ollama, không sử dụng các provider cloud đã kết nối. Media là local. Research và GitHub vẫn dùng Internet nếu được yêu cầu hoặc cấp quyền.
- **Hybrid · AI Team**: dùng các gán nguồn trong Agent & Research khi Cloud Team bật; agent không gán cloud vẫn local. Hỏi đáp thường dùng nguồn của vai trò được chọn.
- **Tên provider**: hỏi đáp trực tiếp bằng kết nối chung, không cần cấu hình Cloud API thứ hai. Trong Xây dựng, provider này được dùng cho các vai trò của workflow, cần bật Cloud Team. Điều này có thể tiêu tốn nhiều lượt; dùng Hybrid nếu chỉ muốn một số agent cloud. Truy vấn repository qua cloud cũng cần bật Cloud Team. Provider thủ công Copilot Windows cần phản hồi thủ công như trước.
- Checkbox gửi lịch sử áp dụng cho hỏi đáp cloud trực tiếp; dự án gửi ngữ cảnh cần thiết theo quyền đã cấp. Không tự động chuyển sang nguồn trả phí khi local lỗi. Trạng thái kết nối API là cấu hình đã lưu trong phiên, không xác minh số dư/quota hoặc khả năng suy luận thật cho đến khi gọi thành công.

## Tạo media trực tiếp trong chat Local
Không cần cài hay mở ComfyUI, không cần port, không cần workflow JSON. Tab Media riêng đã bỏ. Các trạng thái và tùy chọn tải nằm cuối AI Hub → Models. Nút mở thư mục kết quả nằm tại đó.

Ví dụ:
- `Tạo hình ảnh robot xanh trong phòng thí nghiệm` → Stable Diffusion 1.5, PNG 512×512.
- `Tạo âm thanh tiếng chuông điện tử` → AudioLDM, WAV khoảng 5 giây (không phải model TTS chuyên dụng).
- `Tạo video robot di chuyển` → ModelScope text-to-video 1.7B, MP4 256×256, 16 frame ở 8 FPS (khoảng 2 giây, không âm thanh).

Các câu lệnh tạo media trực tiếp được nhận diện trước khi gọi LLM kể cả ở chế độ Trao đổi. Với yêu cầu xây dựng dự án, coder/tester có tool `generate_media` tạo file trong `assets/generated/`, sau đó nhận đường dẫn để đưa vào code. Agent phải thực sự gọi tool; không bảo đảm model văn bản nhỏ hiểu mọi cách diễn đạt. Chế độ chỉ đọc không được phép sửa dự án/tạo asset trong workspace. Đối với hội thoại media riêng, kết quả có đường dẫn và trình xem/phát ngay trong tin nhắn, phục vụ qua localhost có token. Không đưa ảnh sinh ra vào GitHub tự động nếu không thuộc workflow được cấp quyền.

### Cài runtime và trọng số
Mặc định tự tải khi cần theo yêu cầu người dùng; có thể tắt trong Models. Không cài đặt toàn bộ các model ngay lúc mở app. Lần đầu cần Internet và ít nhất 15 GiB trống để cài runtime, 20 GiB trước khi tải model. Thực tế tổng dung lượng có thể lớn hơn. Runtime cần Python 3.11 hoặc 3.12 x64; nếu máy chỉ có Python 3.14, chạy `INSTALL_MEDIA_RUNTIME.bat` một lần (WinGet cài Python 3.12 riêng, không gỡ Python 3.14) và mở lại app. Không cần cài ComfyUI hay ứng dụng tạo media khác. Studio tạo venv riêng, tự cài thư viện PyTorch/Diffusers và tải weights safetensors theo danh mục cố định. Nếu có NVIDIA trên Windows, chọn CUDA 12.4 wheel; driver phải hỗ trợ CUDA tương ứng. Nếu không có NVIDIA hoặc chọn CPU, dùng CPU wheel; tạo video trên CPU có thể rất chậm hoặc thiếu RAM. Nếu thay đổi phần cứng sau khi đã cài runtime cần cài lại runtime phù hợp. Không dùng `trust_remote_code` hay model cloud.

Cache nằm tại `%LOCALAPPDATA%\AI Dev Studio\media-weights`, runtime ở `media-runtime`, file hội thoại ở `media`. Lần sau thử dùng cache offline trước; chỉ tải bổ sung nếu cần và nếu cho phép tải. Dùng model một lượt, cố gắng giải phóng trọng số Ollama trước khi chạy GPU media. Cache được đánh dấu sau khi tạo được file thực; không phải chứng nhận model luôn sẵn sàng. Tác vụ lần đầu có thể mất nhiều thời gian. Giới hạn dự kiến 2 giờ cho mỗi tiến trình media; xem Nhật ký, dừng tác vụ khi cần.

Model chính thức (kiểm tra giấy phép trước khi sử dụng, đặc biệt thương mại):
- https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5
- https://huggingface.co/cvssp/audioldm-s-full-v2
- https://huggingface.co/ali-vilab/text-to-video-ms-1.7b

## Kiểm thử và giới hạn
Đã kiểm tra logic điều phối, cấu hình, HTTP phục vụ media có token/Range và UI Chromium. Các model media thật và API cloud thật chưa được chạy; chưa build bộ cài Windows thực tế. Gói không nhúng trọng số hàng GB. Đây là phiên bản adapter media trực tiếp, không hỗ trợ mọi kiểu model media tùy ý, chỉnh ảnh/video tham chiếu, video dài, nhạc dài hoặc TTS. Giao diện có thể dùng trên Windows sau khi build, nhưng hiệu năng thật phụ thuộc GPU/VRAM/driver. Chưa hỗ trợ phát sinh media qua companion từ xa.
