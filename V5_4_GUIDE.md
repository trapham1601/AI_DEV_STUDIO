# AI Dev Studio 5.4 — AI Hub & Mobile Command

## Desktop

Tạm dừng tác vụ, đóng V5.3 và sao lưu `%LOCALAPPDATA%\AI Dev Studio`. Giải nén V5.4 vào thư mục mới. Chạy `START_STUDIO.bat` để kiểm tra, sau đó đóng ứng dụng và chạy `BUILD_INSTALLER.bat`. Bộ cài `installer\AI_Dev_Studio_V5_Setup.exe` có phiên bản 5.4.0. Không phải tải lại model Ollama. Cần WebView2 Runtime, Python cho bước build và Inno Setup. Không mở hai phiên Studio cùng lúc.

## AI Hub

Sidebar AI Hub tập trung Model, Agent & Research, Cloud. Mục Agent & Research có hai thông số:

- Vòng sửa lỗi (1–5): số chu kỳ lập trình, gỡ lỗi, kiểm thử, đánh giá. Chỉ chạy vòng tiếp khi chưa đạt.
- Giới hạn lượt AI (10–300): tổng lượt suy luận và thử lại trong một nhiệm vụ, không phải số token. Giữ checkpoint khi chạm giới hạn. Cloud có hạn mức riêng.

Máy RAM 16 GB có thể thử 2–3 vòng, 80–120 lượt cho nhiệm vụ vừa; tăng nếu cần. Không có cam kết thời gian hay độ chính xác. Engine tái sử dụng inventory trong giai đoạn và giảm yêu cầu unload thừa trong chế độ Ollama quản lý một model. Khi dự án mới vẫn trống hoặc công cụ chưa thực hiện được, agent không được công nhận hoàn thành chỉ vì tự tuyên bố đã làm xong. Thử lại trong ngân sách, giữ báo cáo thật và checkpoint. Không bỏ chính sách an toàn của nhà cung cấp, không giả vờ thực thi, không vượt giới hạn máy hoặc quyền OS.

Hệ thống kho kiến thức khi rảnh và cập nhật danh mục model từ V5.3 được giữ lại; đây là cập nhật tài liệu và bộ nhớ, không phải fine-tuning trọng số. Chuyển model hoặc provider cho từng vai trò trong Agent & Research.

## Cloud Team

Cloud Team mặc định tắt. Bật ở AI Hub > Cloud, đồng ý gửi ngữ cảnh dự án ra nhà cung cấp và chấp nhận chi phí có thể phát sinh. Kết nối riêng OpenAI, Anthropic, Gemini, DeepSeek, Mistral bằng khóa API và model ID hợp lệ của nhà cung cấp. Sau đó gán provider cho từng vai trò trong Agent & Research. Không gán thì dùng Ollama; không tự chuyển local sang cloud khi lỗi. Hạn mức lượt gọi riêng (1–50) và token đầu ra (128–8192) theo provider. Khóa API chỉ giữ trong phiên chạy; kết nối lại khi mở Studio. Checkpoint cloud cần kết nối lại đúng cấu hình. Không đồng bộ lịch sử tài khoản nhà cung cấp tự động.

GitHub Copilot CLI: tùy chọn thử nghiệm; cài CLI chính thức, đăng nhập bằng `copilot login` hoặc cơ chế đăng nhập chính thức của phiên bản CLI, chọn model được cấp quyền và kết nối trong Cloud. Adapter yêu cầu CLI trả về văn bản có cấu trúc, không cấp công cụ thực thi cho CLI. Nếu phiên bản CLI không tương thích, báo lỗi thay vì mở rộng quyền. Microsoft Copilot Windows dành cho người dùng cá nhân là sản phẩm khác; chỉ giữ launcher, chưa có tích hợp suy luận trực tiếp qua tài khoản đó. API và CLI thật chưa được chạy trong môi trường kiểm thử này; thuê bao chat không mặc nhiên bao gồm API.

## Mobile Command

1. Cài Tailscale trên PC và điện thoại, cùng tailnet riêng. Giữ PC thức và Studio đang mở.
2. Trong Studio > Giám sát từ xa, bật Companion, chạy lệnh `tailscale serve --bg http://127.0.0.1:<port>` mà Studio tạo. Dùng URL HTTPS *.ts.net do Tailscale cấp. Không dùng Funnel hay port forwarding.
3. Bật quyền gửi yêu cầu và xem trước hội thoại, lưu quyền. Chỉ cấp thêm quyền terminal nếu tin cậy điện thoại; terminal không có sandbox OS.
4. Mở Companion bằng trình duyệt hoặc ứng dụng Android riêng, nhập URL HTTPS và mã ghép nối của phiên. Chọn trao đổi/xây dựng hoặc dự án hiện có và gửi yêu cầu. Tắt Companion sẽ thu hồi mã.
5. Lệnh điện thoại không tự bật Research, cloud hoặc Auto Push; quyền gửi nhiệm vụ là riêng. Kiểm tra tiến trình, câu trả lời gần đây và tạm dừng qua checkpoint. Máy chỉ nhận nhiệm vụ khi engine có thể tiếp nhận, không phải điều khiển desktop tùy ý.

## Build APK

Mã nguồn Android riêng trong `android-companion`. Android Studio, Android SDK 35, JDK 17, Gradle 8.9. Mở thư mục `android-companion` trong Android Studio, đồng bộ Gradle và chọn Build APK(s). APK debug tại `android-companion/app/build/outputs/apk/debug/app-debug.apk`. Hoặc cấu hình JAVA_HOME, ANDROID_HOME và Gradle 8.9 trong PATH rồi chạy `BUILD_ANDROID.bat`: đầu ra `android-output\Dev_Studio_Companion_V5_4.apk`. APK debug để thử trên thiết bị của chính bạn; bản phát hành công khai cần ký riêng. APK không chứa model; kết nối engine trên PC qua HTTPS. Chưa biên dịch/chạy Android do thiếu SDK và không truy cập được kho tải công cụ tại môi trường này.

## Kiểm thử và giới hạn

142 bài Python: 141 đạt, 1 bỏ qua vì dành riêng Windows. Chromium kiểm thử giao diện qua bridge; HTTP Companion thực tế với xác thực, engine giả lập. Cloud API/CLI và local model dùng giả lập. Chưa chạy Windows native/installer, APK, model thật, provider thật, Tailscale thật. Chưa có benchmark tốc độ trên RTX 3060. Tham khảo TEST_RESULTS.txt và UI_TEST_RESULTS.txt.
