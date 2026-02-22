"""Global hotkey registration for ZoneSnap.

Registers system-wide hotkeys via Win32 RegisterHotKey so the overlay
can be toggled from any application.

This module depends on pywin32. It must NOT import from src/ui/.
"""

from __future__ import annotations

import ctypes
import logging

import win32api
import win32con

log = logging.getLogger(__name__)

# Hotkey ID constants
HOTKEY_OVERLAY_TOGGLE: int = 1
HOTKEY_ZONE_PREV: int = 2
HOTKEY_ZONE_NEXT: int = 3

# Modifier name → Win32 MOD_ flag
_MOD_MAP: dict[str, int] = {
    "ctrl": win32con.MOD_CONTROL,
    "alt": win32con.MOD_ALT,
    "shift": win32con.MOD_SHIFT,
    "win": win32con.MOD_WIN,
}

# Key name → Win32 virtual key code
_VK_MAP: dict[str, int] = {
    **{chr(c).lower(): c for c in range(ord("A"), ord("Z") + 1)},  # a-z → VK_A..VK_Z
    **{str(n): 0x30 + n for n in range(10)},  # 0-9
    **{f"f{n}": win32con.VK_F1 + n - 1 for n in range(1, 25)},  # F1-F24
    "space": win32con.VK_SPACE,
    "enter": win32con.VK_RETURN,
    "return": win32con.VK_RETURN,
    "tab": win32con.VK_TAB,
    "escape": win32con.VK_ESCAPE,
    "esc": win32con.VK_ESCAPE,
    "delete": win32con.VK_DELETE,
    "insert": win32con.VK_INSERT,
    "home": win32con.VK_HOME,
    "end": win32con.VK_END,
    "pageup": win32con.VK_PRIOR,
    "pagedown": win32con.VK_NEXT,
    "up": win32con.VK_UP,
    "down": win32con.VK_DOWN,
    "left": win32con.VK_LEFT,
    "right": win32con.VK_RIGHT,
}

# Modifier name → virtual key code (for is_modifier_pressed)
_MODIFIER_VK: dict[str, int] = {
    "shift": win32con.VK_SHIFT,
    "ctrl": win32con.VK_CONTROL,
    "alt": win32con.VK_MENU,
}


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
    parts = [p.strip() for p in hotkey.split("+")]
    if len(parts) < 2:
        raise ValueError(f"Hotkey must have at least one modifier and a key: '{hotkey}'")

    modifiers = 0
    key_part = parts[-1].lower()
    mod_parts = parts[:-1]

    for mod in mod_parts:
        mod_lower = mod.lower()
        if mod_lower not in _MOD_MAP:
            raise ValueError(f"Unknown modifier '{mod}' in hotkey '{hotkey}'")
        modifiers |= _MOD_MAP[mod_lower]

    if key_part not in _VK_MAP:
        raise ValueError(f"Unknown key '{parts[-1]}' in hotkey '{hotkey}'")

    return (modifiers, _VK_MAP[key_part])


def register_hotkey(hwnd: int, hotkey_id: int, modifiers: int, vk: int) -> bool:
    """Register a global hotkey with the OS.

    Args:
        hwnd: Window handle to receive WM_HOTKEY messages.
        hotkey_id: Application-defined hotkey identifier.
        modifiers: Combination of MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN.
        vk: Virtual key code.

    Returns:
        True if registration succeeded, False if the hotkey is already taken.
    """
    try:
        result = ctypes.windll.user32.RegisterHotKey(hwnd, hotkey_id, modifiers, vk)
        if not result:
            log.warning(
                "Failed to register hotkey id=%d (may already be taken)",
                hotkey_id,
            )
            return False
        return True
    except Exception:
        log.exception("Error registering hotkey id=%d", hotkey_id)
        return False


def unregister_hotkey(hwnd: int, hotkey_id: int) -> None:
    """Unregister a previously registered global hotkey.

    Args:
        hwnd: Window handle used during registration.
        hotkey_id: The hotkey identifier to unregister.
    """
    try:
        ctypes.windll.user32.UnregisterHotKey(hwnd, hotkey_id)
    except Exception:
        log.debug("Failed to unregister hotkey id=%d", hotkey_id)


def is_modifier_pressed(modifier: str) -> bool:
    """Check if a modifier key is currently held down.

    Used to detect Shift during drag for snap mode activation.

    Args:
        modifier: One of "Shift", "Ctrl", "Alt".

    Returns:
        True if the modifier key is currently pressed.
    """
    vk = _MODIFIER_VK.get(modifier.lower())
    if vk is None:
        return False
    state = win32api.GetAsyncKeyState(vk)
    return bool(state & 0x8000)
