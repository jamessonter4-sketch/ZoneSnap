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
from src.platform.window_manager import get_process_exe, is_elevated, is_fullscreen, move_window

log = logging.getLogger(__name__)

# Callback type for snap notifications
SnapCallback = Callable[[str, str, str], None]  # (title, zone_name, detail)
# Callback for recording snap (exe_path, layout_name, zone_name)
SnapRecordCallback = Callable[[str, str, str], None]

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
    6. Pressing 1-9 sends the foreground window to the corresponding zone.
    """

    def __init__(self, layout: Layout) -> None:
        """Initialise the overlay with the given layout.

        Args:
            layout: The active layout whose zones to display.
        """
        super().__init__()
        self._layout = layout
        self._highlighted_zone: Zone | None = None
        self._span_zones: list[Zone] = []  # zones collected during Ctrl+Shift drag
        self._snap_active: bool = False
        self._ctrl_span: bool = False  # True when Ctrl is held for spanning
        self._drag_hwnd: int = 0
        self._work_area: Rect = get_work_area()
        self._on_snap: SnapCallback | None = None
        self._on_snap_record: SnapRecordCallback | None = None
        self._number_keys_down: set[int] = set()  # track pressed number keys for edge detection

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
        self._ctrl_span = False
        self._drag_hwnd = 0
        self._highlighted_zone = None
        self._span_zones = []
        self.show()
        self._apply_click_through()
        self._poll_timer.start(_POLL_INTERVAL_MS)

    def hide_overlay(self) -> None:
        """Hide the overlay. Snapped windows remain in position."""
        self._poll_timer.stop()
        self._snap_active = False
        self._ctrl_span = False
        self._drag_hwnd = 0
        self._highlighted_zone = None
        self._span_zones = []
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

    def set_snap_record_callback(self, callback: SnapRecordCallback) -> None:
        """Set a callback to record successful snaps for per-app memory.

        Args:
            callback: Called with (exe_path, layout_name, zone_name).
        """
        self._on_snap_record = callback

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

        span_names = {z.name for z in self._span_zones}
        for zone in self._layout.zones:
            highlighted = (
                self._highlighted_zone is not None and zone.name == self._highlighted_zone.name
            ) or zone.name in span_names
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

        # Number keys 1-9: snap foreground window to zone by index (rising edge only)
        current_numbers: set[int] = set()
        for num in range(1, 10):
            vk = 0x30 + num  # VK_1=0x31 .. VK_9=0x39
            if win32api.GetAsyncKeyState(vk) & 0x8000:
                current_numbers.add(num)
                if num not in self._number_keys_down:
                    self._snap_to_zone_by_index(num - 1)
        self._number_keys_down = current_numbers

        shift_held = bool(win32api.GetAsyncKeyState(win32con.VK_SHIFT) & 0x8000)
        ctrl_held = bool(win32api.GetAsyncKeyState(win32con.VK_CONTROL) & 0x8000)
        lbutton_down = bool(win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000)
        cursor_x, cursor_y = win32api.GetCursorPos()

        if shift_held and lbutton_down:
            if not self._snap_active:
                self._enter_snap_mode()
                self._ctrl_span = ctrl_held
                self._span_zones = []

            zone = hit_test(cursor_x, cursor_y, self._layout.zones)

            if self._ctrl_span or ctrl_held:
                self._ctrl_span = True
                # In span mode, accumulate zones the cursor passes over
                if zone is not None and zone.name not in {z.name for z in self._span_zones}:
                    self._span_zones.append(zone)
                    self.update()
                self._highlighted_zone = zone
            else:
                # Normal single-zone mode
                if zone != self._highlighted_zone:
                    self._highlighted_zone = zone
                    self.update()

        elif self._snap_active:
            # Mouse button released → commit snap; Shift released → cancel
            should_snap = not lbutton_down
            if should_snap and self._drag_hwnd:
                if self._ctrl_span and len(self._span_zones) > 1:
                    self._snap_window_to_span(self._drag_hwnd, self._span_zones)
                elif self._highlighted_zone:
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
        self._ctrl_span = False
        self._drag_hwnd = 0
        needs_update = self._highlighted_zone is not None or len(self._span_zones) > 0
        self._highlighted_zone = None
        self._span_zones = []
        if needs_update:
            self.update()

    def _snap_to_zone_by_index(self, index: int) -> None:
        """Snap the foreground window to a zone by its index (0-based)."""
        zones_by_index = sorted(self._layout.zones, key=lambda z: z.index)
        if index >= len(zones_by_index):
            return
        zone = zones_by_index[index]
        hwnd = win32gui.GetForegroundWindow()
        own_hwnd = int(self.winId())
        if hwnd == own_hwnd:
            return
        self._snap_window(hwnd, zone)

    def _snap_window_to_span(self, hwnd: int, zones: list[Zone]) -> None:
        """Snap a window to the bounding rect of multiple zones."""
        if not zones:
            return
        x1 = min(z.rect.x for z in zones)
        y1 = min(z.rect.y for z in zones)
        x2 = max(z.rect.right for z in zones)
        y2 = max(z.rect.bottom for z in zones)
        span_name = " + ".join(z.name for z in zones)
        try:
            span_rect = Rect(x1, y1, x2 - x1, y2 - y1)
        except ValueError:
            return
        span_zone = Zone(name=span_name, rect=span_rect)
        self._snap_window(hwnd, span_zone)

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

            # Record for per-app zone memory
            if self._on_snap_record:
                exe = get_process_exe(hwnd)
                if exe:
                    self._on_snap_record(exe, self._layout.name, zone.name)

        except Exception:
            log.exception("Failed to snap window %s to zone '%s'", hwnd, zone.name)
