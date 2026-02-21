"""Global hotkey registration for ZoneSnap.

Registers system-wide hotkeys via Win32 RegisterHotKey so the overlay
can be toggled from any application.

This module depends on pywin32. It must NOT import from src/ui/.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


# Hotkey ID constants
HOTKEY_OVERLAY_TOGGLE: int = 1


def parse_hotkey_string(hotkey: str) -> tuple[int, int]:
    """Parse a human-readable hotkey string into Win32 modifiers and virtual key.

    Supported format: "Ctrl+Alt+Z", "Ctrl+Shift+F1", etc.

    Args:
        hotkey: Human-readable hotkey string.

    Returns:
        Tuple of (modifier_flags, virtual_key_code) for RegisterHotKey.

    Raises:
        ValueError: If the hotkey string is malformed or uses unsupported keys.
    """
    ...


def register_hotkey(
    hwnd: int, hotkey_id: int, modifiers: int, vk: int
) -> bool:
    """Register a global hotkey with the OS.

    Args:
        hwnd: Window handle to receive WM_HOTKEY messages.
        hotkey_id: Application-defined hotkey identifier.
        modifiers: Combination of MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN.
        vk: Virtual key code.

    Returns:
        True if registration succeeded, False if the hotkey is already taken.
    """
    ...


def unregister_hotkey(hwnd: int, hotkey_id: int) -> None:
    """Unregister a previously registered global hotkey.

    Args:
        hwnd: Window handle used during registration.
        hotkey_id: The hotkey identifier to unregister.
    """
    ...


def is_modifier_pressed(modifier: str) -> bool:
    """Check if a modifier key is currently held down.

    Used to detect Shift during drag for snap mode activation.

    Args:
        modifier: One of "Shift", "Ctrl", "Alt".

    Returns:
        True if the modifier key is currently pressed.
    """
    ...
