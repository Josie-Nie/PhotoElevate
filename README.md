# PhotoElevate

Can learned tone and color adjustments improve a photograph when combined with automatic crop selection?

This checkout contains the development environment and experiment plan. Models, datasets and the editor are pending.

## Run in PyCharm

Open the repository root. Under Python Interpreter select the existing local interpreter `.venv\Scripts\python.exe`. Run `scripts/check_environment.py` directly. Check the printed interpreter path and GPU name. The check uses synthetic tensors only.

## Fresh checkout

The current lock targets Windows x64, Python 3.14 and NVIDIA CUDA 12.8 builds. Install uv and Python 3.14, then run in PowerShell from the repository root.

```powershell
uv sync --locked
.\.venv\Scripts\python.exe scripts\check_environment.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

On the original workstation uv is project-local. Use `.\.tools\bin\uv.exe` in place of `uv`. The existing environment is already installed. To inspect changes without applying them run `.\.tools\bin\uv.exe sync --locked --inexact --dry-run`.

## Research notes

- [Data sources and prior work](docs/references.md)
- [Evaluation plan](docs/experiments.md)
- [Coding agent log](docs/ai_usage.md)

Keep source images in `data/raw`, derived images in `data/processed`, splits in `data/splits` and weights in `checkpoints`. These local artifacts are ignored. Review rights before sharing any images.
