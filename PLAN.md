# ZoneSnap — Development Plan

## Phase 1: Foundation ✅
- [x] Project scaffolding: pyproject.toml, requirements.txt, src/ modules with __init__.py
- [x] Win32 API wrapper (src/platform/): enumerate windows, get/set window position and size
- [x] Zone data model (src/core/): Zone, Layout dataclasses, coordinates, geometry helpers
- [x] Zone hit-testing: pure function, cursor coords + zone list → matched zone or None
- [x] Config file I/O (src/persistence/): load/save layouts.json and config.json
- [x] Unit tests for zone geometry (hit-test, overlap detection, boundary validation)
- [x] Unit tests for config parsing (valid, malformed, missing fields, defaults)

## Phase 2: Core Snapping ✅
- [x] Global hotkey registration (Ctrl+Alt+Z) via Win32 RegisterHotKey
- [x] Zone overlay window: translucent, topmost, dark theme, shows zone boundaries + labels
- [x] Modifier key detection: Shift held during drag activates snap mode
- [x] Cursor tracking during drag → zone hit-test → highlight target zone
- [x] Window snap execution: move + resize target window to zone bounds via Win32 API
- [x] Overlay dismiss: hotkey toggle or Escape key

## Phase 3: System Tray & Editor ✅
- [x] System tray icon with context menu (PySide6 QSystemTrayIcon)
- [x] Zone editor: scaled canvas, draw/resize/delete zones with mouse
- [x] Layout management: save, load, rename, delete, switch between layouts
- [x] Settings panel: hotkey config, gap size, basic preferences
- [x] Wire system tray menu → overlay toggle, editor, settings, quit

## Phase 4: Polish & Package ✅
- [x] Toast notifications for snap actions and layout switches
- [x] Edge case handling: min-size windows, UWP detection, elevated window warning
- [x] Multiple instance prevention (mutex)
- [x] Resolution change detection and graceful degradation
- [x] Bundle as single portable .exe with PyInstaller
- [x] Manual test pass against acceptance criteria in agent_docs/SPEC.md

## Phase 5: Nice-to-Haves ✅
- [x] Quick-launch recipes (assign apps to zones, launch all with one action)
- [x] Per-app zone memory (remember last zone per executable)
- [x] Keyboard-driven zone assignment (number keys while overlay active)
- [x] Zone spanning across adjacent zones (Ctrl+drop)
- [x] Layout-specific hotkeys for instant switching

---

## Session Log
<!-- Append one line after each Claude Code session -->
- 2026-02-21: Phase 1 complete — core models, geometry, persistence, Win32 wrappers, 128 tests, ARCHITECTURE.md, CONVENTIONS.md
- 2026-02-22: Phase 2 complete — overlay, hotkey toggle, Shift+drag snap mode, zone highlighting, window snapping
- 2026-02-22: Phase 3 complete — system tray icon, zone editor with scaled canvas, settings panel, layout management, all wired via _App controller
- 2026-02-22: Phase 4 complete — toast notifications, single-instance mutex, resolution detection, PyInstaller build (47MB exe), all acceptance criteria pass
- 2026-02-22: Phase 5 complete — keyboard zone assignment (1-9), per-app zone memory, layout hotkeys, quick-launch recipes, Ctrl+drop zone spanning, 143 tests
