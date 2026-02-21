# ZoneSnap — Ultrawide Window Zone Manager

## Project Brief for Claude Code

---

## 1. What I'm Building

A lightweight desktop window manager that lets me snap application windows into predefined zones on my ultrawide monitor, replacing the limited native Windows 11 snap functionality with something purpose-built for a 5120×1440 display.

## 2. Why It Exists

My monitor is 5120×1440 (32:9 aspect ratio), and the native Windows 11 snap layouts are too restrictive for this screen width. I know exactly how many windows I want open and where I want them — I need a tool that lets me define those zones once and then snap windows into them instantly without manual resizing. The goal is to eliminate the daily friction of arranging my workspace so I can get straight to productive work.

## 3. Target Environment

- **OS:** Windows 11
- **Display:** Single ultrawide monitor, 5120×1440 native resolution
- **Scaling:** 100% (no DPI scaling)
- **Colour depth:** 32-bit
- **Usable screen height:** 1392px (taskbar occupies ~48px at the bottom)
- **Launch mode:** On-demand (launched when needed, not a persistent background service)

## 4. Core Functionality (Must-Haves)

1. **Predefined zone layouts** — Define rectangular zones that partition the 5120×1392 usable area. Zones should be configurable by pixel coordinates or percentage of screen width/height. Support saving multiple named layouts (e.g. "Deep Work", "Comms Heavy", "Research Mode").

2. **Visual zone overlay** — When activated, display a semi-transparent dark overlay showing all defined zones with labels. The overlay should appear on top of all windows so the user can see where each zone sits.

3. **Drag-and-drop snapping** — While the overlay is active, the user can drag any window's title bar into a zone and release to snap it. The window should resize and reposition to fill the zone exactly. The mechanism must be intuitive: hold a modifier key (e.g. Shift) while dragging to activate zone snapping, similar to FancyZones, so normal window dragging is not interfered with.

4. **Hotkey activation** — A global hotkey (e.g. `Ctrl+Alt+Z`) to toggle the zone overlay on/off. When the overlay is dismissed, windows stay in their snapped positions.

5. **Zone editor** — A simple visual editor to create, resize, and delete zones by drawing rectangles on a representation of the screen. No need for pixel-perfect input fields in MVP — a drag-to-draw interface on a scaled canvas is sufficient.

6. **Layout persistence** — Save layouts to disk so they survive app restarts. The user should be able to switch between saved layouts.

7. **System tray icon** — The app lives in the system tray when running. Right-click menu provides: activate overlay, switch layout, open zone editor, open settings, quit.

## 5. Nice-to-Haves (Informed by Industry Leaders)

These are features found in leading tools like FancyZones, MaxTo, Divvy, and komorebi. Include any that are straightforward to implement; defer the rest to future iterations.

- **Quick-launch recipes** — Assign specific applications to specific zones and launch them all with a single hotkey or menu action (inspired by MaxTo Recipes). E.g. "Open Chrome in Zone 1, VS Code in Zone 2, Slack in Zone 3."
- **Zone spanning** — Allow a window to span multiple adjacent zones by dragging across them (hold Ctrl while dropping to span).
- **Per-app zone memory** — Remember which zone an app was last placed in and auto-snap it there when it opens.
- **Keyboard-driven zone assignment** — While overlay is active, press a number key (1-9) to send the currently focused window to that zone without dragging.
- **Zone gap/padding** — Configurable pixel gap between zones for visual breathing room (default: 0px, option for 4-8px).
- **Layout hotkeys** — Assign different hotkeys to different layouts for instant switching.
- **Toast notifications** — Brief toast when a window snaps ("Chrome → Zone 1") or when layout switches ("Switched to: Deep Work").
- **Taskbar-aware zone calculation** — Automatically detect taskbar position and size and exclude it from the zone area.

## 6. User Interaction Model

### How do I trigger it?

- **System tray icon** — Always present when running. Left-click toggles overlay. Right-click opens context menu.
- **Global hotkey** — `Ctrl+Alt+Z` toggles the zone overlay.
- **Launch** — Double-click the executable or pin to Start. No installer required.

### How do I configure it?

- **Zone editor** — A built-in visual editor (opens from the system tray menu) where zones are drawn on a scaled representation of the screen. This is the primary configuration interface.
- **Settings panel** — A simple settings window for: hotkey customisation, gap size, layout management (rename, delete, duplicate), and toggle options.
- **Config file** — All settings and layouts are stored in a human-readable JSON file as a fallback for manual editing.

### How do I see it working?

- **Semi-transparent overlay** — The primary feedback mechanism. Dark translucent rectangles with white/light borders show zone boundaries and zone names/numbers.
- **Toast notifications** — Brief non-intrusive toasts confirming snap actions and layout switches.
- **Zone highlight on hover** — When dragging a window over the overlay, the target zone highlights (colour change or border glow) to confirm where the window will land.

## 7. Layout / UI Preferences

- **Visual style:** Minimal dark theme. Dark semi-transparent overlay (e.g. `rgba(20, 20, 30, 0.7)`), with light borders and clean sans-serif labels. No gradients, no rounded corners on zones — sharp, utilitarian aesthetic.
- **Inspiration:** FancyZones' zone editor simplicity, MaxTo's recipe concept, Divvy's grid approach for quick zone drawing.
- **Zone editor:** A scaled-down canvas of the monitor (e.g. 800×220px representation of 5120×1392) where zones can be drawn, resized with handles, and deleted.

## 8. Data & State

- **What to remember:** Saved zone layouts (zone coordinates, names, labels), active layout selection, user preferences (hotkeys, gap size, UI options), per-app zone memory (nice-to-have).
- **Where config/state lives:** `%APPDATA%\ZoneSnap\` directory, same convention as most desktop applications and games. Contains:
  - `config.json` — user preferences and settings
  - `layouts.json` — all saved zone layouts
  - `app-zones.json` — per-app zone memory (nice-to-have)
- **No external integrations** in MVP.

## 9. Technical Preferences & Constraints

### Language & Framework

You decide based on what's best for this use case. Considerations:

- Must interact with the Windows API for window enumeration, positioning, resizing, and global hotkey registration.
- Must support system tray integration.
- Must be able to render a translucent overlay on top of all windows.
- Must be performant — no perceptible lag when dragging or snapping.

Likely strong candidates: **Python + PyQt/PySide** (fast prototyping, good Win32 API access via `ctypes`/`pywin32`), **C# + WPF** (native Windows, excellent Win32 interop), **Rust + Tauri** (lightweight, performant, but more complex), or **Electron** (cross-platform, but heavier — avoid if possible given performance priority).

Recommend and justify your choice.

### Distribution

- **Single portable executable** for MVP. No installer, no setup wizard.
- If using Python, bundle with PyInstaller or similar.
- If using C#, publish as a single-file self-contained executable.

### Dependencies

Dependencies are external libraries or packages the application relies on to function. For example, a Python app might depend on `pywin32` for Windows API access, or a Node.js app might depend on `electron` for the UI framework. Keeping dependencies minimal means fewer things that can break, smaller file size, and simpler distribution.

- **Keep dependencies minimal.** Prefer standard library and OS-native APIs where possible.
- Document every dependency and why it's needed.
- No heavy frameworks unless justified by significant development time savings.

### Performance Priority

- **Must be lightweight and fast.** The overlay should appear instantly (<100ms). Window snapping should feel instantaneous. The app should use minimal CPU and memory when idle in the system tray.
- Target: <30MB memory footprint when idle, <50MB when overlay is active.

## 10. Edge Cases & Gotchas

| Scenario | How to Handle |
|----------|---------------|
| Two zones overlap | **Prevent in editor.** The zone editor should not allow overlapping zones. If zones are defined manually in JSON and overlap, the topmost zone (highest z-index / last in array) wins when a window is dropped in the overlapping area. Show a warning indicator in the editor. |
| Monitor disconnected | **MVP: Ignore.** Single monitor setup. If the monitor resolution changes (e.g. RDP session), gracefully degrade — hide overlay and notify user that the resolution has changed and layouts may need re-editing. |
| Window refuses to resize | Some apps (e.g. Spotify, some UWP apps) have minimum size constraints. Snap the window to the zone's position and set it to the closest valid size. Don't crash or hang. |
| Fullscreen/game windows | Don't attempt to snap fullscreen exclusive windows. Detect and skip them. |
| Admin-elevated windows | Non-elevated apps can't move elevated windows. Detect and warn the user rather than failing silently. |
| Overlay obscures drag | Ensure the overlay is click-through except when in active snap mode. The overlay should not block normal mouse interaction when not in use. |
| Multiple instances | Prevent multiple instances of ZoneSnap from running simultaneously. Use a mutex or lock file. |

## 11. Definition of Done

Acceptance criteria informed by Anthropic's success criteria framework — specific, measurable, achievable, and relevant.

### Task Fidelity

- [ ] User can define at least 3 distinct zone layouts, each with 2–6 non-overlapping zones
- [ ] User can activate the overlay via system tray click or `Ctrl+Alt+Z` and it appears in <200ms
- [ ] User can drag any standard (non-UWP, non-elevated) window into a zone and it snaps correctly — position and size match the zone boundaries within ±2px
- [ ] Snapped windows remain in position after overlay is dismissed
- [ ] Layouts persist across app restarts — closing and reopening ZoneSnap restores the last active layout

### Consistency

- [ ] Snap behaviour is identical regardless of which application window is being moved
- [ ] Zone overlay renders correctly at 5120×1440 with no visual artefacts
- [ ] App launches without errors on a clean Windows 11 machine with no pre-installed dependencies

### User Experience

- [ ] The zone editor is usable without reading documentation — a first-time user can create a 3-zone layout within 60 seconds
- [ ] Drag-and-drop snapping does not interfere with normal window dragging (modifier key required)
- [ ] System tray icon provides all primary actions within 2 clicks

### Performance

- [ ] Idle memory usage <30MB
- [ ] Overlay render time <200ms
- [ ] Window snap (resize + reposition) completes in <100ms
- [ ] No perceptible input lag during drag operations

### Reliability

- [ ] App handles resolution changes without crashing
- [ ] App handles windows with minimum size constraints without crashing
- [ ] App prevents multiple instances gracefully

---

## 12. Project File Structure

This section defines every file you need to create before writing application code. The structure follows progressive disclosure: CLAUDE.md is kept lean (~40 lines), and detailed context lives in `agent_docs/` where Claude Code reads it only when relevant.

### Complete folder structure to create

```
ZoneSnap/
├── CLAUDE.md                          # ← Lean. ~40 lines. Read every session.
├── README.md                          # ← Standard project readme
├── PLAN.md                            # ← Phased build plan with checkboxes
│
├── agent_docs/                        # ← Progressive disclosure docs (read on demand)
│   ├── SPEC.md                        #    Full project spec (Sections 1-11 of this document)
│   ├── ARCHITECTURE.md                #    Component design, data flow, API surface
│   ├── CONVENTIONS.md                 #    Naming, error handling, patterns (examples, not rules)
│   ├── EDGE_CASES.md                  #    Section 10 of this document, expanded
│   └── TESTING.md                     #    What/how to test, manual checklist
│
├── .claude/
│   ├── commands/
│   │   ├── build.md                   #    /build slash command
│   │   ├── test.md                    #    /test slash command
│   │   └── review.md                  #    /review slash command
│   └── settings.json                  #    Hooks: auto-format, lint on edit
│
├── src/                               #    Application source (created during Phase 1)
│   ├── core/                          #    Zone geometry, layout logic
│   ├── platform/                      #    Win32 API wrappers
│   ├── ui/                            #    Overlay, editor, settings
│   └── persistence/                   #    Config/layout file I/O
│
└── tests/                             #    Unit and integration tests
```

---

### `CLAUDE.md` — The Lean Version

This file goes into every single Claude Code session. It must be short, universally applicable, and contain zero task-specific instructions. Target: <50 lines.

**Actual file contents to create:**

```markdown
# ZoneSnap

Windows 11 ultrawide window zone manager. Snaps windows into predefined screen zones.
Target: 5120×1440, 100% scaling, single monitor. Config: %APPDATA%\ZoneSnap\

## Stack
[FILL AFTER TECH STACK DECISION — e.g. "Python 3.12, PySide6, pywin32, PyInstaller"]

## Commands
- Run: [FILL — e.g. "python src/main.py"]
- Test: [FILL — e.g. "pytest tests/ -v"]
- Lint: [FILL — e.g. "ruff check src/"]
- Format: [FILL — e.g. "ruff format src/"]
- Build: [FILL — e.g. "pyinstaller --onefile src/main.py"]

## Key Directories
- src/core/ — Zone geometry, layout logic (no UI imports)
- src/platform/ — Win32 API wrappers (window enum, move, resize, hotkeys)
- src/ui/ — Overlay, zone editor, settings panel, system tray
- src/persistence/ — JSON config/layout file I/O
- tests/ — Unit tests mirroring src/ structure
- agent_docs/ — Detailed specs, architecture, conventions (read when relevant)

## Project Docs
- See @PLAN.md for current build phase and progress
- See @agent_docs/SPEC.md for full feature spec and acceptance criteria
- See @agent_docs/ARCHITECTURE.md for component design and data flow
- See @agent_docs/CONVENTIONS.md for code patterns and examples
- See @agent_docs/EDGE_CASES.md for known gotchas and handling
- See @agent_docs/TESTING.md for test strategy

## Critical Gotchas
- Win32 positions use screen coordinates, not client coordinates
- Taskbar ~48px but detect dynamically with SystemParametersInfo
- UWP and elevated windows cannot be moved by non-elevated processes
- Zone geometry engine (src/core/) must have zero UI framework imports
```

**Why this works:** It tells Claude the WHAT (project, stack, directories), WHY (implied by the one-liner), and HOW (commands, where to find things). Everything else is a pointer. Claude will read `agent_docs/CONVENTIONS.md` when it's writing code and `agent_docs/EDGE_CASES.md` when it's handling errors — not every single session.

---

### `PLAN.md` — Development Plan

This is the file you and Claude will actively update. It tracks what's done and what's next.

```markdown
# ZoneSnap — Development Plan

## Phase 1: Foundation ⬜
- [ ] Project scaffolding and directory structure
- [ ] Win32 API wrapper: enumerate windows, get/set window position and size
- [ ] Zone data model: Zone, Layout, coordinates, serialisation
- [ ] Basic config file I/O (load/save layouts.json)
- [ ] Unit tests for zone geometry and config parsing

## Phase 2: Core Snapping ⬜
- [ ] Global hotkey registration (Ctrl+Alt+Z)
- [ ] Zone overlay rendering (semi-transparent, dark theme)
- [ ] Cursor tracking during drag with modifier key detection
- [ ] Zone hit-testing (which zone is the cursor in?)
- [ ] Window snap execution (move + resize to zone bounds)
- [ ] Zone highlight on hover during drag

## Phase 3: System Tray & Editor ⬜
- [ ] System tray icon with context menu
- [ ] Zone editor: visual canvas with draw, resize, delete
- [ ] Layout management: save, load, rename, delete, switch
- [ ] Settings panel: hotkey config, gap size, preferences

## Phase 4: Polish & Package ⬜
- [ ] Toast notifications for snap/layout switch
- [ ] Edge case handling (min-size windows, UWP, elevated)
- [ ] Bundle as single portable executable
- [ ] Manual test pass against acceptance criteria in agent_docs/SPEC.md

## Phase 5: Nice-to-Haves ⬜
- [ ] Quick-launch recipes
- [ ] Per-app zone memory
- [ ] Keyboard-driven zone assignment (number keys)
- [ ] Zone spanning across adjacent zones

## Session Log
[Append a one-line summary after each Claude Code session so the next session has continuity]
- YYYY-MM-DD: [what was done]
```

---

### `agent_docs/SPEC.md`

Copy Sections 1–11 of this document verbatim into this file. This is the full spec that Claude reads when it needs feature details, acceptance criteria, or edge case context — but not every session.

---

### `agent_docs/ARCHITECTURE.md`

**Don't write this yourself.** In your first Claude Code session (Phase 1), after the tech stack is chosen, ask Claude to generate this based on the spec. It should contain:

- Component diagram (text-based Mermaid)
- Module responsibilities and boundaries
- Data flow for the core snap operation
- Data class/struct definitions for Zone, Layout, Config
- JSON schema for config.json and layouts.json
- Win32 API functions used and why each is needed

---

### `agent_docs/CONVENTIONS.md`

**Don't fill this with rules.** Instead, fill it with **examples**. Claude is an in-context learner — it follows patterns better than it follows instructions. After Phase 1, ask Claude to extract the conventions from the code it wrote and document them here. The file should contain:

- 2-3 example functions showing the naming/typing/error-handling patterns used in this project
- File references (not code copies): "See src/core/geometry.py:15 for the zone hit-test pattern"
- A short list of things the linter handles (so Claude doesn't need to worry about them)

---

### `agent_docs/EDGE_CASES.md`

Copy the table from Section 10 of this document. Expand each row into a section with implementation notes as they're discovered during development.

---

### `agent_docs/TESTING.md`

```markdown
# Testing Strategy

## Unit Tests
- Mirror src/ structure: tests/core/, tests/platform/, tests/persistence/
- Test zone geometry: hit-testing, overlap detection, boundary calculations
- Test config parsing: valid JSON, malformed JSON, missing fields, defaults
- Test layout validation: overlapping zones, zones outside screen bounds

## What NOT to Unit Test
- UI rendering (manual test)
- System tray behaviour (manual test)
- Actual Win32 window movement (integration test only)

## Manual Test Checklist
- [ ] Overlay appears/disappears on Ctrl+Alt+Z
- [ ] Dragging with Shift snaps correctly to each zone
- [ ] Normal dragging (no Shift) is unaffected
- [ ] Zone editor: create, resize, delete zones
- [ ] Layouts persist after app restart
- [ ] System tray: all menu items work
- [ ] App handles minimised/maximised windows gracefully

## Running Tests
[FILL after stack decision — e.g. "pytest tests/ -v --cov=src"]
```

---

### `.claude/commands/build.md`

```markdown
---
description: Build ZoneSnap into a portable executable
allowed-tools: Bash(*)
---

1. Run linting and type checks
2. Run all unit tests — stop if any fail
3. Bundle into a single .exe
4. Report file size and any warnings
```

### `.claude/commands/test.md`

```markdown
---
description: Run tests with coverage
allowed-tools: Bash(*)
---

1. Run unit tests with coverage
2. Show failures with context
3. Show coverage summary
```

### `.claude/commands/review.md`

```markdown
---
description: Review recent changes against project conventions
allowed-tools: Read, Bash(git:*)
---

1. Read @agent_docs/CONVENTIONS.md
2. Run git diff to see recent changes
3. Check changes follow established patterns
4. Flag anything that deviates
5. Run linter and report issues
```

### `.claude/settings.json`

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "[FILL — e.g. ruff format --quiet $FILE]",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

This hook auto-formats code after every edit, so Claude doesn't need formatting instructions in CLAUDE.md.

---

## 13. How to Use This Document — Step by Step

This section explains exactly how to go from this document to a working project, including how to handle Claude Code's context limits.

### Understanding the context problem

Claude Code starts every session with zero memory of previous sessions. The only things it knows are:

1. **CLAUDE.md** — loaded automatically every session
2. **Files it reads** — when it decides to (or you ask it to)
3. **What you type in the current session**

A session's context window has a token limit. When that limit approaches, Claude Code "compacts" — it summarises the conversation and discards older messages. After compaction, Claude may lose track of what it was doing. This is why you should:

- Work in **small, scoped sessions** (one phase or sub-task per session)
- Keep **PLAN.md updated** so the next session can pick up where the last left off
- Use the **Session Log** at the bottom of PLAN.md as a breadcrumb trail
- **Never rely on a single long session** for the whole project

### Step-by-step workflow

**Step 0: Create the project folder and all MD files**

Do this yourself, manually, before opening Claude Code. Create the full folder structure from Section 12. You need:

1. Create `ZoneSnap/` directory
2. Create `CLAUDE.md` with the lean template (leave [FILL] placeholders)
3. Create `PLAN.md` with the phased plan
4. Create `agent_docs/` directory with `SPEC.md` (Sections 1-11 of this document), `EDGE_CASES.md` (Section 10 table), and `TESTING.md` (template from above)
5. Create `.claude/commands/` directory with `build.md`, `test.md`, `review.md`
6. Leave `agent_docs/ARCHITECTURE.md` and `agent_docs/CONVENTIONS.md` empty — Claude will generate these
7. Leave `.claude/settings.json` empty — fill after stack decision

**Step 1: Tech stack decision** (Session 1 — short session)

Open Claude Code in the `ZoneSnap/` directory. Prompt:

```
Read @agent_docs/SPEC.md — this is the full project spec.

Based on the requirements (Win32 API access, translucent overlay, system tray, 
lightweight portable exe, fast prototyping for a solo developer), recommend the 
best language and framework. Justify your choice. Then:

1. Update CLAUDE.md with the chosen stack and fill in all [FILL] placeholders
2. Update .claude/settings.json with the appropriate auto-format hook
3. Update agent_docs/TESTING.md with the correct test run command
```

After Claude responds and makes changes, review what it chose. If you agree, move on. If not, discuss. Then:

```
Now scaffold the project directory structure under src/ and create empty 
__init__.py / module files. Don't write implementation yet — just the skeleton.
```

End the session. Update PLAN.md session log: `2026-02-21: Tech stack chosen (X). Project scaffolded.`

**Step 2: Architecture doc** (Session 2 — short session)

New terminal. Prompt:

```
Read @agent_docs/SPEC.md and review the project structure in src/.

Generate agent_docs/ARCHITECTURE.md covering:
- Component diagram (Mermaid)
- Module responsibilities and boundaries  
- Data flow for the core snap operation
- Data class/struct definitions for Zone, Layout, Config
- JSON schema for config.json and layouts.json
- Win32 API functions we'll need and why
```

Review the output. End session. Update session log.

**Step 3: Phase 1 — Foundation** (Session 3 — longer session)

New terminal. Prompt:

```
Read @PLAN.md to see where we are. We're starting Phase 1: Foundation.

Read @agent_docs/ARCHITECTURE.md for the component design.
Read @agent_docs/EDGE_CASES.md for known gotchas.

Implement Phase 1 tasks:
1. Win32 API wrapper (src/platform/)
2. Zone data model (src/core/)
3. Config file I/O (src/persistence/)
4. Unit tests for zone geometry and config parsing

Work through these one at a time. After each, run the tests to verify.
```

If context gets long, you can split Phase 1 across two sessions. When Phase 1 is done:

```
Update PLAN.md — mark Phase 1 tasks as complete.

Now look at the code you wrote in src/ and extract the patterns into 
agent_docs/CONVENTIONS.md. Include 2-3 example functions showing our 
naming, typing, and error handling patterns. Use file:line references, 
not code copies.
```

End session. Update session log.

**Step 4: Phase 2 — Core Snapping** (Session 4)

New terminal. Prompt:

```
Read @PLAN.md — we're starting Phase 2: Core Snapping.

Read @agent_docs/ARCHITECTURE.md for the component design.
Read @agent_docs/CONVENTIONS.md to follow established patterns.

Implement Phase 2 tasks. Start with the global hotkey, then the overlay, 
then cursor tracking, hit-testing, and window snapping.
```

**Continue this pattern for each phase.** Every new session:
1. Open a new terminal
2. Tell Claude to read PLAN.md first
3. Tell Claude which agent_docs/ files are relevant for this phase
4. Work through the tasks
5. Before ending: update PLAN.md and session log

### When things go wrong mid-session

If Claude starts losing track, producing inconsistent code, or ignoring conventions partway through a long session, the context is likely getting crowded. Do this:

1. Ask Claude to update PLAN.md with exactly where you're up to, including any partially completed tasks
2. End the session
3. Open a new terminal
4. Point Claude at PLAN.md and the relevant agent_docs/ files
5. Continue from where you left off

The overhead of restarting a session is small (Claude reads CLAUDE.md + a few files). The cost of pushing through a degraded context is much higher — you'll get inconsistent code that creates bugs downstream.

### After the project is working

Once you've passed the Definition of Done checklist in `agent_docs/SPEC.md`, do a final session:

```
Read @agent_docs/SPEC.md, specifically the Definition of Done section.

Run through each acceptance criterion and verify it against the current 
codebase. For each one, tell me pass/fail and why. If anything fails, 
fix it.

Then update README.md with:
- Project description
- Build/install instructions
- Usage guide (hotkeys, zone editor, system tray)
- Known limitations
```
