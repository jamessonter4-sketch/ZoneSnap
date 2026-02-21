# ZoneSnap — Architecture

## Component Diagram

```mermaid
graph TB
    subgraph "src/core — Pure Logic (no UI imports)"
        models["models.py<br/>Zone, Layout, Config, Rect"]
        geometry["geometry.py<br/>hit-test, overlap, validation"]
    end

    subgraph "src/platform — Win32 API Wrappers"
        window_manager["window_manager.py<br/>enumerate, move, resize windows"]
        hotkeys["hotkeys.py<br/>global hotkey registration"]
        system_info["system_info.py<br/>work area, resolution, process info"]
    end

    subgraph "src/persistence — File I/O"
        config_store["config_store.py<br/>config.json read/write"]
        layout_store["layout_store.py<br/>layouts.json read/write"]
    end

    subgraph "src/ui — PySide6 GUI"
        overlay["overlay.py<br/>zone overlay window"]
        editor["editor.py<br/>zone editor canvas"]
        tray["tray.py<br/>system tray icon + menu"]
        settings["settings.py<br/>settings panel"]
    end

    main["src/main.py<br/>Entry point, app lifecycle"]

    main --> tray
    main --> config_store
    main --> layout_store
    main --> hotkeys

    tray --> overlay
    tray --> editor
    tray --> settings

    overlay --> geometry
    overlay --> models
    overlay --> window_manager
    overlay --> system_info

    editor --> models
    editor --> geometry
    editor --> layout_store

    settings --> config_store
    settings --> models

    geometry --> models

    config_store --> models
    layout_store --> models

    window_manager --> system_info
```

## Module Responsibilities & Boundaries

### src/core/ — Pure Logic
**Owns:** Data models, zone geometry computations, validation rules.

| Module | Responsibility |
|--------|---------------|
| `models.py` | `Rect`, `Zone`, `Layout`, `Config` dataclasses. Pure data containers with basic validation. |
| `geometry.py` | Hit-testing (cursor → zone), overlap detection, boundary validation, zone containment checks. |

**Import rules:**
- MUST NOT import from `src/ui/`, `src/platform/`, or `PySide6`
- MUST NOT import from `src/persistence/`
- MAY import only from stdlib and `src/core/`

### src/platform/ — Win32 API Wrappers
**Owns:** All direct Win32 API calls. Provides a Pythonic interface over pywin32.

| Module | Responsibility |
|--------|---------------|
| `window_manager.py` | Enumerate visible windows, get/set window position and size, DWM frame adjustment. |
| `hotkeys.py` | Register/unregister global hotkeys via `RegisterHotKey`, message loop integration. |
| `system_info.py` | Work area detection (excluding taskbar), screen resolution, process integrity checks. |

**Import rules:**
- MUST NOT import from `src/ui/` or `PySide6`
- MAY import from `src/core/` (for `Rect` and model types)
- MAY import `pywin32` modules (`win32gui`, `win32con`, `win32api`, `win32process`, `ctypes`)

### src/persistence/ — File I/O
**Owns:** Reading and writing JSON config files. Schema validation and default generation.

| Module | Responsibility |
|--------|---------------|
| `config_store.py` | Load/save `config.json`, apply defaults for missing fields, validate structure. |
| `layout_store.py` | Load/save `layouts.json`, validate layout/zone structure, manage named layouts. |

**Import rules:**
- MUST NOT import from `src/ui/` or `PySide6`
- MAY import from `src/core/` (for model types)
- MAY import `json`, `pathlib`, stdlib only

### src/ui/ — PySide6 GUI
**Owns:** All visual components, user interaction handling, Qt event loops.

| Module | Responsibility |
|--------|---------------|
| `overlay.py` | Full-screen translucent overlay showing zone boundaries and labels. Handles drag detection and zone highlighting. |
| `editor.py` | Scaled canvas for drawing, resizing, and deleting zones. Layout save/load UI. |
| `tray.py` | `QSystemTrayIcon` with context menu. Wires menu actions to overlay, editor, settings. |
| `settings.py` | Settings panel for hotkey config, gap size, preferences. |

**Import rules:**
- MAY import from all other `src/` packages
- MAY import `PySide6`
- MUST NOT be imported by `src/core/` or `src/platform/`

### src/main.py — Entry Point
**Owns:** Application bootstrap, QApplication lifecycle, single-instance mutex, top-level wiring.

## Data Flow: Core Snap Operation

```mermaid
sequenceDiagram
    participant User
    participant Overlay as ui/overlay.py
    participant Geometry as core/geometry.py
    participant WinMgr as platform/window_manager.py
    participant SysInfo as platform/system_info.py

    User->>Overlay: Ctrl+Alt+Z (hotkey)
    Overlay->>Overlay: Show translucent overlay with zone boundaries

    User->>Overlay: Shift + drag window title bar
    Overlay->>Overlay: Track cursor position (mouseMoveEvent)

    loop Every mouse move while Shift held
        Overlay->>Geometry: hit_test(cursor_x, cursor_y, zones)
        Geometry-->>Overlay: matched Zone or None
        Overlay->>Overlay: Highlight matched zone (if any)
    end

    User->>Overlay: Release mouse button
    Overlay->>Overlay: Identify dragged window (hwnd under cursor at drag start)
    Overlay->>WinMgr: get_extended_frame_bounds(hwnd)
    WinMgr-->>Overlay: current Rect (DWM-adjusted)
    Overlay->>SysInfo: get_work_area()
    SysInfo-->>Overlay: usable screen Rect
    Overlay->>WinMgr: move_window(hwnd, zone.rect)
    WinMgr->>WinMgr: Adjust for DWM invisible borders
    WinMgr->>WinMgr: SetWindowPos(hwnd, x, y, w, h)
    WinMgr-->>Overlay: success / constrained size
```

## Data Models

```python
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in screen coordinates (pixels)."""
    x: int          # Left edge
    y: int          # Top edge
    width: int      # Width in pixels (must be > 0)
    height: int     # Height in pixels (must be > 0)

    @property
    def right(self) -> int: ...
    @property
    def bottom(self) -> int: ...
    def contains_point(self, px: int, py: int) -> bool: ...
    def intersects(self, other: "Rect") -> bool: ...


@dataclass
class Zone:
    """A named rectangular region on screen that windows can snap into."""
    name: str       # Display label, e.g. "Browser", "Terminal"
    rect: Rect      # Position and size in screen pixels
    index: int = 0  # Order in layout (used for keyboard shortcuts)


@dataclass
class Layout:
    """A named collection of non-overlapping zones."""
    name: str                       # e.g. "Deep Work", "Research Mode"
    zones: list[Zone] = field(default_factory=list)

    def zone_names(self) -> list[str]: ...


@dataclass
class Config:
    """User preferences persisted to config.json."""
    hotkey: str = "Ctrl+Alt+Z"      # Global overlay toggle hotkey
    gap_px: int = 0                 # Pixel gap between zones (0-8)
    active_layout: str = "Default"  # Name of currently active layout
    snap_modifier: str = "Shift"    # Modifier key for snap mode
```

## JSON Schemas

### config.json

```json
{
  "hotkey": "Ctrl+Alt+Z",
  "gap_px": 0,
  "active_layout": "Default",
  "snap_modifier": "Shift"
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `hotkey` | `string` | `"Ctrl+Alt+Z"` | Global hotkey to toggle overlay |
| `gap_px` | `int` | `0` | Pixel gap between zones (0-8) |
| `active_layout` | `string` | `"Default"` | Name of the currently active layout |
| `snap_modifier` | `string` | `"Shift"` | Modifier key held during drag to activate snap |

### layouts.json

```json
{
  "layouts": [
    {
      "name": "Default",
      "zones": [
        { "name": "Left", "x": 0, "y": 0, "width": 2560, "height": 1392, "index": 0 },
        { "name": "Right", "x": 2560, "y": 0, "width": 2560, "height": 1392, "index": 1 }
      ]
    },
    {
      "name": "Deep Work",
      "zones": [
        { "name": "Main", "x": 1024, "y": 0, "width": 3072, "height": 1392, "index": 0 },
        { "name": "Reference", "x": 0, "y": 0, "width": 1024, "height": 1392, "index": 1 },
        { "name": "Chat", "x": 4096, "y": 0, "width": 1024, "height": 1392, "index": 2 }
      ]
    }
  ]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `layouts` | `array` | List of layout objects |
| `layouts[].name` | `string` | Unique layout name |
| `layouts[].zones` | `array` | List of zone objects |
| `layouts[].zones[].name` | `string` | Zone display label |
| `layouts[].zones[].x` | `int` | Left edge in pixels |
| `layouts[].zones[].y` | `int` | Top edge in pixels |
| `layouts[].zones[].width` | `int` | Width in pixels (> 0) |
| `layouts[].zones[].height` | `int` | Height in pixels (> 0) |
| `layouts[].zones[].index` | `int` | Sort order / keyboard shortcut number |

## Win32 API Surface

### Window Management (`win32gui`, `ctypes`)

| Function | Purpose |
|----------|---------|
| `EnumWindows(callback, param)` | Iterate all top-level windows to build a window list |
| `GetWindowText(hwnd)` | Get window title bar text for display/identification |
| `GetWindowRect(hwnd)` | Get window bounding rect (includes DWM invisible borders) |
| `SetWindowPos(hwnd, after, x, y, w, h, flags)` | Move and resize a window to zone bounds |
| `IsWindowVisible(hwnd)` | Filter out hidden windows during enumeration |
| `IsIconic(hwnd)` | Check if window is minimised (restore before snapping) |
| `ShowWindow(hwnd, SW_RESTORE)` | Restore a minimised or maximised window before snapping |
| `GetWindowLong(hwnd, GWL_STYLE)` | Read window style flags (detect fullscreen/popup) |
| `GetWindowLong(hwnd, GWL_EXSTYLE)` | Read extended style flags (detect toolwindows, layered) |
| `GetForegroundWindow()` | Get the currently focused window handle |
| `WindowFromPoint(point)` | Get the window under a screen coordinate |
| `GetClassName(hwnd)` | Get window class name (detect UWP, special windows) |

### DWM Frame Adjustment (`ctypes` → `dwmapi.dll`)

| Function | Purpose |
|----------|---------|
| `DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ...)` | Get actual visible bounds excluding DWM invisible borders (~7px each side) |

### System Information (`win32api`, `ctypes`)

| Function | Purpose |
|----------|---------|
| `SystemParametersInfo(SPI_GETWORKAREA, ...)` | Get usable screen rect excluding taskbar (never hardcode 48px) |
| `GetSystemMetrics(SM_CXSCREEN)` | Get screen width in pixels |
| `GetSystemMetrics(SM_CYSCREEN)` | Get screen height in pixels |

### Hotkey Registration (`win32api`)

| Function | Purpose |
|----------|---------|
| `RegisterHotKey(hwnd, id, modifiers, vk)` | Register a system-wide hotkey (Ctrl+Alt+Z) |
| `UnregisterHotKey(hwnd, id)` | Clean up hotkey on shutdown |

### Process Integrity (`win32process`, `win32security`)

| Function | Purpose |
|----------|---------|
| `OpenProcess(access, inherit, pid)` | Open a process handle to check elevation |
| `OpenProcessToken(handle, access)` | Get process token for integrity level check |
| `GetTokenInformation(token, TokenIntegrityLevel)` | Determine if a window's process is elevated (admin) |
| `GetWindowThreadProcessId(hwnd)` | Get PID from window handle for elevation check |

### Single Instance Mutex (`ctypes` → `kernel32`)

| Function | Purpose |
|----------|---------|
| `CreateMutex(attrs, owner, name)` | Create named mutex "ZoneSnap_SingleInstance" |
| `GetLastError()` | Check `ERROR_ALREADY_EXISTS` to detect second instance |
| `CloseHandle(handle)` | Release mutex on shutdown |
