# V3.2.1 — Windows build fix

- Normalize workspace roots before checking file containment. This fixes false rejection of Windows 8.3 paths such as `ADMINI~1` versus `Administrator`, and other path aliases.
- Preserve all existing traversal/link checks, UI, checkpoint format, and Git workflow. No failed test is bypassed.
- The workflow assertion now prints captured test output on failure.
- Linux verification: 32 discovered tests, 31 passed, 1 Windows-only test skipped. Windows 8.3 regression test runs on Windows if aliases are supported. No Windows EXE has been built here.

## Upgrade
Stop any active job at its checkpoint. Extract into a new folder and run `BUILD_WINDOWS.bat`. Existing Ollama weights and `%LOCALAPPDATA%\AI Dev Studio` data remain in place. Alternatively replace `orchestrator.py` and `test_orchestrator.py` from this release in the previous source folder and rebuild. Do not disable the tests.
