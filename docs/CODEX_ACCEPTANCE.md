# Bảng nghiệm thu công năng Codex — V6.2

Trạng thái "có" chỉ nghĩa là đã có triển khai trong source; không đồng nghĩa ngang Codex. Bản này không sử dụng Codex như engine bắt buộc.

| Năng lực tham chiếu | V6.2 | Cần nghiệm thu / bổ sung |
|---|---|---|
| Chat nhanh, streaming | Có | Đo thời gian token đầu và chất lượng model thật |
| Tạo workspace từ ý tưởng | Có | Kiểm thử dự án thật nhiều framework |
| Đọc/tìm/sửa/tạo file | Có | Kiểm thử multi-file và thay đổi lớn |
| Terminal và output riêng | Có | PTY tương tác đầy đủ chưa có |
| Test/build/debug | Có worker kiểm chứng riêng, không gọi model; biên nhận lệnh thật | Cần adapter framework/firmware đầy đủ, kiểm chứng test độc lập và Windows thật |
| Điều phối linh hoạt theo nhiệm vụ | Một phần, cải tiến | Lựa chọn công cụ và role theo ngữ nghĩa, tự điều chỉnh kế hoạch |
| Kế hoạch có trạng thái và tiêu chí | Mới, có | Xác minh từng mục bằng evidence, không chỉ trạng thái agent |
| Goals dài hạn | Một phần: Goal cục bộ bền vững theo hội thoại, tự tiếp tục tối đa 3 lượt, ngân sách tổng, kiểm chứng lệnh test và SHA cây file | Cần Goals cloud, điều kiện đa dạng, kiểm thử từng mục độc lập, UI quản lý toàn diện, crash Windows thật |
| Hàng đợi yêu cầu tiếp theo | Mới, có | Kiểm thử mất kết nối Windows, tránh replay |
| Steering khi đang thực thi | Một phần, có kiểm thử V5.9 | Áp dụng tại checkpoint an toàn, bỏ hành động cũ chưa chạy; chưa ngắt giữa tool/inference, chưa thử Windows thật |
| Checkpoint | Có | Crash/power loss thật trên Windows, side effects ngoài workspace |
| Bộ nhớ tool xuyên stage | Có; search_context xếp hạng từ khóa/symbol, cache theo snapshot | Context compaction theo ngữ nghĩa, embeddings, lưu bằng chứng chi tiết |
| AGENTS.md | Một phần | Thứ tự phạm vi đầy đủ và override đúng cho mọi file |
| Skills | Một phần, đọc SKILL.md | Tự phát hiện, mở tài nguyên, chạy script có quyền, registry |
| Worktree | Mới, có | Chạy song song nhiều tác vụ, handoff và cleanup quản lý |
| Git diff / review | Một phần, review/revert hunk text chưa stage | Review inline, staged/new/deleted/binary files, committed diffs, restore after conflict |
| GitHub clone / push | Có | Remote thật, xác minh SHA, retry an toàn |
| Auto Push main / branch / auto | Có | Thử branch protections và các trường hợp xung đột thật |
| Internet research | Có | Chất lượng retrieval và trích dẫn thật |
| Approval policies | Một phần | Phân quyền chi tiết lệnh/network và approval động |
| Sandbox hệ điều hành | Chưa | Cách ly tiến trình, file, network thực sự trên Windows |
| Multi-agent | Có vai trò và tối đa 2 subagent đọc-only đồng thời, 3 batch/tác vụ | Viết song song, merge, cách ly OS; đo GPU thật (Ollama có thể xếp hàng) |
| MCP/plugins | Một phần: registry, STDIO handshake đến 2025-11-25, tools/list/call thủ công | Model gọi MCP có approval, OAuth/HTTP, modern 2026-07-28, resources/prompts, plugin distribution |
| Automations | Có scheduler cục bộ | Chạy nền khi đóng app, lịch đa thiết bị |
| Remote từ điện thoại | Có companion | Thử thật APK, kết nối từ xa, remote host đa máy |
| Cloud tùy chọn | Có adapter | Kiểm tra xác thực/giới hạn API thật từng provider |
| Media local | Có adapter | Suy luận model ảnh/audio/video thật trên GPU |
| Kiến thức nền | Có retrieval đơn giản | Đánh giá chất lượng nguồn, học từ kết quả thực |
| Fine-tuning | Chưa | Dữ liệu đã kiểm chứng, train/eval, version/rollback |
| Benchmark model thật | Có runner mới, chưa chạy thật | Chạy bộ 3 bài, mở rộng sang benchmark công khai dự án thật |
| Chất lượng suy luận ngang Codex | Chưa xác minh | So sánh trên cùng tập nhiệm vụ/điều kiện, không thể cam kết 100% |

## Tiêu chuẩn tối thiểu cho bản phát hành
- Không im lặng nếu worker lỗi; không coi test/mock là bằng chứng mọi nhiệm vụ đều hoàn thành.
- Không tự gửi code lên cloud nếu chưa được cấp quyền; không tự nâng quyền terminal.
- Không push main khi chính sách chọn branch; không coi nhánh không có thay đổi là triển khai mới.
- Không tự chạy lại lệnh có tác dụng phụ chưa xác định sau mất kết nối.
- Giữ trạng thái theo workspace và hội thoại, không sử dụng nhầm dự án.
