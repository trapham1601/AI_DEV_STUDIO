# AI Dev Studio V5.8 — Independent Agent Harness

## Mục tiêu và tiêu chuẩn
Codex là chuẩn tham chiếu chức năng, không phải engine bắt buộc. Local tiếp tục sử dụng Ollama và công cụ Python/Git của Studio; Cloud là tùy chọn. Không sao chép trọng số hoặc hứa năng lực tương đương 100%. Các tài liệu công khai đã đối chiếu:
- https://developers.openai.com/blog/codex-as-a-platform
- https://developers.openai.com/blog/mastering-codex-remote-for-engineering
- https://developers.openai.com/blog/run-long-horizon-tasks-with-codex
- https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex
- https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex

## Cách nâng cấp
1. Tạm dừng nhiệm vụ và đóng V5.7; sao lưu `%LOCALAPPDATA%\AI Dev Studio`, nhất là workspace chưa đồng bộ.
2. Giải nén V5.8 vào thư mục mới. Chạy RUN_TESTS.bat và START_STUDIO.bat. Sidebar phải hiển thị V5.8.0.
3. Thử trên repository nhỏ mới trước. Sau khi xác nhận, chạy BUILD_INSTALLER.bat. Không tải lại Ollama hoặc model đã có.
4. Các checkpoint cũ giữ quy trình cũ; chức năng adaptive chỉ áp dụng cho yêu cầu xây dựng mới từ giao diện. Không đổi quyền checkpoint giữa chừng.

## Chức năng mới
- Khi đang chạy, yêu cầu tiếp theo được lưu vào hàng đợi của đúng hội thoại và workspace. Có thể xóa yêu cầu hoặc chạy lại mục tạm giữ. Câu hỏi trạng thái vẫn xử lý ngay. Khi nhiệm vụ trước chưa xác minh, gặp lỗi hoặc bị dừng, hàng đợi được giữ lại. Sau khởi động lại không tự chạy yêu cầu cũ. Không phải steering làm đổi nhiệm vụ đang thực thi.
- Công cụ `update_plan` cho phép agent ghi kế hoạch có tối đa 12 mục, mỗi mục có tiêu chí nghiệm thu. Kế hoạch được lưu vào checkpoint/progress.json, hiển thị cạnh ô nhập và có thể được dùng để tìm `bước N` khi không tìm thấy trong hội thoại. Trạng thái plan do model đề xuất không phải bằng chứng đã hoàn thành.
- Bộ nhớ receipts lưu tối đa 160 kết quả công cụ rút gọn; truy xuất kết quả liên quan giữa các stage. Không phải semantic vector database hay context compaction hoàn chỉnh; bản gốc của file vẫn là nguồn sự thật.
- `AGENTS.md` / `AGENTS.override.md` ở root, một số hướng dẫn theo thư mục khi task có đường dẫn cụ thể; yêu cầu `$skill` đọc SKILL.md từ `.agents/skills/<skill>` hoặc `.codex/skills/<skill>`. Nội dung bị giới hạn độ dài, là dữ liệu tham khảo không có quyền tự nâng quyền hoặc chạy script. Không phải hệ thống plugin Codex hoàn chỉnh.
- Adaptive workflow: quyền Research không đồng nghĩa bắt buộc chạy Researcher/Auditor; khi nhiệm vụ có dấu hiệu yêu cầu nghiên cứu sẽ chạy giai đoạn đó. Nếu đã lấy bằng chứng Internet sẽ chạy Auditor. Nếu coder hoàn tất và có quyền/cấu hình test, bỏ lượt debugger đầu tiên, vẫn chạy tester, test thật và verifier; nếu test lỗi sẽ quay lại debugger trong ngân sách vòng sửa lỗi. Nhận diện nghiên cứu còn dựa trên từ khóa.
- Projects > Worktree mới: tạo nhánh mới từ HEAD đã commit bằng Git worktree; không sao chép thay đổi chưa commit. Nhánh dùng chung kho đối tượng và cấu hình remote, không phải sandbox bảo mật. Với worktree chưa có remote, Auto Push không tự đổi remote dùng chung; kết nối ở nguồn hoặc clone riêng. Chưa hỗ trợ nhiều task chạy song song trên các worktree.

## Nghiệm thu với model thật
Chạy `RUN_AGENT_BENCHMARK.bat` từ mã nguồn, khi đã cài Ollama và các model preset Balanced. Dùng `RUN_AGENT_BENCHMARK.bat --case bugfix` để thử nhanh một bài. Có thể dùng `--profile lite` hoặc `--model coder=...` để chọn cấu hình khác. Benchmark dùng worker thật, không gọi Cloud và không push GitHub. Nó tạo thư mục tạm riêng và chạy mã do model sinh ra bằng quyền tài khoản hiện tại (không sandbox OS). Chỉ chạy với model tin cậy.

Ba bài: sửa bug, sửa nhiều file, tạo chức năng mới. Ngoài kiểm tra report và exit code, benchmark chạy các assertion độc lập không được gửi cho agent, kiểm tra giữ nguyên test có sẵn, ghi thời gian, số lượt suy luận và kết quả. Không phải SWE-bench; chỉ là bước nghiệm thu nhỏ. Kết quả được in và lưu vào benchmark-report.json trong thư mục thử nghiệm. Nếu chạy quá thời gian sẽ báo lỗi. Chưa chạy benchmark suy luận thật trong môi trường phát triển vì không có Ollama/model/GPU của người dùng.

## Giới hạn
Xem CODEX_ACCEPTANCE.md để biết công năng còn thiếu. Các bài kiểm thử mới sử dụng model giả lập, nhưng có sửa file, chạy Python unittest, Git worktree và assertion độc lập thật. Chromium dùng cầu nối App dispatch; chưa chạy WebView2 Windows. Không cung cấp Setup.exe đã biên dịch. Không đảm bảo 100% khả năng suy luận, tốc độ hoặc chức năng của Codex.
