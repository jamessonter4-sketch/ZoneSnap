"""Tests for src/platform/system_info.py — mocked Win32 calls."""

from __future__ import annotations

import ctypes.wintypes
from unittest.mock import MagicMock, patch

import win32con

from src.core.models import Rect
from src.platform.system_info import (
    get_screen_resolution,
    get_taskbar_height,
    get_work_area,
)


class TestGetWorkArea:
    @patch("src.platform.system_info.ctypes")
    def test_returns_rect_from_system_params(self, mock_ctypes: MagicMock) -> None:
        # Simulate SPI_GETWORKAREA filling RECT(0, 0, 5120, 1392)
        mock_rect = ctypes.wintypes.RECT()
        mock_rect.left = 0
        mock_rect.top = 0
        mock_rect.right = 5120
        mock_rect.bottom = 1392
        mock_ctypes.wintypes.RECT.return_value = mock_rect
        mock_ctypes.byref.return_value = None
        mock_ctypes.windll.user32.SystemParametersInfoW.return_value = 1

        rect = get_work_area()
        assert rect == Rect(0, 0, 5120, 1392)


class TestGetScreenResolution:
    @patch("src.platform.system_info.win32api")
    def test_returns_width_height(self, mock_api: MagicMock) -> None:
        mock_api.GetSystemMetrics.side_effect = lambda m: {
            win32con.SM_CXSCREEN: 5120,
            win32con.SM_CYSCREEN: 1440,
        }[m]
        assert get_screen_resolution() == (5120, 1440)


class TestGetTaskbarHeight:
    @patch("src.platform.system_info.get_work_area")
    @patch("src.platform.system_info.get_screen_resolution")
    def test_calculates_from_screen_and_work_area(
        self,
        mock_res: MagicMock,
        mock_wa: MagicMock,
    ) -> None:
        mock_res.return_value = (5120, 1440)
        mock_wa.return_value = Rect(0, 0, 5120, 1392)
        assert get_taskbar_height() == 48

    @patch("src.platform.system_info.get_work_area")
    @patch("src.platform.system_info.get_screen_resolution")
    def test_zero_when_no_taskbar(
        self,
        mock_res: MagicMock,
        mock_wa: MagicMock,
    ) -> None:
        mock_res.return_value = (1920, 1080)
        mock_wa.return_value = Rect(0, 0, 1920, 1080)
        assert get_taskbar_height() == 0
