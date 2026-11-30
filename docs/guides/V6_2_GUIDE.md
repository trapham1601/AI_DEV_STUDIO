# V6.2 — Evidence-first Build & Test

Chọn đúng workspace, chế độ Tự động hoặc Xây dựng, cấp Workspace + Terminal hoặc Full Access đã xác nhận. Gửi câu “tự thử nghiệm build và test mã nguồn này” hoặc:
- `/verify`: build + test
- `/build`: build
- `/test`: test
- `/verify status`: đọc biên nhận gần nhất, không gọi AI.
- `/verify retry`: chạy lại chế độ kiểm chứng trước đó với quyền và cấu hình hiện tại. Không tự replay lệnh bị gián đoạn.

F1 hoặc `/help` mở hướng dẫn. Terminal hiển thị output thật; report.json lưu từng lệnh, thư mục, exit code, trạng thái, output cuối. Worker kiểm chứng không gọi AI, không tự sửa source, cài thư viện, nạp firmware hay push. Script của dự án có thể sinh/sửa file hoặc gây tác dụng phụ; chỉ chạy project tin cậy. Đây chưa phải sandbox OS.

Inference local V6.2 dùng streaming NDJSON thay vì chờ một HTTP response hoàn chỉnh. UI nhận heartbeat theo lượt model; profile Lite/Balanced/Power có tổng timeout lần lượt 240/420/900 giây, idle timeout 45/60/90 giây và một lần retry giảm ngân sách output. Đây là ngân sách phục hồi, không phải cam kết model sẽ hoàn thành. Nếu model vẫn timeout, job giữ checkpoint, báo `incomplete` và không được push.

Báo cáo thực thi không được nối tiếp bằng chat. Khi report.json còn tồn tại và đúng workspace, host phục hồi biên nhận gốc; bản văn bản cũ lưu trong legacy_receipt_text để đối chiếu. Không sửa lịch sử không có biên nhận. Summary model của luồng xây dựng chuyển vào Nhật ký với nhãn UNVERIFIED MODEL SUMMARY. Nhận định tĩnh vẫn do model tạo và có thể sai.

Phát hiện npm scripts, Cargo, Go, .NET solution, PlatformIO, unittest/pytest theo cấu hình thực tế. Python compile() tĩnh được báo riêng, không thay thế build ứng dụng hoặc test. Arduino CLI chỉ dùng default_profile trong sketch.yaml hoặc PlatformIO đã cấu hình; nếu chưa xác định board/FQBN thì báo rõ, không tự đoán. Lệnh test JSON do người dùng cấu hình được chạy trên root. Exit 0 chỉ xác nhận lệnh đã chạy thành công, không xác minh logic hoặc phần cứng. Giới hạn 24 thư mục cấu hình, 10 phút mỗi lượt, 180 giây mỗi lệnh. Chưa hỗ trợ đầy đủ mọi framework.

Đóng app cũ, sao lưu `%LOCALAPPDATA%\AI Dev Studio`, giải nén vào thư mục mới, chạy START_STUDIO.bat, kiểm tra V6.2. Không cần tải lại model. Benchmark `RUN_AGENT_BENCHMARK.bat` mới là phép thử gọi model thật; bộ unit/integration không thay thế nó. Chưa có tuyên bố tương đương Codex 100%; hãy xem receipt, log Ollama và benchmark của đúng máy trước khi kết luận.
