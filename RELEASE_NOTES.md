# Release notes

## V6.2

- Evidence-first build/test workflow với receipt và snapshot validation.
- Ollama NDJSON streaming, progress heartbeat, idle/total timeout và retry giới hạn.
- Timeout, model loop, no-test và test failure không được báo `verified`.
- Benchmark model thật trên workspace tạm với test gốc và hidden assertions độc lập.
- Checkpoint an toàn hơn khi inference hoặc process worker bị gián đoạn.
- Web UI có help/search, copy, selection, Git review và progress panel.
- MIT open-source repository với CI Windows.

Giới hạn còn lại: model local có thể sửa sai hoặc không hoàn thành task; hệ thống chỉ đảm bảo không che giấu điều đó bằng PASS giả.
