"""Win32 window management for ZoneSnap.

Wraps Win32 API calls for enumerating, inspecting, moving, and resizing
desktop windows. Handles DWM invisible border compensation.

This module depends on pywin32 and ctypes. It must NOT import from src/ui/.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.core.models import Rect


@dataclass
class WindowInfo:
    """Snapshot of a window's state.

    Attributes:
        hwnd: Win32 window handle.
        title: Window title bar text.
        class_name: Win32 window class name (e.g. "Chrome_WidgetWin_1").
        rect: Window bounding rectangle (DWM-adjusted visible bounds).
        is_visible: Whether the window is currently visible.
        is_minimised: Whether the window is currently minimised (iconic).
        is_maximised: Whether the window is currently maximised.
        pid: Process ID of the owning process.
    """

    hwnd: int
    title: str
    class_name: str
    rect: Rect
    is_visible: bool
    is_minimised: bool
    is_maximised: bool
    pid: int


def enumerate_windows() -> list[WindowInfo]:
    """Return a list of all visible, non-tool top-level windows.

    Filters out:
    - Invisible windows
    - Tool windows (WS_EX_TOOLWINDOW)
    - Windows with empty titles
    - The ZoneSnap overlay itself

    Returns:
        List of WindowInfo for each qualifying window.
    """
    ...


def get_window_rect(hwnd: int) -> Rect:
    """Get the raw window rectangle from GetWindowRect.

    This includes DWM invisible borders. For visible bounds,
    use get_extended_frame_bounds() instead.

    Args:
        hwnd: Win32 window handle.

    Returns:
        Rect with the window's bounding box.
    """
    ...


def get_extended_frame_bounds(hwnd: int) -> Rect:
    """Get the actual visible window bounds, excluding DWM invisible borders.

    Uses DwmGetWindowAttribute with DWMWA_EXTENDED_FRAME_BOUNDS.
    Falls back to get_window_rect() if DWM call fails.

    Args:
        hwnd: Win32 window handle.

    Returns:
        Rect with the window's visible bounding box.
    """
    ...


def move_window(hwnd: int, target: Rect) -> Rect:
    """Move and resize a window to fill the target rectangle.

    Compensates for DWM invisible borders so the visible window
    aligns exactly with the target rect.

    Restores the window first if it is minimised or maximised.

    Args:
        hwnd: Win32 window handle.
        target: Desired visible bounds for the window.

    Returns:
        The actual Rect the window ended up at (may differ if the
        window has minimum size constraints).
    """
    ...


def is_fullscreen(hwnd: int) -> bool:
    """Check if a window is in fullscreen exclusive mode.

    Detects WS_POPUP without WS_CAPTION where the window rect
    matches the full monitor rect.

    Args:
        hwnd: Win32 window handle.

    Returns:
        True if the window appears to be fullscreen.
    """
    ...


def is_elevated(hwnd: int) -> bool:
    """Check if a window's owning process is running elevated (admin).

    Uses OpenProcessToken and GetTokenInformation to compare
    integrity levels.

    Args:
        hwnd: Win32 window handle.

    Returns:
        True if the process is elevated and cannot be moved by
        a non-elevated ZoneSnap process.
    """
    ...
