---
description: Build ZoneSnap into a portable executable
allowed-tools: Bash(*)
---

1. Run `ruff check src/ tests/` — stop if lint errors
2. Run `mypy src/` — stop if type errors
3. Run `pytest tests/ -v` — stop if any test fails
4. Run `pyinstaller --onefile --windowed --name ZoneSnap src/main.py`
5. Report the .exe file size and any warnings
