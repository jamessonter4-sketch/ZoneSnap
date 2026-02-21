# ZoneSnap — Claude Code Session Prompts

Copy-paste these prompts into Claude Code for each session. Open a new terminal for each session.

---

## SETUP (run once on your machine before Session 1)

```bash
# Navigate to where you want the project
cd C:\Users\James\Projects   # or wherever you keep projects

# Unzip the ZoneSnap folder here (from the zip I provided)

# Set up Python virtual environment
cd ZoneSnap
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements-dev.txt

# Initialise git
git init
git add .
git commit -m "init: project scaffolding and documentation"
```

---

## SESSION 1: Architecture & Scaffolding

```
Read @PLAN.md — we're starting the project.
Read @agent_docs/SPEC.md for the full feature spec.

Generate agent_docs/ARCHITECTURE.md covering:
- Mermaid component diagram showing src/core, src/platform, src/ui, src/persistence and how they connect
- Module responsibilities and boundaries (what each package owns, what it must NOT import)
- Data flow for the core snap operation: user drags window → event → zone hit-test → Win32 API → window repositioned
- Python dataclass definitions for Zone, Layout, Config, Rect
- JSON schema for config.json and layouts.json
- List of Win32 API functions we'll need (with brief explanation of each)

Then create stub files in each src/ package with docstrings explaining what each module will contain.
Don't implement yet — just the skeleton with type-annotated function signatures and docstrings.

Commit: "docs: generate architecture doc and module stubs"
```

**Before ending:** Ask Claude to update PLAN.md session log.

---

## SESSION 2: Phase 1 — Foundation (Core + Platform + Persistence)

```
Read @PLAN.md — we're on Phase 1: Foundation.
Read @agent_docs/ARCHITECTURE.md for the component design.
Read @agent_docs/EDGE_CASES.md for known gotchas.

Implement Phase 1 tasks in this order:
1. src/core/models.py — Zone, Layout, Rect dataclasses
2. src/core/geometry.py — zone hit-testing (pure function: cursor + zones → zone or None), overlap detection, boundary validation
3. src/persistence/config.py — load/save config.json and layouts.json from %APPDATA%\ZoneSnap\, with defaults if files missing
4. src/platform/windows.py — Win32 API wrapper: enumerate visible windows, get window rect, set window position/size
5. Unit tests for geometry (tests/core/test_geometry.py) and config (tests/persistence/test_config.py)

After each module, run `pytest tests/ -v` to verify.
Work through them one at a time. Commit after each working module.
```

**Before ending:**
```
Mark Phase 1 tasks as complete in PLAN.md.
Update the session log.

Now review the code you wrote and populate agent_docs/CONVENTIONS.md with:
- 2-3 example functions showing our naming, typing, and error handling patterns
- file:line references pointing to the authoritative examples
- A note about what ruff handles (so it doesn't need to be in conventions)

Commit: "docs: extract conventions from Phase 1 code"
```

---

## SESSION 3: Phase 2 — Core Snapping

```
Read @PLAN.md — we're on Phase 2: Core Snapping.
Read @agent_docs/ARCHITECTURE.md for component design.
Read @agent_docs/CONVENTIONS.md to follow established patterns.
Read @agent_docs/EDGE_CASES.md — the overlay click-through and DWM frame sections are relevant.

Implement Phase 2:
1. Global hotkey registration (Ctrl+Alt+Z) — use Win32 RegisterHotKey
2. Zone overlay window — PySide6 translucent topmost window, dark theme, zone boundaries + labels
3. Shift key detection during window drag to activate snap mode
4. Cursor tracking → zone hit-test → highlight target zone with colour change
5. On drop: move + resize the dragged window to zone bounds via Win32 SetWindowPos
6. Overlay dismiss on second hotkey press or Escape

Run the app after each major piece to test visually. Commit after each working feature.
```

**Before ending:** Update PLAN.md, session log, and commit.

---

## SESSION 4: Phase 3 — System Tray & Zone Editor

```
Read @PLAN.md — we're on Phase 3: System Tray & Editor.
Read @agent_docs/ARCHITECTURE.md for component design.
Read @agent_docs/CONVENTIONS.md to follow patterns.

Implement Phase 3:
1. System tray icon using PySide6 QSystemTrayIcon — left-click toggles overlay, right-click context menu
2. Zone editor window: scaled canvas of the screen, draw zones by click+drag, resize with handles, delete with right-click or key
3. Layout management: save/load/rename/delete layouts, switch between them from tray menu
4. Settings panel: hotkey config, gap size between zones, basic preferences
5. Wire everything: tray menu → overlay, editor, settings, quit

Run and test the full flow end-to-end. Commit after each feature.
```

**Before ending:** Update PLAN.md, session log, and commit.

---

## SESSION 5: Phase 4 — Polish & Packaging

```
Read @PLAN.md — we're on Phase 4: Polish & Package.
Read @agent_docs/EDGE_CASES.md — all sections are relevant now.
Read @agent_docs/TESTING.md — we need to pass the manual test checklist.

Implement Phase 4:
1. Toast notifications for snap actions and layout switches
2. Edge case handling: detect min-size windows, UWP windows, elevated windows, DWM frame bounds
3. Multiple instance prevention via named mutex
4. Resolution change detection (WM_DISPLAYCHANGE or QScreen signal)
5. Bundle with PyInstaller: `pyinstaller --onefile --windowed --name ZoneSnap src/main.py`

Then read @agent_docs/SPEC.md Section 11 (Definition of Done) and run through each acceptance criterion. Tell me pass/fail for each.
```

**Before ending:** Update PLAN.md, session log, commit, tag as v0.1.0.

---

## RECOVERY PROMPT (use when starting a new session mid-phase)

If you had to close a session partway through a phase:

```
Read @PLAN.md to see where we are and check the session log for the last entry.
Read @agent_docs/CONVENTIONS.md to follow established patterns.

Continue from where we left off. The session log should tell you what was last completed.
```

---

## GENERAL TIPS

- **One phase per session.** If a phase is too big, split it (e.g. Phase 1 core vs Phase 1 tests).
- **Commit often.** After each working feature, ask Claude to commit. This gives you rollback points.
- **Don't push through degraded context.** If Claude starts producing inconsistent code, update PLAN.md and start a fresh session.
- **Run the app frequently.** After Phase 2, you can visually test. Don't wait until the end.
- **Update agent_docs/ as you discover things.** New gotchas go in EDGE_CASES.md. New patterns go in CONVENTIONS.md.
