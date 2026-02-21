"""Tests for src/platform/window_manager.py — mocked Win32 calls.

Tests the logic paths with mocked pywin32/ctypes calls so they
run without a real desktop environment.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import win32con

from src.core.models import Rect
from src.platform.window_manager import (
    WindowInfo,
    get_extended_frame_bounds,
    get_window_rect,
    is_fullscreen,
    move_window,
)


class TestGetWindowRect:
    @patch("src.platform.window_manager.win32gui")
    def test_returns_rect(self, mock_gui: MagicMock) -> None:
        mock_gui.GetWindowRect.return_value = (100, 200, 500, 600)
        rect = get_window_rect(12345)
        assert rect == Rect(100, 200, 400, 400)
        mock_gui.GetWindowRect.assert_called_once_with(12345)


class TestGetExtendedFrameBounds:
    @patch("src.platform.window_manager.get_window_rect")
    @patch("src.platform.window_manager._dwmapi")
    def test_falls_back_on_dwm_failure(
        self, mock_dwm: MagicMock, mock_get_rect: MagicMock
    ) -> None:
        mock_dwm.DwmGetWindowAttribute.return_value = -1  # failure HRESULT
        mock_get_rect.return_value = Rect(100, 100, 400, 400)
        rect = get_extended_frame_bounds(12345)
        assert rect == Rect(100, 100, 400, 400)


class TestMoveWindow:
    @patch("src.platform.window_manager.get_extended_frame_bounds")
    @patch("src.platform.window_manager.get_window_rect")
    @patch("src.platform.window_manager.win32gui")
    @patch("src.platform.window_manager._is_maximised")
    def test_restores_minimised_window(
        self,
        mock_max: MagicMock,
        mock_gui: MagicMock,
        mock_raw: MagicMock,
        mock_efb: MagicMock,
    ) -> None:
        mock_gui.IsIconic.return_value = True
        mock_max.return_value = False
        # No DWM borders (raw == visible)
        mock_raw.return_value = Rect(0, 0, 300, 300)
        mock_efb.side_effect = [
            Rect(0, 0, 300, 300),  # first call: compute borders
            Rect(100, 100, 500, 500),  # second call: read-back after move
        ]

        target = Rect(100, 100, 500, 500)
        result = move_window(12345, target)

        mock_gui.ShowWindow.assert_called_once_with(12345, win32con.SW_RESTORE)
        assert result == Rect(100, 100, 500, 500)

    @patch("src.platform.window_manager.get_extended_frame_bounds")
    @patch("src.platform.window_manager.get_window_rect")
    @patch("src.platform.window_manager.win32gui")
    @patch("src.platform.window_manager._is_maximised")
    def test_compensates_dwm_borders(
        self,
        mock_max: MagicMock,
        mock_gui: MagicMock,
        mock_raw: MagicMock,
        mock_efb: MagicMock,
    ) -> None:
        mock_gui.IsIconic.return_value = False
        mock_max.return_value = False
        # Simulate 7px invisible borders on left/right, 0 on top, 7 on bottom
        mock_raw.return_value = Rect(93, 0, 314, 307)  # raw includes borders
        mock_efb.side_effect = [
            Rect(100, 0, 300, 300),  # visible (7px cropped on left/right/bottom)
            Rect(0, 0, 2560, 1392),  # read-back
        ]

        target = Rect(0, 0, 2560, 1392)
        move_window(12345, target)

        # SetWindowPos should expand by border offsets
        call_args = mock_gui.SetWindowPos.call_args
        pos_args = call_args[0]
        # hwnd, HWND_TOP, x, y, w, h, flags
        set_x, set_y, set_w, set_h = pos_args[2], pos_args[3], pos_args[4], pos_args[5]
        assert set_x == 0 - 7   # target.x - border_left
        assert set_y == 0       # target.y - border_top (0)
        assert set_w == 2560 + 7 + 7  # target.width + border_left + border_right
        assert set_h == 1392 + 0 + 7  # target.height + border_top + border_bottom


class TestIsFullscreen:
    @patch("src.platform.window_manager.win32api")
    @patch("src.platform.window_manager.win32gui")
    def test_popup_covering_screen_is_fullscreen(
        self, mock_gui: MagicMock, mock_api: MagicMock
    ) -> None:
        mock_gui.GetWindowLong.return_value = win32con.WS_POPUP
        mock_gui.GetWindowRect.return_value = (0, 0, 5120, 1440)
        mock_api.GetSystemMetrics.side_effect = lambda m: {
            win32con.SM_CXSCREEN: 5120,
            win32con.SM_CYSCREEN: 1440,
        }[m]
        assert is_fullscreen(12345) is True

    @patch("src.platform.window_manager.win32gui")
    def test_captioned_window_is_not_fullscreen(
        self, mock_gui: MagicMock
    ) -> None:
        mock_gui.GetWindowLong.return_value = (
            win32con.WS_POPUP | win32con.WS_CAPTION
        )
        assert is_fullscreen(12345) is False

    @patch("src.platform.window_manager.win32gui")
    def test_normal_window_is_not_fullscreen(
        self, mock_gui: MagicMock
    ) -> None:
        mock_gui.GetWindowLong.return_value = (
            win32con.WS_OVERLAPPEDWINDOW
        )
        assert is_fullscreen(12345) is False

    @patch("src.platform.window_manager.win32api")
    @patch("src.platform.window_manager.win32gui")
    def test_popup_not_covering_screen(
        self, mock_gui: MagicMock, mock_api: MagicMock
    ) -> None:
        mock_gui.GetWindowLong.return_value = win32con.WS_POPUP
        mock_gui.GetWindowRect.return_value = (100, 100, 800, 600)
        mock_api.GetSystemMetrics.side_effect = lambda m: {
            win32con.SM_CXSCREEN: 5120,
            win32con.SM_CYSCREEN: 1440,
        }[m]
        assert is_fullscreen(12345) is False


class TestWindowInfo:
    def test_dataclass_fields(self) -> None:
        info = WindowInfo(
            hwnd=1,
            title="Notepad",
            class_name="Notepad",
            rect=Rect(0, 0, 800, 600),
            is_visible=True,
            is_minimised=False,
            is_maximised=False,
            pid=1234,
        )
        assert info.title == "Notepad"
        assert info.rect.width == 800
        assert info.pid == 1234
