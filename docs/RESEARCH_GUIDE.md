# Research & Verification — V4.3.0

## Mục tiêu
Giữ nguyên bốn trọng số AI offline, dùng Gemma (architect) cho Researcher và DeepSeek (debugger) cho Evidence Auditor. Đây là hai vai trò bổ sung chạy tuần tự, không phải hai model mới hay dịch vụ AI cloud. Không cần API key AI. Khi bật Research: Researcher → Architect → Coder → Debugger → Tester → lệnh test do người dùng cấu hình → Evidence Auditor → Verifier. Nếu kết quả nghiên cứu thiếu tài liệu đọc được, hoặc Auditor không xác nhận bằng ID bằng chứng đã truy xuất, phiên không được đánh dấu hoàn tất. Điều này không chứng minh mọi phát biểu đều đúng; kiểm định AI vẫn có thể sai. Không tự động push nếu không đạt các điều kiện kiểm thử và review.

## Sử dụng
1. Cài đặt/nâng cấp như [PACKAGING.md](PACKAGING.md). Nếu chạy mã nguồn, chạy `INSTALL_OPTIONAL.bat` để cài psutil/pypdf/pywebview. Ollama và bốn model cũ được giữ nguyên.
2. Mở một workspace, nhấn Research dưới ô nhập cuộc trò chuyện. Bật quyền HTTPS công khai. Để trống hai danh sách nếu chỉ muốn nghiên cứu.
3. Giao yêu cầu cụ thể, ví dụ: "Kiểm tra phiên bản Python, Torch và Ultralytics. Tìm tài liệu chính thức tương ứng phiên bản, đối chiếu compatibility, xác minh nguyên nhân lỗi CPU-only. Dẫn ID nguồn, kiểm tra test và liệt kê phần chưa xác minh. Không sửa test để che lỗi."
4. Nếu có lệnh test thực tế, bật Terminal và điền argv JSON tại Quyền & test, ví dụ ["python", "-m", "pytest"]. Không có test thực tế, báo cáo chỉ là review chưa xác minh bằng thực thi.
5. Panel phải hiển thị trạng thái Research. Chọn Nguồn & kiểm chứng, chọn phiên và xem URL, thời gian UTC, SHA-256 của phản hồi gốc, trích đoạn lưu và ID trích dẫn. Có thể mở nguồn bằng trình duyệt. Báo cáo và checkpoint giữ nội dung bằng chứng đã thu thập. Hash là dấu vân tay phản hồi, không chứng nhận nguồn đúng hoặc chính thức. Bản này không lưu toàn bộ trang gốc; nguồn có thể thay đổi sau thời điểm đọc.
6. Với luật/tiêu chuẩn, ghi rõ quốc gia, cơ quan, phiên bản/ngày hiệu lực và điều khoản cần đối chiếu. Yêu cầu nguồn chính thức và nguồn độc lập nếu phù hợp. Kết quả chưa phải chứng nhận tuân thủ.
7. Tạo chuỗi lịch: chọn Research & Evidence Audit trong cửa sổ lịch. Danh sách quyền tải/cài hiện tại được sao chép vào lịch; mỗi bước có checkpoint và giới hạn riêng. Khi bước thất bại, chuỗi dừng. Lịch chỉ chạy khi Studio mở và máy đang thức.

## Nguồn
- Web search: DuckDuckGo HTML (best-effort; có thể bị chặn, thay đổi giao diện hoặc không có kết quả).
- GitHub public repository search: https://docs.github.com/en/rest/search/search — không cần token, có rate limit.
- Crossref metadata: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ — metadata/DOI, không bảo đảm toàn văn.
- PyPI release JSON: https://docs.pypi.org/api/json/ — tra phiên bản, yêu cầu Python/phụ thuộc, wheel và hash.
- Đọc URL công khai trực tiếp: HTML/text/JSON/XML và PDF có lớp chữ (12 trang đầu, không OCR; pypdf). Tối đa 8 MiB/phản hồi và 24 lần truy xuất bằng chứng/phiên; kết quả trùng được lưu cache. Không chạy JavaScript, không dùng cookie/login, không vượt paywall. Không phải trình duyệt tìm kiếm toàn diện. Khi không truy cập được nguồn, báo lỗi và ghi nhận chưa xác minh.

## Cài phụ thuộc và tải dữ liệu có kiểm soát
- Chỉ bật quyền Terminal nếu tin cậy workspace. Điền từng gói chính xác `name==version` vào Research; AI có thể đề xuất nhưng không tự thêm quyền. Không hỗ trợ URL package, phiên bản không ghim hoặc cài toàn hệ thống qua công cụ này.
- Tester đọc metadata PyPI, chỉ cài wheel không yanked trong `.venv`, ghim hash SHA-256 của wheel do registry công bố bằng pip `--require-hashes`; không tự tải phụ thuộc gián tiếp (`--no-deps`), không build source. Cần cho phép từng gói phụ thuộc và AI gọi cài riêng. Python bên ngoài vẫn cần cho dự án. Hash registry xác minh tính toàn vẹn chứ không chứng minh package an toàn. pip có thể gặp lỗi phiên bản hoặc thiếu wheel tương thích.
- Tệp: cấu hình mảng JSON, ví dụ `[{"url":"https://example.org/data.csv","path":"data/data.csv","sha256":"<64 ký tự hex do nhà phát hành cung cấp>"}]` (thay giá trị mẫu trước khi sử dụng). Phải có URL HTTPS, đích tương đối và SHA-256 khớp. Không ghi đè file khác; không tự mở hoặc thực thi; tối đa 32 MiB/tệp. Không dùng để tải trọng số hàng GB; tiếp tục dùng Ollama hoặc tải thủ công nguồn tin cậy.
- Research và Terminal đều phải được cấp quyền cho công cụ cài/tải. Nếu tắt Terminal, chỉ đọc/tìm nguồn và kiểm định. Sau khi crash giữa lệnh cài/tải, cần xác nhận chạy lại theo cơ chế checkpoint hiện có. Tệp có hash khớp sẽ không tải lại.

## An toàn và giới hạn
Chỉ GET public HTTPS, từ chối IP literal/private DNS, pin IP đã kiểm tra và xác thực TLS hostname, kiểm tra từng redirect, không có proxy/cookie/token. Query được giới hạn và lọc một số mẫu bí mật. Tuy nhiên AI có thể tự tạo truy vấn chứa dữ liệu riêng tư; không có DLP tuyệt đối, không dùng Research với dự án nhạy cảm. Nội dung trang là dữ liệu không đáng tin, có thể chứa prompt injection. Hai agent mới chỉ có quyền đọc file qua công cụ, nhưng terminal hiện hữu chạy với quyền tài khoản OS và **không phải sandbox**: chương trình/script có thể truy cập mạng, cài gói hoặc thay đổi dữ liệu ngoài giới hạn công cụ. Dùng máy ảo và tài khoản ít quyền với source chưa tin cậy. Không cam kết an toàn tuyệt đối, không cam kết tuân thủ pháp luật hay tất cả test đều đúng.

## Kiểm thử và nâng cấp
78 bài unittest trên Linux: 77 đạt, 1 skip riêng Windows. Tích hợp API mạng và mô hình AI dùng dữ liệu giả lập; chưa kiểm thử truy cập trực tuyến trên máy Windows, Ollama thật hoặc GitHub remote thật. GUI smoke test Linux đã mở các trang chính và đổi theme. Chưa có Setup.exe biên dịch sẵn. BUILD_INSTALLER.bat tạo bộ cài Windows, giữ AppId và thư mục dữ liệu cũ. Nhiệm vụ V4 Final cũ tiếp tục không Research; tạo nhiệm vụ mới nếu muốn bật Research, không sửa quyền checkpoint đang chạy. Sao lưu %LOCALAPPDATA%\AI Dev Studio trước khi nâng cấp.

## Full Access (mới)
Chọn Full Access dưới ô nhập sau khi mở workspace, xác nhận một lần và gửi nhiệm vụ. Bật terminal và Research tự động. Danh sách duyệt trước không bắt buộc; tester tự chọn phiên bản chính xác từ PyPI, tải wheel có hash và cài trong .venv. Phụ thuộc gián tiếp được AI xử lý qua từng lệnh, không có bảo đảm hoàn thành. Tải dữ liệu HTTPS công khai theo các định dạng dữ liệu/tài liệu/model cho phép, tối đa 32 MiB/tệp, không ghi đè và không tự thực thi. Có thể cung cấp SHA-256 từ nguồn đáng tin; nếu thiếu chỉ ghi hash thực tế, không coi là đã đối chiếu. Các giới hạn HTTPS, DNS, checkpoint, Git và vai trò vẫn áp dụng. Không phải sandbox OS, không tự nâng quyền. Git push chỉ bật riêng với test thành công. Chuyển mode Workspace nếu muốn danh sách duyệt trước.
