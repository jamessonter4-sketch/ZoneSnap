"""Tests for src/platform/hotkeys.py — parse_hotkey_string (pure logic).

register_hotkey, unregister_hotkey, and is_modifier_pressed are thin
Win32 wrappers tested via manual testing. parse_hotkey_string is pure
logic and fully unit-testable.
"""

from __future__ import annotations

import pytest
import win32con

from src.platform.hotkeys import parse_hotkey_string


class TestParseHotkeyString:
    def test_ctrl_alt_z(self) -> None:
        mods, vk = parse_hotkey_string("Ctrl+Alt+Z")
        assert mods == win32con.MOD_CONTROL | win32con.MOD_ALT
        assert vk == ord("Z")

    def test_ctrl_shift_f1(self) -> None:
        mods, vk = parse_hotkey_string("Ctrl+Shift+F1")
        assert mods == win32con.MOD_CONTROL | win32con.MOD_SHIFT
        assert vk == win32con.VK_F1

    def test_alt_f4(self) -> None:
        mods, vk = parse_hotkey_string("Alt+F4")
        assert mods == win32con.MOD_ALT
        assert vk == win32con.VK_F4

    def test_ctrl_shift_alt_a(self) -> None:
        mods, vk = parse_hotkey_string("Ctrl+Shift+Alt+A")
        expected = win32con.MOD_CONTROL | win32con.MOD_SHIFT | win32con.MOD_ALT
        assert mods == expected
        assert vk == ord("A")

    def test_case_insensitive_modifiers(self) -> None:
        mods1, vk1 = parse_hotkey_string("ctrl+alt+Z")
        mods2, vk2 = parse_hotkey_string("CTRL+ALT+Z")
        assert mods1 == mods2
        assert vk1 == vk2

    def test_case_insensitive_key(self) -> None:
        _, vk1 = parse_hotkey_string("Ctrl+z")
        _, vk2 = parse_hotkey_string("Ctrl+Z")
        assert vk1 == vk2

    def test_number_key(self) -> None:
        mods, vk = parse_hotkey_string("Ctrl+1")
        assert mods == win32con.MOD_CONTROL
        assert vk == 0x31  # VK for '1'

    def test_space_key(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Space")
        assert vk == win32con.VK_SPACE

    def test_escape_key(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Escape")
        assert vk == win32con.VK_ESCAPE

    def test_esc_alias(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Esc")
        assert vk == win32con.VK_ESCAPE

    def test_f12(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+F12")
        assert vk == win32con.VK_F12

    def test_win_modifier(self) -> None:
        mods, _ = parse_hotkey_string("Win+E")
        assert mods == win32con.MOD_WIN

    def test_whitespace_stripped(self) -> None:
        mods, vk = parse_hotkey_string("Ctrl + Alt + Z")
        assert mods == win32con.MOD_CONTROL | win32con.MOD_ALT
        assert vk == ord("Z")

    def test_no_modifier_raises(self) -> None:
        with pytest.raises(ValueError, match="at least one modifier"):
            parse_hotkey_string("Z")

    def test_unknown_modifier_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown modifier"):
            parse_hotkey_string("Super+Z")

    def test_unknown_key_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown key"):
            parse_hotkey_string("Ctrl+BogusKey")

    def test_empty_string_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_hotkey_string("")

    def test_arrow_keys(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Up")
        assert vk == win32con.VK_UP

    def test_enter_key(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Enter")
        assert vk == win32con.VK_RETURN

    def test_return_alias(self) -> None:
        _, vk = parse_hotkey_string("Ctrl+Return")
        assert vk == win32con.VK_RETURN
