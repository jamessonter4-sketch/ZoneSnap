"""Win32 window management for ZoneSnap.

Wraps Win32 API calls for enumerating, inspecting, moving, and resizing
desktop windows. Handles DWM invisible border compensation.

This module depends on pywin32 and ctypes. It must NOT import from src/ui/.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
from dataclasses import dataclass

import win32api
import win32con
import win32gui
import win32process

from src.core.models import Rect

log = logging.getLogger(__name__)

# DWM constants
DWMWA_EXTENDED_FRAME_BOUNDS = 9
_dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)

# Window class names to exclude from enumeration
_EXCLUDED_CLASSES: frozenset[str] = frozenset(
    {
        "Progman",  # Desktop
        "WorkerW",  # Desktop background
        "Shell_TrayWnd",  # Taskbar
        "Shell_SecondaryTrayWnd",
        "Windows.UI.Core.CoreWindow",  # Start menu, Action Center, etc.
    }
)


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
    - Shell/desktop windows

    Returns:
        List of WindowInfo for each qualifying window.
    """
    results: list[WindowInfo] = []

    def _callback(hwnd: int, _: object) -> bool:
        if not win32gui.IsWindowVisible(hwnd):
            return True

        title = win32gui.GetWindowText(hwnd)
        if not title:
            return True

        class_name = win32gui.GetClassName(hwnd) or ""
        if class_name in _EXCLUDED_CLASSES:
            return True

        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        if ex_style & win32con.WS_EX_TOOLWINDOW:
            return True

        # Skip windows without WS_EX_APPWINDOW that have an owner
        if not (ex_style & win32con.WS_EX_APPWINDOW) and win32gui.GetWindow(
            hwnd, win32con.GW_OWNER
        ):
            return True

        try:
            rect = get_extended_frame_bounds(hwnd)
        except OSError:
            return True

        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        results.append(
            WindowInfo(
                hwnd=hwnd,
                title=title,
                class_name=class_name,
                rect=rect,
                is_visible=True,
                is_minimised=bool(win32gui.IsIconic(hwnd)),
                is_maximised=_is_maximised(hwnd),
                pid=pid,
            )
        )
        return True

    win32gui.EnumWindows(_callback, None)
    return results


def get_window_rect(hwnd: int) -> Rect:
    """Get the raw window rectangle from GetWindowRect.

    This includes DWM invisible borders. For visible bounds,
    use get_extended_frame_bounds() instead.

    Args:
        hwnd: Win32 window handle.

    Returns:
        Rect with the window's bounding box.

    Raises:
        OSError: If the window handle is invalid.
    """
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    return Rect(x=left, y=top, width=right - left, height=bottom - top)


def get_extended_frame_bounds(hwnd: int) -> Rect:
    """Get the actual visible window bounds, excluding DWM invisible borders.

    Uses DwmGetWindowAttribute with DWMWA_EXTENDED_FRAME_BOUNDS.
    Falls back to get_window_rect() if DWM call fails.

    Args:
        hwnd: Win32 window handle.

    Returns:
        Rect with the window's visible bounding box.
    """
    frame = ctypes.wintypes.RECT()
    hr = _dwmapi.DwmGetWindowAttribute(
        hwnd,
        DWMWA_EXTENDED_FRAME_BOUNDS,
        ctypes.byref(frame),
        ctypes.sizeof(frame),
    )
    if hr != 0:
        return get_window_rect(hwnd)

    width = frame.right - frame.left
    height = frame.bottom - frame.top
    if width <= 0 or height <= 0:
        return get_window_rect(hwnd)

    return Rect(x=frame.left, y=frame.top, width=width, height=height)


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
    # Restore if minimised or maximised
    if win32gui.IsIconic(hwnd) or _is_maximised(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    # Calculate DWM border offsets: difference between raw rect and visible rect
    raw = get_window_rect(hwnd)
    visible = get_extended_frame_bounds(hwnd)

    border_left = visible.x - raw.x
    border_top = visible.y - raw.y
    border_right = raw.right - visible.right
    border_bottom = raw.bottom - visible.bottom

    # Expand the target rect by the border offsets so the visible area
    # ends up matching the target exactly
    set_x = target.x - border_left
    set_y = target.y - border_top
    set_w = target.width + border_left + border_right
    set_h = target.height + border_top + border_bottom

    win32gui.SetWindowPos(
        hwnd,
        win32con.HWND_TOP,
        set_x,
        set_y,
        set_w,
        set_h,
        win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER,
    )

    # Read back actual position to detect min-size constraints
    actual = get_extended_frame_bounds(hwnd)

    if abs(actual.width - target.width) > 10 or abs(actual.height - target.height) > 10:
        log.debug(
            "Window %s has size constraints: requested %dx%d, got %dx%d",
            hwnd,
            target.width,
            target.height,
            actual.width,
            actual.height,
        )

    return actual


def get_process_exe(hwnd: int) -> str | None:
    """Get the executable path for the process that owns a window.

    Args:
        hwnd: Win32 window handle.

    Returns:
        Full path to the executable, or None on failure.
    """
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        h_process = ctypes.windll.kernel32.OpenProcess(
            win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid
        )
        if not h_process:
            return None
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = ctypes.wintypes.DWORD(1024)
            if ctypes.windll.kernel32.QueryFullProcessImageNameW(
                h_process, 0, buf, ctypes.byref(size)
            ):
                return buf.value
            return None
        finally:
            ctypes.windll.kernel32.CloseHandle(h_process)
    except Exception:
        return None


def is_fullscreen(hwnd: int) -> bool:
    """Check if a window is in fullscreen exclusive mode.

    Detects WS_POPUP without WS_CAPTION where the window rect
    matches the full monitor rect.

    Args:
        hwnd: Win32 window handle.

    Returns:
        True if the window appears to be fullscreen.
    """
    style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
    if not (style & win32con.WS_POPUP) or (style & win32con.WS_CAPTION):
        return False

    try:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    except Exception:
        return False

    screen_w = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    screen_h = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)

    return left <= 0 and top <= 0 and right >= screen_w and bottom >= screen_h


def is_elevated(hwnd: int) -> bool:
    """Check if a window's owning process is running elevated (admin).

    Uses OpenProcessToken and GetTokenInformation to compare
    integrity levels.

    Args:
        hwnd: Win32 window handle.

    Returns:
        True if the process is elevated and cannot be moved by
        a non-elevated ZoneSnap process. Returns False if the
        check fails (err on the side of attempting the snap).
    """
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        h_process = ctypes.windll.kernel32.OpenProcess(
            win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid
        )
        if not h_process:
            return False

        try:
            return _check_elevated_token(h_process)
        finally:
            ctypes.windll.kernel32.CloseHandle(h_process)
    except Exception:
        return False


def _is_maximised(hwnd: int) -> bool:
    """Check if a window is maximised via GetWindowPlacement."""
    try:
        placement = win32gui.GetWindowPlacement(hwnd)
        return bool(placement[1] == win32con.SW_SHOWMAXIMIZED)
    except Exception:
        return False


def _check_elevated_token(h_process: int) -> bool:
    """Check the token elevation of an opened process handle."""
    TOKEN_QUERY = 0x0008  # noqa: N806
    TokenElevation = 20  # noqa: N806

    h_token = ctypes.wintypes.HANDLE()
    if not ctypes.windll.advapi32.OpenProcessToken(h_process, TOKEN_QUERY, ctypes.byref(h_token)):
        return False

    try:
        elevation = ctypes.c_ulong()
        size = ctypes.c_ulong()
        if not ctypes.windll.advapi32.GetTokenInformation(
            h_token,
            TokenElevation,
            ctypes.byref(elevation),
            ctypes.sizeof(elevation),
            ctypes.byref(size),
        ):
            return False
        return elevation.value != 0
    finally:
        ctypes.windll.kernel32.CloseHandle(h_token)
