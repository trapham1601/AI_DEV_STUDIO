# V5.6.1 – Bounded Review / chống lặp đọc mã nguồn

## Nâng cấp
Tạm dừng tác vụ cũ bằng nút vuông cạnh ô gửi. Không xóa workspace hoặc checkpoint. Đóng Studio cũ, sao lưu `%LOCALAPPDATA%\AI Dev Studio`, giải nén bản này vào thư mục mới. Chạy `RUN_TESTS.bat` và `START_STUDIO.bat`; xác nhận thanh bên ghi V5.6.1. Chạy `BUILD_INSTALLER.bat` nếu cần cài đè.

## Thử yêu cầu
Chọn dự án đã clone. Nguồn Local, chế độ Tự động. Gửi: “Tôi muốn bạn cùng xem code toàn bộ dự án này và đưa ra 1 báo cáo xem xét tính khả quan và cần nâng cấp điều gì”. Đây là đánh giá chỉ đọc, không sửa file, không chạy terminal và không push GitHub kể cả khi Auto Push đang bật. Hãy tạo tác vụ mới, không tiếp tục checkpoint cũ của yêu cầu bị nhận nhầm thành build.

Luồng review tự chia file văn bản thành nhóm nhỏ, đọc mỗi đoạn một lần; model chỉ trả nhận xét. Tối đa 8 nhóm, mỗi nhóm khoảng 5200 ký tự; giới hạn mềm 8 phút giữa các lượt, watchdog worker 10 phút. Local model call timeout 120 giây cho review, 180 giây cho lời gọi thông thường của engine. Kết quả mỗi nhóm được lưu vào `jobs/<id>/review-progress.json` ngoài workspace. Nếu không hoàn thành, báo phạm vi thật, không tuyên bố đã đọc hết. Tệp nhị phân, tệp quá lớn, dòng quá dài, loại tệp chưa được nhận diện có thể bị bỏ qua. Báo cáo là đánh giá tĩnh, không xác nhận kiểm thử phần cứng. Không tự nghiên cứu web trong luồng review chuyên biệt; dùng yêu cầu nghiên cứu riêng nếu cần. Tác vụ build vẫn giữ quy trình cũ. Các vai trò chỉ đọc dừng khi lặp liên tiếp 3 yêu cầu đã đọc trong cùng stage. Timeout Ollama là timeout I/O, không cam kết GPU dừng ngay; watchdog kết thúc worker review, không tắt Ollama dùng chung.

Chưa kiểm thử GPU, Windows, GitHub thật hoặc cloud thật. Bộ cài phải build trên Windows.
