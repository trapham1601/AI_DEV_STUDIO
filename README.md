# V6.2 — Evidence-first Build & Test

Worker build/test độc lập với model; biên nhận không nối bằng chat; /verify, /build, /test, /verify status, /verify retry. Xem [V6_2_GUIDE.md](V6_2_GUIDE.md).

## Bản mã nguồn mở hiện tại

Bản này ưu tiên bằng chứng thực thi thay vì số lượng unit test hoặc lời khẳng định của model. Local Ollama dùng NDJSON streaming, heartbeat, idle timeout và tổng timeout theo profile; timeout giữ checkpoint và không được biến thành `verified`. Worker chỉ công nhận thành công khi lệnh test thật trả exit `0`, có test thực sự được chạy, và snapshot cây mã nguồn cuối khớp receipt. Tóm tắt của model trong workflow xây dựng chỉ được ghi vào Nhật ký, không được đưa vào chat như kết quả đã xác minh.

Chạy bộ kiểm thử mở nguồn bằng môi trường riêng:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -X utf8 -m unittest -v
```

Benchmark model thật là một bước riêng, cần Ollama và model local đã cài. Nó chạy repository tạm, bảo vệ test gốc và kiểm tra thêm assertion độc lập; thiếu Ollama/model sẽ là blocker, không phải PASS:

```powershell
.\RUN_AGENT_BENCHMARK.bat --case bugfix --timeout 900
```

Giấy phép: [MIT](LICENSE). Tiêu chí đóng góp: [CONTRIBUTING.md](CONTRIBUTING.md). CI trên GitHub chỉ chạy deterministic/host integration suite; không giả vờ có GPU hoặc model local trong runner.

# V6.1 — Integrated Help & Selectable Chat

Mục Hướng dẫn (F1, `/help`), tìm kiếm không dấu, chèn ví dụ vào chat, chọn và sao chép văn bản, code, từng tin nhắn và toàn hội thoại. Xem [V6_1_GUIDE.md](V6_1_GUIDE.md). Giữ nguyên engine V6.0.

# V6.0 — Persistent Goals & Source Retrieval

Xem [V6_0_GUIDE.md](V6_0_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md). Goal cục bộ theo hội thoại, tiếp tục có kiểm soát và biên nhận kiểm thử theo cây mã nguồn; tìm mã nguồn theo từ khóa. Chưa đạt toàn bộ công năng Codex.

# V5.9 — Steering & Independent Tools

Xem [V5_9_GUIDE.md](V5_9_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md). Điều chỉnh nhiệm vụ tại checkpoint, subagent review local có giới hạn, review/hoàn tác từng hunk và MCP STDIO có xác nhận. Đây chưa phải bản tương đương Codex.

# V5.8 — Independent Agent Harness

Đọc [V5_8_GUIDE.md](V5_8_GUIDE.md) và [CODEX_ACCEPTANCE.md](CODEX_ACCEPTANCE.md) cho chức năng mới, cách nghiệm thu và giới hạn. V5.8 có hàng đợi bền vững, kế hoạch có cấu trúc, tool receipts, hướng dẫn dự án/skills, worktree và benchmark Ollama. Phần bên dưới là nội dung kế thừa của các bản trước.

# V5.6.3 – Verified Git Sync

Xem [hướng dẫn bản sửa Auto Push](V5_6_3_GUIDE.md).

# V5.6.2 — Context-aware execution

Xem [V5_6_2_GUIDE.md](V5_6_2_GUIDE.md) cho lỗi định tuyến triển khai nối tiếp và kết quả kiểm thử mới.

# V5.6 — Unified AI & Local Creative

**Hướng dẫn hiện hành:** [V5_6_GUIDE.md](V5_6_GUIDE.md). Các hướng dẫn V5.5 về Media/ComfyUI và Cloud API riêng bên dưới đã được thay thế.

# AI DEV STUDIO V5.5 — Connected Media Workspace

**Bản mới:** [Hướng dẫn V5.5](V5_5_GUIDE.md). Đọc mục đăng nhập tài khoản, GitHub trong chat, Media Studio và giới hạn trước khi sử dụng. Các phần dưới đây là tài liệu kế thừa.

# AI Dev Studio V5.4.1 — Copilot Windows Handoff

**Tài liệu hiện hành:** [V5_4_GUIDE.md](V5_4_GUIDE.md). Phiên bản 5.4.1 dùng WebView2; [hướng dẫn Copilot Windows](COPILOT_WINDOWS.md). Bản 5.4 dùng WebView2; AI Hub, Android Companion (mã nguồn), Cloud Team và tối ưu workflow. Windows: START_STUDIO.bat, BUILD_INSTALLER.bat. Android: BUILD_ANDROID.bat hoặc Android Studio. Nội dung phía dưới là tài liệu các phiên bản cũ; ưu tiên hướng dẫn V5.4 khi có khác biệt.

---

# AI Dev Studio V5.3 — Connected Workspace

**Nâng cấp V5.3:** đọc [V5_3_GUIDE.md](V5_3_GUIDE.md) trước. Desktop WebView2, dialog nội bộ, Companion PWA, kho kiến thức khi rảnh, Agent Lab và Cloud API tùy chọn. Các mục V5.2 dưới đây là tài liệu tính năng kế thừa.

Bản V5 thay toàn bộ lớp giao diện Tkinter bằng HTML/CSS/JavaScript cục bộ, chạy trong cửa sổ Microsoft Edge App Mode trên Windows. Engine Python, Ollama local, các công cụ Research, Git, checkpoint và automation được kế thừa từ V4.3. Không dùng CDN, API AI cloud hoặc tài khoản AI trả phí. Máy cần Internet để tải model, tìm nguồn, cài dependency và GitHub.

## Cài đặt và nâng cấp

1. Tạm dừng các công việc V4.3 và thoát hẳn ứng dụng; sao lưu `%LOCALAPPDATA%\AI Dev Studio` trước khi nâng cấp.
2. Giải nén ZIP vào thư mục mới. Cài Python (khuyến nghị x64 3.12/3.13), Ollama, Git, GitHub CLI và Inno Setup 6 nếu chưa có. Windows 10/11 cần Microsoft Edge hoặc trình duyệt Chromium tương thích. Không phải tải lại các model đã có.
3. Chạy `INSTALL_OPTIONAL.bat` nếu chưa có Pillow, psutil và pypdf (cần cho các bài kiểm thử cũ, Device và PDF).
4. Chạy `START_STUDIO.bat` để kiểm tra giao diện từ mã nguồn. V5 có một cửa sổ riêng do Edge App Mode hiển thị; nếu không tìm thấy Edge sẽ mở trình duyệt mặc định. Khi dùng trình duyệt mặc định, nhấn biểu tượng nguồn ở góc dưới sidebar để thoát dịch vụ.
5. Chạy `BUILD_INSTALLER.bat`. Khi thấy `INSTALLER READY`, mở `installer\AI_Dev_Studio_V5_Setup.exe` và cài đè ứng dụng cũ. Không chạy nhiều phiên V4/V5 đồng thời.

## Dùng từ ý tưởng, không cần dự án có sẵn

- **Trao đổi:** chọn chế độ Trao đổi ở dưới ô chat. Chọn model muốn trò chuyện trong nút Sliders (tùy chọn nâng cao). Chỉ cần một model đã tải; không cần workspace. Lịch sử được lưu cục bộ và 4 tin nhắn gần nhất đã rút gọn (trong giới hạn context model) được gửi lại ở lượt tiếp theo.
- **Xây dựng:** chọn chế độ Xây dựng, nhập ý tưởng đủ rõ, chọn Workspace hoặc Full Access và gửi. Nếu chưa có workspace, V5 tự tạo thư mục mới dưới AppData và chuyển yêu cầu qua 4 model theo các vai trò. Không cần tự viết file trước. Các phần gần đây của hội thoại sẽ được đưa vào nhiệm vụ để yêu cầu như “làm đi” có thêm ngữ cảnh.
- **Nghiên cứu:** dùng card Nghiên cứu kỹ thuật hoặc nút Research; card chọn chế độ chỉ đọc và tạo workspace quản lý bằng chứng nếu cần. Trao đổi thuần túy không gọi Research. Khi bật Research, Researcher và Evidence Auditor tham gia quy trình.
- **Dự án có sẵn:** trang Dự án có Tạo dự án mới, Nhập thư mục hoặc Clone URL HTTPS GitHub. Mã nguồn gốc không bị sửa khi import. Với repo nguồn có thay đổi chưa commit, hãy commit/stash trước khi import. Các dự án nhập được hiển thị riêng.
- **Mã nguồn:** trang Dự án → Mã nguồn → Kiểm tra để xem cây tệp, mở và chỉnh sửa tệp UTF-8 tối đa 100 KB. Không sửa tệp trong lúc worker đang chạy. Thay đổi thủ công có thể làm checkpoint cũ không còn khớp.

## Các vùng giao diện

- Chat: bong bóng người dùng ở phải, AI ở trái; nhãn agent, thời gian, code block và copy. Chỉ event `chat_summary` và trạng thái báo cáo được đưa vào chat; dữ liệu demo trong ảnh xem trước không được lưu vào ứng dụng.
- Terminal: nút terminal trên thanh tiêu đề mở dock độc lập. Lệnh chạy theo argv JSON, ví dụ `["python", "--version"]`. Có streaming output theo chunk, mã thoát. Đây là console thực thi lệnh, không phải terminal shell tương tác hoàn chỉnh (stdin không hỗ trợ nhập tương tác).
- Nhật ký: lỗi parser, kết quả tool và trạng thái kỹ thuật. Lỗi JSON không còn được in như lời trả lời của AI.
- Git / Diff: kết quả review Git và danh sách tệp thay đổi. Kiểm thử: lệnh bắt buộc/kết quả; Nguồn: URL, ID, trích đoạn bằng chứng.
- Panel phải: trạng thái model, GitHub, lịch, tệp, bằng chứng, thiết bị. Ẩn/mở bằng icon panel. Sidebar có icon thiết bị, lịch sử và thông báo.
- Cài đặt: 8 theme thiết kế mới, màu nhấn, bo góc, blur nội dung, tiếng Việt/Anh/Nhật, Auto cho ngôn ngữ phản hồi model, CPU-only, số vòng sửa và lượt gọi. UI chính được bản địa hóa; thông báo/lỗi backend cũ có thể vẫn là tiếng Việt hoặc raw English. Code/terminal giữ nguyên. Blur là CSS `backdrop-filter` trong app, không xuyên qua desktop Windows.

## Model và quyền

Trang Model & Agent: chọn Lite/Balanced/Power rồi Kiểm tra hoặc Tải model còn thiếu. Tiến độ hiển thị theo từng blob do Ollama trả về, không phải tiến độ toàn bộ trọng số tổng hợp. Trạng thái được kiểm tra từ local Ollama; nếu dịch vụ không chạy, vào trang Models và bấm kiểm tra. Cấu hình Lite hạn chế khi code phức tạp. Không chọn model cloud. Các agent thực thi tuần tự để giảm RAM.

- Chỉ đọc: không sửa mã nguồn, chạy lệnh hoặc cài phụ thuộc. Research công khai có thể bật riêng.
- Workspace: sửa file; terminal và Research tùy chọn; các allowlist nằm trong Sliders → Workspace Package/URL allowlist.
- Full Access: xác nhận trong phiên, bật terminal và Research; công cụ cài/tải không yêu cầu duyệt từng gói/URL nhưng vẫn kiểm tra chính sách an toàn. Agent tester thực thi lệnh, agent architect/researcher/auditor/verifier chỉ đọc. Không cần chạy Administrator. Auto Push là quyền riêng; V5.1 tự chuẩn bị remote và kiểm thử. Không phải OS sandbox: chương trình được chạy có thể truy cập ngoài workspace. Không cấp quyền này cho mã nguồn, gói hoặc tài liệu không đáng tin; dùng máy ảo khi thử nghiệm.

V5 yêu cầu model trả theo JSON Schema, giới hạn phép gọi theo vai trò, kiểm tra các trường bắt buộc; alias `add`/`create` có đủ `path` và `content` được chuẩn hóa thành `write`. Lỗi phản hồi được ghi vào nhật ký và thử lại trong giới hạn bước, không giả vờ tạo file. Không bảo đảm mọi model nhỏ đều tuân thủ hoặc mọi phản hồi luôn đúng ngôn ngữ đã chọn.

## Kiểm thử tự động

Mở Sliders để bật terminal và nhập lệnh test tùy chọn. Nếu được cấp quyền terminal và không có lệnh chỉ định, V5 thử tự nhận diện PlatformIO, npm test, pytest hoặc unittest theo file trong dự án. Không tự suy diễn test thành công khi không có lệnh test hoặc unittest tìm thấy 0 test. Các hệ khác có thể cần cấu hình môi trường hoặc test riêng nếu agent không tự phát hiện được. Auto Push tự phát hiện lệnh kiểm thử; nếu không có, yêu cầu agent tạo test thật trong nhiệm vụ. Không cần người dùng nhập lệnh test hay remote trước. Đội agent có giới hạn vòng và lượt gọi, không bảo đảm sửa được mọi lỗi hoặc hoàn thành mọi ý tưởng.

## GitHub

Trang GitHub → Đăng nhập (Windows mở console để hiện mã đăng nhập), hoàn tất trình duyệt, xem tên tài khoản đã xác minh. Clone repo sẽ dùng nhánh `ai/studio-*`. Dự án mới chưa có Git có thể kết nối **repository GitHub trống** do bạn tạo trước; cần cấu hình Git user.name và user.email. Chức năng này tạo commit khởi tạo trống và nhánh AI cục bộ, không tự push. Remote có code hoặc README phải dùng Clone. Auto Push có thể tự tạo repo GitHub riêng tư sau khi test đạt; V5.2 có ba chế độ đích đồng bộ, xem mục mới bên dưới. PR cần nhánh base có trên GitHub.

## Lịch và checkpoint

Tự động hóa → nhập tên, mỗi dòng một bước (1–50), giờ chạy, lặp lại một lần/ngày/tuần. Có thể tạo chuỗi từ khi chưa có dự án (workspace được tạo tự động). Chọn quyền ở composer trước khi lưu lịch. Chuỗi lưu quyền, cấu hình, dự án; các bước chạy tuần tự và dừng khi bước không đạt yêu cầu. Bật scheduler và giữ ứng dụng/máy đang hoạt động. Nút Chạy ngay chạy chuỗi đang chờ. Sau gián đoạn, dùng Checkpoint để tiếp tục job cũ. Lệnh bị gián đoạn cần xác nhận chạy lại; không thể phục hồi từng token đang sinh. Các checkpoint V4 cũ dùng cấu hình và quyền gốc; dữ liệu V4 không bị xóa nhưng hội thoại V4 không được tự động chuyển hết sang dạng V5.

## Vị trí dữ liệu

- Cài app: `%LOCALAPPDATA%\Programs\AI Dev Studio`
- Dự án, checkpoint, automation, phiên V5, WebView profile: `%LOCALAPPDATA%\AI Dev Studio`
- Trọng số Ollama: vị trí do Ollama quản lý riêng.
- Phiên V5: `sessions-v5.json`; cấu hình: `preferences-v5.json`. Dữ liệu V4 vẫn giữ ở các tệp cũ. Thư mục `jobs` có `terminal.txt`, `diagnostics.txt`, `report.json`, `checkpoint.json`.
- Xóa Downloads hoặc file Setup sau khi cài thành công không xóa app hay dữ liệu. Sao lưu dữ liệu quan trọng.

## Kiểm thử và giới hạn

Chạy `RUN_TESTS.bat`. Bản phát hành đã kiểm thử Python trên Linux với các model/network giả lập, Git local và lệnh terminal thật; giao diện HTML/CSS được chạy trong Chromium bằng cầu nối kiểm thử, API localhost cũng được kiểm thử độc lập. Chưa xác minh Windows Edge App Mode, bộ cài V5, Ollama thật, mạng Research thật hay GitHub remote thật trên máy bạn. Trình chạy mới chỉ có thể mở cửa sổ Edge trên Windows khi Edge được cài và chính sách máy cho phép. Nếu lỗi khởi động, xem `startup-error-v5.log` trong AppData.

Mã nguồn UI chính: `web/`, `app_v5.py`. `studio.py` và `premium.py` được giữ lại cho kiểm thử hồi quy, không còn là entrypoint V5. `protocol_v5.py` là parser/JSON Schema; `auto_test.py` tự phát hiện test. Các giới hạn Research và checkpoint trước đây vẫn áp dụng; xem `RESEARCH_GUIDE.md`.

## V5.1 – Khắc phục 5 vấn đề thực tế

- Mặc định **Tự động**: hỏi đáp gọi một model, không chạy quy trình nhiều agent. Yêu cầu xây dựng rõ ràng mới tự chuyển sang pipeline; nếu nhận diện sai, chọn Trao đổi hoặc Xây dựng. Câu hỏi sẵn sàng và trạng thái GitHub đọc trạng thái cục bộ, không gọi model, cả khi job đang chạy. Hỏi đáp thường không chạy song song với job xây dựng. Phản hồi streaming; V5.2 bỏ giới hạn 512 token cố định, dùng context theo preset và tự nối tiếp khi Ollama báo hết token; không hiển thị reasoning riêng. Dịch vụ Ollama local-only riêng được giữ khi app mở; model chat giữ 5 phút khi có thể. Lần đầu nạp model vẫn tốn thời gian; không có cam kết độ trễ cụ thể.
- Enter gửi, Shift+Enter xuống dòng. Tôn trọng IME đang soạn tiếng Việt/tiếng Nhật. Full Access là thao tác cấp quyền tức thời trên UI, không chờ API hay model; chọn lại cho phiên/workspace khác. Terminal không sandbox. Không chạy với quyền Administrator.
- **Model & Agent → Kho model**: nhập tên model Ollama hoặc `hf.co/owner/repo:tag` (GGUF tương thích), chọn vai trò, tải và gán. Có thể chọn model đã cài, bỏ preset, hoặc khôi phục preset. Danh mục Ollama/Hugging Face GGUF cập nhật mỗi 6 giờ khi mở ứng dụng, có tìm kiếm và cache. Danh mục phụ thuộc HTML/API, có thể thiếu hoặc chứa model không tương thích. Chỉ chấp nhận local; không dùng model cloud, không tự tải toàn bộ danh mục. Chọn phiên bản phù hợp RAM/VRAM và kiểm tra giấy phép model.
- **So sánh**: nhập model ứng viên đã cài, chọn vai trò, bấm So sánh. Bật Tự đánh giá để tự so sánh ứng viên và model hiện tại khi rảnh, tối đa một lần mỗi ngày; thay vai trò nếu đạt ít nhất 3/4 bài và điểm tốt hơn, hoặc cùng điểm nhưng nhanh hơn ít nhất 20%. Đây là microbenchmark (4 bài mẫu), không phải đánh giá đầy đủ năng lực coding. Tắt tùy chọn để không tự đổi. Không tự huấn luyện trọng số. Bộ nhớ dự án lưu metadata nhiệm vụ/test đã đạt, tối đa 30 mục/workspace, đưa một số kết quả vào ngữ cảnh sau; có thể xóa hoặc tắt. Research dùng khi được cấp quyền. Không tự chỉnh engine hay tự chạy code huấn luyện từ mạng. Job/checkpoint đã tạo giữ cấu hình tên model gốc; thay đổi trọng số cùng tag từ bên ngoài vẫn có thể ảnh hưởng.
- **Auto Push**: bật một lần trước khi gửi nhiệm vụ Xây dựng; tự bật quyền terminal, tự tìm test (Python, npm, Cargo, Go, .NET, PlatformIO), agent được nhắc tạo test thật nếu thiếu. Nếu workflow và kiểm thử đạt, tự dùng remote đã xác nhận hoặc tạo repository **private** mới qua tài khoản GitHub CLI đang đăng nhập; tự thiết lập Git identity cục bộ khi thiếu, dùng nhánh AI, commit rồi push. V5.1 trước đây chỉ push nhánh riêng; V5.2 bổ sung chế độ main và tự chọn, không tự công khai. Không cần nhập JSON test/URL remote. Nếu không có test thực thi, test thất bại, mạng/quyền GitHub lỗi, đích remote không xác minh hoặc có file nhạy cảm/quá lớn, sẽ không push và ghi rõ lý do. Có thể cần đăng nhập một lần; nếu kết nối GitHub gián đoạn khi đang tạo repo hoặc push, kiểm tra GitHub trước khi thử lại. Auto Push không có nghĩa là tự đẩy dữ liệu chỉ khi tích checkbox; chỉ chạy khi nhiệm vụ đã đạt. Với dự án đã hoàn tất nhưng chưa push, giao yêu cầu “Hãy kiểm thử và đồng bộ dự án lên GitHub” trong Xây dựng và bật Auto Push.

**Kiểm thử V5.1:** Linux và Chromium, mock Ollama/GitHub/cloud catalogue; Git và test Python thực tế cục bộ. Chưa chạy model thật trên RTX 3060 hoặc biên dịch installer Windows V5.1. Phải build trên Windows. Dữ liệu và model giữ nguyên.


## V5.2 — Quản lý hội thoại, phản hồi đầy đủ và Smart Sync

### Hội thoại
- Thanh Gần đây: mỗi phiên có thời gian + ID ngắn riêng, kể cả khi cùng tên dự án. Biểu tượng bút đổi tên, thùng rác xóa phiên.
- Dưới mỗi tin nhắn có nút xóa; nút chọn tin nhắn trên thanh trên cùng cho phép tích nhiều tin, chọn tất cả và xóa một lần. Chỉ xóa khi không có worker đang chạy. Xóa hội thoại/tin nhắn bỏ nội dung khỏi lịch sử dùng cho lần chat sau, không xóa mã nguồn, job, nhật ký, checkpoint, lịch tự động, báo cáo, repository hay bộ nhớ dự án. Các dữ liệu kỹ thuật đó có thể vẫn chứa nội dung đã từng gửi; không phải xóa dữ liệu bảo mật hoàn toàn.
- Tin nhắn cũ tự nhận ID khi mở. Đã bỏ giới hạn lưu 20.000 ký tự và tự xóa quá 400 tin. Dữ liệu tăng theo sử dụng; nên sao lưu.
- Markdown được dựng bằng DOM an toàn: tiêu đề, in đậm/nghiêng, danh sách, inline code, khối code có nút sao chép, liên kết HTTP(S). Không chạy HTML hoặc tự tải ảnh ngoài. Không phải trình Markdown đầy đủ.

### Trả lời dài
- Hỏi đáp dùng num_ctx theo preset (Lite/Balanced/Power); ngân sách sinh mỗi lượt bằng nửa context thay vì 512 cố định. Khi `done_reason=length`/`max_tokens`, tự gọi model tiếp theo với câu hỏi gốc và phần cuối đã sinh. Nối nguyên văn các đoạn vào cùng tin nhắn, không cắt tại 20.000 ký tự.
- Có chốt an toàn 16 lượt mỗi phản hồi để tránh vòng lặp vô hạn; nếu chưa xong, hiển thị trạng thái chưa hoàn tất. Nút Tiếp tục trả lời/nút mũi tên dưới phản hồi nối thêm vào chính tin nhắn cũ, kể cả model dừng sớm nhưng không báo length. Không bảo đảm model nối hoàn hảo, không xóa được giới hạn ngữ cảnh/vật lý của model; model có thể lặp hoặc quên phần cũ. Chế độ xây dựng dùng JSON Schema, ngân sách phản hồi theo context và giới hạn vòng/lượt gọi riêng; yêu cầu chia nhỏ các chỉnh sửa lớn thay vì tự nối JSON không hợp lệ.
- Trên máy RAM 16 GB/RTX 3060, Balanced 8192 context là lựa chọn khởi đầu; context dài hơn tăng VRAM/RAM và thời gian. Không cam kết tốc độ inference.

### Auto Push — ba chế độ
Chọn trực tiếp ở hàng dưới composer, không cần mở thiết lập nâng cao; bật Auto Push trước khi giao nhiệm vụ.
1. **Nhánh riêng (mặc định):** push vào nhánh `ai/studio-*` của workspace, không đổi main. Có thể xem diff, PR hoặc lấy lại main gốc trên GitHub.
2. **Ghi đè main:** yêu cầu xác nhận khi chọn trên UI; cũng có thể ra lệnh rõ “Hãy sửa lỗi rồi ghi đè lên main” hoặc “Hãy ghi đè lên main”. Khi tác vụ và kiểm thử đạt, lấy SHA main hiện tại, tạo commit có đúng cây mã nguồn đã kiểm thử (nếu lịch sử phân nhánh thì commit hợp nhất giữ cả hai lịch sử), đồng thời lưu main cũ thành `ai/backup-main-...`. Push nguyên tử cả main và backup với lease SHA xác minh; không xóa lịch sử và không dùng force push vô điều kiện. Main mới có nội dung đúng với workspace, vì vậy file chỉ tồn tại trên main cũ có thể biến mất khỏi main mới nhưng còn trong backup/lịch sử. Nếu main chưa tồn tại, tạo main, không có backup trước đó. Không tự đổi default branch GitHub. Nếu branch protection, quyền tài khoản, atomic push hoặc xác minh thất bại, báo lỗi thay vì vượt quyền.
3. **AI tự quyết định:** verifier đề xuất main/branch; host chỉ cho main nếu kết quả kiểm thử thành công, test là bộ test chuẩn đã nhận diện, nhánh gốc và default branch đều là main, main là tổ tiên của HEAD, toàn bộ diff tích lũy thuộc thay đổi đã kiểm định, tối đa 20 file, không xóa file và không thay đổi nhóm nhạy cảm (ví dụ workflows, migrations, dependencies, deploy). Thiếu điều kiện hoặc đề xuất không hợp lệ thì dùng nhánh riêng. Main bị từ chối và xác minh chưa thay đổi thì fallback nhánh riêng; nếu kết quả không rõ, dừng và báo. Không phải chứng minh đầy đủ chất lượng/bảo mật của mã nguồn.
- Lệnh rõ của người dùng ở đầu câu hoặc sau “rồi/sau đó” ghi đè lựa chọn UI cho nhiệm vụ đó, ví dụ “Lưu dưới dạng rẽ nhánh”, “AI quyết định main hay branch”. Câu hỏi/phủ định không cấp quyền. Chế độ Trao đổi không thực thi. Lịch đã lưu giữ quyền và đích; bước có lệnh rõ có thể đổi đích nếu lịch đã bật Auto Push. Checkpoint cũ không có đích dùng nhánh riêng. Nếu chỉ cần đặt đích và chưa có dự án, không tự tạo repo trống.
- Auto Push tự tìm test, tự yêu cầu agent tạo test nếu chưa có, tự chuẩn bị Git/remote riêng tư khi cần. Vẫn cần GitHub CLI đăng nhập, mạng, quyền ghi và kiểm thử thực tế đạt. Không giả vờ thành công khi các điều kiện này thiếu. Trước commit/push đối chiếu hash workspace với snapshot sau kiểm thử. Kết quả main/backup/SHA lưu trong `sync-result.json`, `push-success.json` và báo cáo tác vụ.
- Phục hồi: trong GitHub mở danh sách Branches, chọn `ai/backup-main-...` để xem/tải bản cũ hoặc tạo một nhánh mới từ đó. Muốn phục hồi main, clone nhánh sao lưu bằng `git clone -b ai/backup-main-... https://github.com/owner/repo.git`, nhập thư mục đó vào workspace, kiểm tra và chạy chế độ main để cập nhật có lịch sử/backup mới. Bản này không có nút tự rollback main.

**V5.2 kiểm thử:** chạy test Python và UI Chromium; Git bare repository thật cục bộ để kiểm tra main, backup, cập nhật đồng thời và nhánh riêng. Ollama thật/GitHub remote thật/Windows installer chưa chạy trong môi trường này.

## V5.6.1
- [Hướng dẫn chống lặp và đánh giá chỉ đọc](V5_6_1_GUIDE.md)

## V5.7.0 — Independent Agent Foundation

Xem [V5_7_GUIDE.md](V5_7_GUIDE.md) cho các thay đổi xử lý bước, phản hồi lỗi, báo cáo thực thi và tiêu chí chức năng tham chiếu Codex.
