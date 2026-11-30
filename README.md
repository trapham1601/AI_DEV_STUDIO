# AI Dev Studio V6.2

AI Dev Studio là workspace local-first cho xây dựng, kiểm thử và review mã nguồn bằng Ollama. V6.2 dùng nguyên tắc evidence-first: lời model không phải bằng chứng; trạng thái `verified` chỉ được tạo sau khi lệnh kiểm thử thật trả exit code `0`, có test được phát hiện, snapshot workspace khớp receipt và verifier hoàn tất.

## Thành phần chính

- `worker.py`, `checkpoint.py`, `orchestrator.py`: pipeline agent, checkpoint, tool boundary và local inference.
- `app_v5.py`, `web/`: desktop host và giao diện web cục bộ.
- `android-companion/`: companion Android tối giản.
- `tests/`: test deterministic, checkpoint, Git, UTF-8 và inference streaming.
- `benchmark_agent.py`: benchmark model thật trên repository tạm với hidden assertions độc lập.
- `docs/guides/V6_2_GUIDE.md`: hướng dẫn hiện hành.

## Chạy từ source trên Windows

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

Chạy giao diện:

```powershell
.\START_STUDIO.bat
```

Đóng gói Windows dùng `BUILD_WINDOWS.bat` hoặc `BUILD_INSTALLER.bat`. Android companion dùng Android Studio hoặc `BUILD_ANDROID.bat`.

## Benchmark model thật

Benchmark không dùng mock model. Cần Ollama và model local đã cài:

```powershell
.\RUN_AGENT_BENCHMARK.bat --case bugfix --timeout 900
```

Benchmark chỉ đạt khi worker exit `0`, report là `verified`, test gốc không bị sửa, test thật đạt và assertion độc lập đạt. Timeout, model loop hoặc test không chạy đều là failure/incomplete, không phải PASS.

## Nguyên tắc an toàn

- Inference có NDJSON streaming, progress heartbeat, idle timeout, tổng timeout và retry giới hạn.
- Timeout giữ checkpoint và partial output; không được chuyển thành `verified`.
- Test command chạy theo argv, không tự ghép shell command.
- Không chấp nhận thành công khi không phát hiện test.
- Không tự push nếu chưa có bằng chứng test và remote hợp lệ.
- Full Access chạy với quyền tài khoản Windows, không phải sandbox OS; chỉ dùng cho workspace tin cậy.

## Tài liệu

- [V6.2 Guide](docs/guides/V6_2_GUIDE.md)
- [Codex acceptance criteria](docs/CODEX_ACCEPTANCE.md)
- [Packaging](docs/PACKAGING.md)
- [Research and evidence](docs/RESEARCH_GUIDE.md)
- [Copilot Windows handoff](docs/COPILOT_WINDOWS.md)
- [Contributing](CONTRIBUTING.md)
- [Release notes](RELEASE_NOTES.md)

## Giấy phép

[MIT](LICENSE). Repository không bao gồm model weights, credentials, runtime data hoặc dữ liệu workspace của người dùng.
