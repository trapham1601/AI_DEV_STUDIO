# Contributing

AI Dev Studio is an evidence-first local coding workspace. A change is not complete because a model says “done”: the repository must contain the change and an independent executable check must produce a recorded result.

## Local checks

On Windows, create an isolated environment and install the development dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

The real-model benchmark is separate from the deterministic suite and requires Ollama plus installed local models:

```powershell
.\RUN_AGENT_BENCHMARK.bat --case bugfix --timeout 900
```

Do not replace the benchmark with mocks or weaken an existing test to make it pass. If Ollama, a GPU, a board, a package manager, or a remote is unavailable, report that as an environment blocker.

## Evidence rules

- `verified` requires an actual command receipt, exit code `0`, a non-empty test run, and a final source-tree snapshot matching the receipt.
- Model summaries are advisory and are never used as execution evidence.
- Timeouts, missing models, missing boards, no-test runs, and remote verification failures remain incomplete.
- Never commit credentials, local AppData, generated installers, model weights, or private project workspaces.

Pull requests should include the exact command used, the observed result, and any checks that could not run in the contributor's environment.
