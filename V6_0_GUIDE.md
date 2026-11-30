# V6.0 — Persistent Goals & Source Retrieval

Chuẩn tham chiếu: [Using Goals in Codex](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex) và [Codex Prompting Guide](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide). Không sử dụng Codex CLI làm engine bắt buộc.

## Goal dài hạn (thử nghiệm)

1. Mở workspace hiện có bộ kiểm thử. Chọn **Local**, bật quyền Terminal, chọn Workspace hoặc Full Access, **tắt Auto Push**.
2. Gõ `/goal Sửa lỗi kết nối ESP8266 và vượt qua các bài kiểm thử hiện có`. Nếu phần mềm không nhận diện lệnh test, cấu hình lệnh kiểm thử trong ô nâng cao trước khi tạo Goal. Không có test phù hợp thì cần tạo test riêng trước.
3. Hệ thống lưu mục tiêu theo hội thoại. Khi rảnh, chạy từng lượt tối đa 3 lượt trong tổng ngân sách AI đã thiết lập (10–300). Nếu lượt đầu có tiến triển nhưng chưa đạt, tiếp tục từ mã nguồn hiện tại. Không có tiến triển, thay đổi workspace bên ngoài, thiếu bằng chứng hoặc hết ngân sách thì dừng. Không tự đổi model, bật cloud, hoặc push trong Goal.
4. `/goal` xem trạng thái; `/goal pause` dừng *lượt tiếp theo*, không ngắt lệnh đang chạy; nút Stop tạm dừng worker tại checkpoint. `/goal resume` tiếp tục Goal đã pause giữa các lượt. Nếu worker bị gián đoạn, mở checkpoint tương ứng và xác nhận phục hồi theo cơ chế cũ; không tự replay. `/goal clear` xóa mục tiêu khi rảnh, giữ file và checkpoint. Nếu cần đổi tiêu chí, tạo Goal mới sau khi clear.
5. Goal được đánh dấu completed khi worker báo verified, bài test chính thức có exit code 0, đúng command và đúng cây file trước/sau test, có thay đổi so với baseline, và các tệp kiểm thử/cấu hình gốc được nhận diện vẫn giữ hash. Đây là **đạt tiêu chí kiểm thử đã chọn**, không phải bằng chứng hoàn thành mọi yêu cầu tự nhiên. Test thiếu coverage, test chạy nhưng không kiểm tra đúng chức năng hoặc mã nguồn cố tình lách test vẫn có thể cho kết quả sai; cần kiểm định độc lập.
6. Không tự khởi động lại Goal khi ứng dụng restart. Chỉ tự chạy khi đang mở ứng dụng, hội thoại hiện tại đúng workspace, không có worker hay yêu cầu chờ. Phiên bản này không chạy Goal cloud và không cho steering thay đổi hợp đồng kiểm thử. Kế hoạch hiện có vẫn là ước tính của agent.

## Source retrieval

Công cụ `search_context` có mặt trong protocol agent thích ứng: truy vấn từ khóa/tên symbol, trả đoạn code có file, dòng và SHA theo snapshot. Cache invalidated khi checkpoint ghi nhận thay đổi; giới hạn tối đa 500 file text và 8 MB I/O mới mỗi truy vấn, từng file tối đa 256 KB. Tìm theo từ khóa/tên hàm và tách CamelCase, không dùng embedding, không gửi dữ liệu ra ngoài. File nhạy cảm đã loại theo chính sách hiện có; nội dung file là dữ liệu không đáng tin, không phải chỉ dẫn. Kết quả có cờ partial; cần đọc dòng chính xác trước khi sửa. Cache không thay thế xác minh checkpoint khi có chỉnh sửa ngoài engine.

## Giới hạn

Không có sandbox hệ điều hành; quyền terminal vẫn thực thi với quyền tài khoản hiện hành. Chưa có worker ghi code song song, PTY đầy đủ, tự hợp nhất worktree, MCP tự động/HTTP/OAuth, context compaction bằng model, huấn luyện trọng số, Windows native verification, hay benchmark thực tế ngang Codex. Không thể cam kết 100% suy luận của Codex với model local hiện tại. Chỉ công nhận công năng bằng bằng chứng nghiệm thu phù hợp. Không cần tải lại model để nâng cấp.
