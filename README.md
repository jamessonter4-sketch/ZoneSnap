# ZoneSnap

A lightweight window zone manager for ultrawide monitors on Windows 11.

Define screen zones once, then snap any window into place with a drag-and-drop or hotkey. Built for 5120×1440 (32:9) displays where native Windows snap layouts fall short.

## Status

🚧 Under development — see [PLAN.md](PLAN.md) for current progress.

## Features (Planned)

- Predefined zone layouts with visual editor
- Drag-and-drop snapping with modifier key (Shift+drag)
- Global hotkey overlay toggle (Ctrl+Alt+Z)
- Multiple saved layouts (e.g. "Deep Work", "Comms Heavy")
- System tray integration
- Dark minimal theme

## Stack

- Python 3.12+
- PySide6 (Qt6 GUI framework)
- pywin32 (Windows API access)
- PyInstaller (single-file packaging)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run
python src/main.py

# Run tests
pytest tests/ -v

# Build portable exe
pyinstaller --onefile --windowed --name ZoneSnap src/main.py
```

## Configuration

Config files are stored in `%APPDATA%\ZoneSnap\`:
- `config.json` — user preferences and settings
- `layouts.json` — saved zone layouts

## License

Private — personal use only.
