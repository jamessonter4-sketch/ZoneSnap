"""System information queries for ZoneSnap.

Retrieves display geometry, work area, and process information
via Win32 API calls.

This module depends on pywin32 and ctypes. It must NOT import from src/ui/.
"""

from __future__ import annotations

from src.core.models import Rect


def get_work_area() -> Rect:
    """Get the usable screen rectangle excluding the taskbar.

    Uses SystemParametersInfo with SPI_GETWORKAREA. Never hardcodes
    taskbar size.

    Returns:
        Rect representing the usable desktop area.
    """
    ...


def get_screen_resolution() -> tuple[int, int]:
    """Get the full screen resolution in pixels.

    Returns:
        Tuple of (width, height).
    """
    ...


def get_taskbar_height() -> int:
    """Calculate taskbar height from screen resolution and work area.

    Returns:
        Taskbar height in pixels.
    """
    ...
