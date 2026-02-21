"""Zone overlay window for ZoneSnap.

Displays a full-screen, translucent, topmost overlay showing zone boundaries
and labels. Handles cursor tracking during Shift+drag for zone hit-testing
and triggers window snapping on drop.

Visual style:
- Background: rgba(20, 20, 30, 0.7)
- Zone borders: light colour, 2px
- Zone labels: clean sans-serif, centred in each zone
- Highlighted zone: brighter border + subtle fill change
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import win32api
import win32con
import win32gui
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from src.core.geometry import hit_test
from src.core.models import Layout, Rect, Zone
from src.platform.system_info import get_work_area
from src.platform.window_manager import is_elevated, is_fullscreen, move_window

log = logging.getLogger(__name__)

# Callback type for snap notifications
SnapCallback = Callable[[str, str, str], None]  # (title, zone_name, detail)

# Visual constants
_BG_COLOR = QColor(20, 20, 30, 178)
_ZONE_BORDER_COLOR = QColor(180, 180, 200)
_ZONE_BORDER_WIDTH = 2
_ZONE_HIGHLIGHT_FILL = QColor(80, 120, 200, 60)
_ZONE_HIGHLIGHT_BORDER = QColor(120, 160, 255)
_ZONE_LABEL_COLOR = QColor(200, 200, 220)
_ZONE_LABEL_FONT_SIZE = 16

# Polling interval for cursor/modifier tracking (~60 fps)
_POLL_INTERVAL_MS = 16


class ZoneOverlay(QWidget):
    """Full-screen overlay that shows zones and handles snap interactions.

    Lifecycle:
    1. Created once at app startup (hidden).
    2. Shown/hidden via hotkey toggle or tray menu.
    3. While visible, a polling timer tracks cursor position and modifier state.
    4. Shift + left-button drag activates snap mode: zones highlight under cursor.
    5. On mouse release in a zone, the dragged window snaps to zone bounds.
    """

    def __init__(self, layout: Layout) -> None:
        """Initialise the overlay with the given layout.

        Args:
            layout: The active layout whose zones to display.
        """
        super().__init__()
        self._layout = layout
        self._highlighted_zone: Zone | None = None
        self._snap_active: bool = False
        self._drag_hwnd: int = 0
        self._work_area: Rect = get_work_area()
        self._on_snap: SnapCallback | None = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll_cursor)

    def show_overlay(self) -> None:
        """Show the overlay on top of all windows.

        Covers the full work area, sets click-through, and starts cursor polling.
        """
        self._work_area = get_work_area()
        self.setGeometry(
            self._work_area.x,
            self._work_area.y,
            self._work_area.width,
            self._work_area.height,
        )
        self._snap_active = False
        self._drag_hwnd = 0
        self._highlighted_zone = None
        self.show()
        self._apply_click_through()
        self._poll_timer.start(_POLL_INTERVAL_MS)

    def hide_overlay(self) -> None:
        """Hide the overlay. Snapped windows remain in position."""
        self._poll_timer.stop()
        self._snap_active = False
        self._drag_hwnd = 0
        self._highlighted_zone = None
        self.hide()

    def toggle(self) -> None:
        """Toggle overlay visibility."""
        if self.isVisible():
            self.hide_overlay()
        else:
            self.show_overlay()

    def set_snap_callback(self, callback: SnapCallback) -> None:
        """Set a callback invoked after each snap attempt.

        Args:
            callback: Called with (window_title, zone_name, detail).
                      detail is "" on success, or a warning message.
        """
        self._on_snap = callback

    def update_layout(self, layout: Layout) -> None:
        """Switch to a different layout and redraw zones.

        Args:
            layout: The new layout to display.
        """
        self._layout = layout
        self.update()

    # -- Painting ----------------------------------------------------------

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Paint the overlay background, zone boundaries, and labels."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), _BG_COLOR)

        font = QFont("Segoe UI", _ZONE_LABEL_FONT_SIZE)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)

        for zone in self._layout.zones:
            highlighted = (
                self._highlighted_zone is not None and zone.name == self._highlighted_zone.name
            )
            self._paint_zone(painter, zone, highlighted)

        painter.end()

    def _paint_zone(self, painter: QPainter, zone: Zone, highlighted: bool) -> None:
        """Paint a single zone rectangle with border and centred label."""
        x = zone.rect.x - self._work_area.x
        y = zone.rect.y - self._work_area.y
        w = zone.rect.width
        h = zone.rect.height

        if highlighted:
            painter.fillRect(x, y, w, h, _ZONE_HIGHLIGHT_FILL)
            pen = QPen(_ZONE_HIGHLIGHT_BORDER, _ZONE_BORDER_WIDTH + 1)
        else:
            pen = QPen(_ZONE_BORDER_COLOR, _ZONE_BORDER_WIDTH)

        painter.setPen(pen)
        painter.drawRect(x, y, w, h)

        painter.setPen(_ZONE_LABEL_COLOR)
        painter.drawText(x, y, w, h, Qt.AlignmentFlag.AlignCenter, zone.name)

    # -- Click-through setup -----------------------------------------------

    def _apply_click_through(self) -> None:
        """Set WS_EX_TRANSPARENT so mouse events pass through the overlay."""
        hwnd = int(self.winId())
        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(
            hwnd,
            win32con.GWL_EXSTYLE,
            ex_style | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED,
        )

    # -- Cursor polling & snap mode ----------------------------------------

    def _poll_cursor(self) -> None:
        """Poll cursor position and modifier state for snap detection."""
        # Escape dismisses the overlay
        if win32api.GetAsyncKeyState(win32con.VK_ESCAPE) & 0x8000:
            self.hide_overlay()
            return

        shift_held = bool(win32api.GetAsyncKeyState(win32con.VK_SHIFT) & 0x8000)
        lbutton_down = bool(win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000)
        cursor_x, cursor_y = win32api.GetCursorPos()

        if shift_held and lbutton_down:
            if not self._snap_active:
                self._enter_snap_mode()
            zone = hit_test(cursor_x, cursor_y, self._layout.zones)
            if zone != self._highlighted_zone:
                self._highlighted_zone = zone
                self.update()

        elif self._snap_active:
            # Mouse button released → commit snap; Shift released → cancel
            should_snap = not lbutton_down
            if should_snap and self._drag_hwnd and self._highlighted_zone:
                self._snap_window(self._drag_hwnd, self._highlighted_zone)
            self._exit_snap_mode()

    def _enter_snap_mode(self) -> None:
        """Record the window being dragged when snap mode activates."""
        self._snap_active = True
        self._drag_hwnd = win32gui.GetForegroundWindow()
        # Don't snap our own overlay window
        own_hwnd = int(self.winId())
        if self._drag_hwnd == own_hwnd:
            self._drag_hwnd = 0

    def _exit_snap_mode(self) -> None:
        """Reset snap state and clear highlight."""
        self._snap_active = False
        self._drag_hwnd = 0
        if self._highlighted_zone is not None:
            self._highlighted_zone = None
            self.update()

    def _snap_window(self, hwnd: int, zone: Zone) -> None:
        """Move and resize a window to fill the given zone.

        Skips fullscreen and elevated windows with appropriate logging.
        Invokes the snap callback with result details.

        Args:
            hwnd: Win32 window handle of the window to snap.
            zone: Target zone to snap the window into.
        """
        try:
            title = win32gui.GetWindowText(hwnd) or "Unknown"

            if is_fullscreen(hwnd):
                log.debug("Skipping fullscreen window %s", hwnd)
                return

            if is_elevated(hwnd):
                log.warning("Cannot snap '%s' — running as administrator", title)
                if self._on_snap:
                    self._on_snap(title, zone.name, "Running as administrator")
                return

            actual = move_window(hwnd, zone.rect)
            log.info(
                "Snapped '%s' to zone '%s' (%dx%d)",
                title,
                zone.name,
                actual.width,
                actual.height,
            )

            # Check for min-size constraints
            detail = ""
            if (
                abs(actual.width - zone.rect.width) > 10
                or abs(actual.height - zone.rect.height) > 10
            ):
                detail = f"Constrained to {actual.width}x{actual.height}"

            if self._on_snap:
                self._on_snap(title, zone.name, detail)

        except Exception:
            log.exception("Failed to snap window %s to zone '%s'", hwnd, zone.name)
