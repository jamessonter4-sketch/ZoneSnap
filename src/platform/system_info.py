"""System information queries for ZoneSnap.

Retrieves display geometry, work area, and process information
via Win32 API calls.

This module depends on pywin32 and ctypes. It must NOT import from src/ui/.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes

import win32api
import win32con

from src.core.models import Rect


def get_work_area() -> Rect:
    """Get the usable screen rectangle excluding the taskbar.

    Uses SystemParametersInfo with SPI_GETWORKAREA. Never hardcodes
    taskbar size.

    Returns:
        Rect representing the usable desktop area.
    """
    work_rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(
        win32con.SPI_GETWORKAREA, 0, ctypes.byref(work_rect), 0
    )
    return Rect(
        x=work_rect.left,
        y=work_rect.top,
        width=work_rect.right - work_rect.left,
        height=work_rect.bottom - work_rect.top,
    )


def get_screen_resolution() -> tuple[int, int]:
    """Get the full screen resolution in pixels.

    Returns:
        Tuple of (width, height).
    """
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    return (width, height)


def get_taskbar_height() -> int:
    """Calculate taskbar height from screen resolution and work area.

    Returns:
        Taskbar height in pixels.
    """
    _, screen_h = get_screen_resolution()
    work = get_work_area()
    return screen_h - work.height
