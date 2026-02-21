# ZoneSnap — Full Project Specification

## 1. What I'm Building

A lightweight desktop window manager that lets me snap application windows into predefined zones on my ultrawide monitor, replacing the limited native Windows 11 snap functionality with something purpose-built for a 5120×1440 display.

## 2. Why It Exists

My monitor is 5120×1440 (32:9 aspect ratio), and the native Windows 11 snap layouts are too restrictive for this screen width. I know exactly how many windows I want open and where I want them — I need a tool that lets me define those zones once and then snap windows into them instantly without manual resizing. The goal is to eliminate the daily friction of arranging my workspace so I can get straight to productive work.

## 3. Target Environment

- OS: Windows 11
- Display: Single ultrawide monitor, 5120×1440 native resolution
- Scaling: 100% (no DPI scaling)
- Colour depth: 32-bit
- Usable screen height: 1392px (taskbar occupies ~48px at the bottom)
- Launch mode: On-demand (launched when needed, not a persistent background service)

## 4. Core Functionality (Must-Haves)

1. **Predefined zone layouts** — Define rectangular zones that partition the 5120×1392 usable area. Zones should be configurable by pixel coordinates or percentage of screen width/height. Support saving multiple named layouts (e.g. "Deep Work", "Comms Heavy", "Research Mode").

2. **Visual zone overlay** — When activated, display a semi-transparent dark overlay showing all defined zones with labels. The overlay should appear on top of all windows so the user can see where each zone sits.

3. **Drag-and-drop snapping** — While the overlay is active, the user can drag any window's title bar into a zone and release to snap it. The window should resize and reposition to fill the zone exactly. Hold a modifier key (e.g. Shift) while dragging to activate zone snapping, so normal window dragging is not interfered with.

4. **Hotkey activation** — A global hotkey (e.g. Ctrl+Alt+Z) to toggle the zone overlay on/off. When the overlay is dismissed, windows stay in their snapped positions.

5. **Zone editor** — A simple visual editor to create, resize, and delete zones by drawing rectangles on a representation of the screen. Drag-to-draw interface on a scaled canvas.

6. **Layout persistence** — Save layouts to disk so they survive app restarts. The user should be able to switch between saved layouts.

7. **System tray icon** — The app lives in the system tray when running. Right-click menu: activate overlay, switch layout, open zone editor, open settings, quit.

## 5. Nice-to-Haves

- Quick-launch recipes — Assign specific apps to specific zones, launch all with one action.
- Zone spanning — Allow a window to span multiple adjacent zones (Ctrl while dropping).
- Per-app zone memory — Remember which zone an app was last placed in and auto-snap on open.
- Keyboard-driven zone assignment — Press 1-9 while overlay is active to send focused window to that zone.
- Zone gap/padding — Configurable pixel gap between zones (default 0px, option for 4-8px).
- Layout hotkeys — Different hotkeys for different layouts.
- Toast notifications — Brief toast on snap ("Chrome → Zone 1") or layout switch.
- Taskbar-aware zone calculation — Auto-detect taskbar position/size and exclude from zone area.

## 6. User Interaction Model

**Trigger:** System tray icon (left-click toggles overlay, right-click context menu) + global hotkey Ctrl+Alt+Z.

**Configure:** Built-in visual zone editor + settings panel. All settings stored in human-readable JSON as fallback for manual editing.

**Feedback:** Semi-transparent dark overlay showing zone boundaries/labels. Zone highlights on hover during drag. Toast notifications for actions.

## 7. Visual Style

- Minimal dark theme
- Dark semi-transparent overlay (rgba(20, 20, 30, 0.7))
- Light borders, clean sans-serif labels
- No gradients, no rounded corners — sharp, utilitarian
- Zone editor: scaled canvas (~800×220px representation of 5120×1392)

## 8. Data & State

- Config location: %APPDATA%\ZoneSnap\
- config.json — user preferences and settings
- layouts.json — all saved zone layouts
- app-zones.json — per-app zone memory (nice-to-have)
- No external integrations in MVP

## 9. Technical Constraints

- Stack: Python 3.12+, PySide6, pywin32, PyInstaller
- Single portable executable for MVP (no installer)
- Keep dependencies minimal
- Performance: overlay <200ms render, snap <100ms, idle <30MB RAM

## 10. Edge Cases

See agent_docs/EDGE_CASES.md for full details. Summary:
- Overlapping zones: prevent in editor, last-in-array wins if manual JSON
- Monitor disconnect: MVP ignore, gracefully degrade on resolution change
- Min-size windows: snap to closest valid size, don't crash
- Fullscreen/game windows: detect and skip
- Elevated windows: detect and warn user
- Overlay click-through: only intercept in active snap mode
- Multiple instances: prevent via mutex

## 11. Definition of Done

### Task Fidelity
- [ ] Define 3+ zone layouts with 2-6 non-overlapping zones each
- [ ] Overlay appears via tray click or Ctrl+Alt+Z in <200ms
- [ ] Drag any standard window into a zone → snaps within ±2px of zone bounds
- [ ] Snapped windows stay in position after overlay dismissed
- [ ] Layouts persist across app restarts

### Consistency
- [ ] Snap behaviour identical across all standard application windows
- [ ] Overlay renders correctly at 5120×1440 with no artefacts
- [ ] Launches without errors on clean Windows 11

### User Experience
- [ ] First-time user can create a 3-zone layout within 60 seconds
- [ ] Shift+drag snaps; normal drag unaffected
- [ ] All primary actions within 2 clicks from system tray

### Performance
- [ ] Idle memory <30MB
- [ ] Overlay render <200ms
- [ ] Window snap <100ms
- [ ] No perceptible input lag during drag

### Reliability
- [ ] Handles resolution changes without crashing
- [ ] Handles min-size windows without crashing
- [ ] Prevents multiple instances gracefully
