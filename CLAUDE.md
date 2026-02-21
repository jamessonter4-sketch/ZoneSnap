# ZoneSnap

Windows 11 ultrawide window zone manager. Snaps windows into predefined screen zones.
Target: 5120×1440, 100% scaling, single monitor. Config: %APPDATA%\ZoneSnap\

## Stack
Python 3.12+, PySide6 (Qt6 GUI/overlay), pywin32 (Win32 API), PyInstaller (packaging)

## Commands
- Run: `python src/main.py`
- Test: `pytest tests/ -v`
- Lint: `ruff check src/ tests/`
- Format: `ruff format src/ tests/`
- Type check: `mypy src/`
- Build: `pyinstaller --onefile --windowed --name ZoneSnap src/main.py`

## Key Directories
- src/core/ — Zone geometry, layout logic (no UI imports allowed)
- src/platform/ — Win32 API wrappers (window enum, move, resize, hotkeys)
- src/ui/ — Overlay, zone editor, settings panel, system tray
- src/persistence/ — JSON config/layout file I/O
- tests/ — Unit tests mirroring src/ structure

## Project Docs (read when relevant to current task)
- @PLAN.md — Current build phase and progress
- @agent_docs/SPEC.md — Full feature spec and acceptance criteria
- @agent_docs/ARCHITECTURE.md — Component design and data flow
- @agent_docs/CONVENTIONS.md — Code patterns and examples
- @agent_docs/EDGE_CASES.md — Known gotchas and handling
- @agent_docs/TESTING.md — Test strategy and manual checklist

## Critical Gotchas
- Win32 positions use screen coordinates, not client coordinates
- Taskbar ~48px but detect dynamically via SystemParametersInfo, never hardcode
- UWP and elevated windows cannot be moved by non-elevated processes
- src/core/ must have zero imports from src/ui/ or PySide6
