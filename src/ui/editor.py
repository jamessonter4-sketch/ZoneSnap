"""Zone editor for ZoneSnap.

Provides a scaled canvas (~800x220px) representing the 5120x1392 usable
screen area. Users can draw, resize, and delete zones with the mouse.

Features:
- Click-and-drag to draw new zones
- Drag zone edges/corners to resize
- Right-click or Delete key to remove a zone
- Overlap prevention with visual warning
- Save/load/rename/delete layouts
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.geometry import find_overlapping_pairs
from src.core.models import Layout, Rect, Zone

log = logging.getLogger(__name__)

# Canvas dimensions representing the screen
CANVAS_WIDTH = 800
CANVAS_HEIGHT = 220

# Minimum zone size in screen pixels
_MIN_ZONE_PX = 100

# Handle size for resize in canvas pixels
_HANDLE_SIZE = 8

# Visual constants
_CANVAS_BG = QColor(40, 40, 55)
_ZONE_FILL = QColor(60, 80, 120, 100)
_ZONE_BORDER = QColor(180, 180, 200)
_ZONE_SELECTED_BORDER = QColor(120, 160, 255)
_ZONE_OVERLAP_FILL = QColor(200, 60, 60, 80)
_ZONE_LABEL_COLOR = QColor(200, 200, 220)
_HANDLE_COLOR = QColor(120, 160, 255)
_DRAW_PREVIEW_FILL = QColor(80, 120, 200, 60)
_DRAW_PREVIEW_BORDER = QColor(120, 160, 255)


class _CanvasWidget(QWidget):
    """Scaled canvas for drawing and editing zones."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._screen_w = screen_width
        self._screen_h = screen_height
        self._scale_x = CANVAS_WIDTH / screen_width
        self._scale_y = CANVAS_HEIGHT / screen_height

        self.zones: list[Zone] = []
        self.selected_index: int = -1

        # Interaction state
        self._mode: str = "idle"  # idle, drawing, moving, resizing
        self._drag_start: QPoint | None = None
        self._drag_current: QPoint | None = None
        self._resize_edge: str = ""  # combination of t/b/l/r
        self._move_offset: QPoint = QPoint(0, 0)
        self._overlap_pairs: list[tuple[int, int]] = []

        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # -- Coordinate conversion ------------------------------------------------

    def screen_to_canvas(self, sx: int, sy: int) -> tuple[int, int]:
        """Convert screen coordinates to canvas coordinates."""
        return int(sx * self._scale_x), int(sy * self._scale_y)

    def canvas_to_screen(self, cx: int, cy: int) -> tuple[int, int]:
        """Convert canvas coordinates to screen coordinates."""
        return int(cx / self._scale_x), int(cy / self._scale_y)

    def _zone_canvas_rect(self, zone: Zone) -> QRect:
        """Get the canvas-space QRect for a zone."""
        cx, cy = self.screen_to_canvas(zone.rect.x, zone.rect.y)
        cw = int(zone.rect.width * self._scale_x)
        ch = int(zone.rect.height * self._scale_y)
        return QRect(cx, cy, cw, ch)

    # -- Overlap detection ----------------------------------------------------

    def _update_overlaps(self) -> None:
        """Recompute which zone pairs overlap."""
        pairs = find_overlapping_pairs(self.zones)
        indices: list[tuple[int, int]] = []
        for a, b in pairs:
            ia = next((i for i, z in enumerate(self.zones) if z is a), -1)
            ib = next((i for i, z in enumerate(self.zones) if z is b), -1)
            if ia >= 0 and ib >= 0:
                indices.append((ia, ib))
        self._overlap_pairs = indices

    def _is_overlapping(self, index: int) -> bool:
        """Check if a zone at *index* participates in any overlap."""
        return any(index in (a, b) for a, b in self._overlap_pairs)

    # -- Hit testing ----------------------------------------------------------

    def _zone_at(self, pos: QPoint) -> int:
        """Return index of zone under canvas position, or -1."""
        for i in range(len(self.zones) - 1, -1, -1):
            if self._zone_canvas_rect(self.zones[i]).contains(pos):
                return i
        return -1

    def _handle_at(self, pos: QPoint) -> str:
        """Return resize edge string for the handle at canvas position."""
        if self.selected_index < 0:
            return ""
        rect = self._zone_canvas_rect(self.zones[self.selected_index])
        hs = _HANDLE_SIZE
        edge = ""
        if abs(pos.y() - rect.top()) <= hs:
            edge += "t"
        elif abs(pos.y() - rect.bottom()) <= hs:
            edge += "b"
        if abs(pos.x() - rect.left()) <= hs:
            edge += "l"
        elif abs(pos.x() - rect.right()) <= hs:
            edge += "r"
        return edge

    # -- Mouse events ---------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Handle mouse press: select, start resize, start draw, or context menu."""
        pos = event.position().toPoint()

        if event.button() == Qt.MouseButton.RightButton:
            idx = self._zone_at(pos)
            if idx >= 0:
                self._delete_zone(idx)
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        # Check resize handle on selected zone
        edge = self._handle_at(pos)
        if edge:
            self._mode = "resizing"
            self._resize_edge = edge
            self._drag_start = pos
            return

        # Check click on existing zone (select or start move)
        idx = self._zone_at(pos)
        if idx >= 0:
            self.selected_index = idx
            self._mode = "moving"
            cr = self._zone_canvas_rect(self.zones[idx])
            self._move_offset = QPoint(pos.x() - cr.x(), pos.y() - cr.y())
            self._drag_start = pos
            self.update()
            return

        # Start drawing a new zone
        self.selected_index = -1
        self._mode = "drawing"
        self._drag_start = pos
        self._drag_current = pos
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Handle mouse move: update drag preview or resize."""
        pos = event.position().toPoint()

        if self._mode == "drawing":
            self._drag_current = pos
            self.update()
            return

        if self._mode == "moving" and self._drag_start is not None:
            self._move_zone(pos)
            return

        if self._mode == "resizing" and self._drag_start is not None:
            self._resize_zone(pos)
            return

        # Update cursor for resize handles
        edge = self._handle_at(pos)
        if edge in ("t", "b"):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif edge in ("l", "r"):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edge in ("tl", "br"):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif edge in ("tr", "bl"):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif self._zone_at(pos) >= 0:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Handle mouse release: finish drawing/moving/resizing."""
        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self._mode == "drawing" and self._drag_start and self._drag_current:
            self._finish_drawing()
        elif self._mode in ("moving", "resizing"):
            self._update_overlaps()

        self._mode = "idle"
        self._drag_start = None
        self._drag_current = None
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        """Handle Delete key to remove selected zone."""
        if event.key() == Qt.Key.Key_Delete and self.selected_index >= 0:
            self._delete_zone(self.selected_index)

    # -- Zone manipulation ----------------------------------------------------

    def _finish_drawing(self) -> None:
        """Create a new zone from the drawing rectangle."""
        assert self._drag_start is not None
        assert self._drag_current is not None

        x1, y1 = self._drag_start.x(), self._drag_start.y()
        x2, y2 = self._drag_current.x(), self._drag_current.y()

        # Normalise to top-left / bottom-right
        cx = min(x1, x2)
        cy = min(y1, y2)
        cw = abs(x2 - x1)
        ch = abs(y2 - y1)

        if cw < 10 or ch < 10:
            return  # Too small, ignore

        # Convert to screen coordinates
        sx, sy = self.canvas_to_screen(cx, cy)
        sw, sh = self.canvas_to_screen(cx + cw, cy + ch)
        sw -= sx
        sh -= sy

        # Clamp to screen bounds and enforce minimum
        sx = max(0, min(sx, self._screen_w - _MIN_ZONE_PX))
        sy = max(0, min(sy, self._screen_h - _MIN_ZONE_PX))
        sw = max(_MIN_ZONE_PX, min(sw, self._screen_w - sx))
        sh = max(_MIN_ZONE_PX, min(sh, self._screen_h - sy))

        # Auto-name
        index = len(self.zones)
        name = f"Zone {index + 1}"
        existing_names = {z.name for z in self.zones}
        counter = index + 1
        while name in existing_names:
            counter += 1
            name = f"Zone {counter}"

        try:
            rect = Rect(sx, sy, sw, sh)
        except ValueError:
            return

        zone = Zone(name=name, rect=rect, index=index)
        self.zones.append(zone)
        self.selected_index = len(self.zones) - 1
        self._update_overlaps()
        self.update()

    def _move_zone(self, pos: QPoint) -> None:
        """Move the selected zone to follow the cursor."""
        if self.selected_index < 0:
            return
        zone = self.zones[self.selected_index]
        cx = pos.x() - self._move_offset.x()
        cy = pos.y() - self._move_offset.y()
        sx, sy = self.canvas_to_screen(cx, cy)

        # Clamp to screen
        sx = max(0, min(sx, self._screen_w - zone.rect.width))
        sy = max(0, min(sy, self._screen_h - zone.rect.height))

        self.zones[self.selected_index] = Zone(
            name=zone.name,
            rect=Rect(sx, sy, zone.rect.width, zone.rect.height),
            index=zone.index,
        )
        self._update_overlaps()
        self.update()

    def _resize_zone(self, pos: QPoint) -> None:
        """Resize the selected zone by dragging an edge/corner."""
        if self.selected_index < 0:
            return
        zone = self.zones[self.selected_index]
        cr = self._zone_canvas_rect(zone)

        new_left = cr.left()
        new_top = cr.top()
        new_right = cr.right()
        new_bottom = cr.bottom()

        if "l" in self._resize_edge:
            new_left = min(pos.x(), new_right - 10)
        if "r" in self._resize_edge:
            new_right = max(pos.x(), new_left + 10)
        if "t" in self._resize_edge:
            new_top = min(pos.y(), new_bottom - 10)
        if "b" in self._resize_edge:
            new_bottom = max(pos.y(), new_top + 10)

        sx, sy = self.canvas_to_screen(new_left, new_top)
        sx2, sy2 = self.canvas_to_screen(new_right, new_bottom)
        sw = sx2 - sx
        sh = sy2 - sy

        # Clamp and enforce minimum
        sx = max(0, sx)
        sy = max(0, sy)
        sw = max(_MIN_ZONE_PX, min(sw, self._screen_w - sx))
        sh = max(_MIN_ZONE_PX, min(sh, self._screen_h - sy))

        try:
            rect = Rect(sx, sy, sw, sh)
        except ValueError:
            return

        self.zones[self.selected_index] = Zone(
            name=zone.name,
            rect=rect,
            index=zone.index,
        )
        self._update_overlaps()
        self.update()

    def _delete_zone(self, index: int) -> None:
        """Remove a zone by index."""
        if 0 <= index < len(self.zones):
            del self.zones[index]
            if self.selected_index >= len(self.zones):
                self.selected_index = len(self.zones) - 1
            elif self.selected_index == index:
                self.selected_index = -1
            self._update_overlaps()
            self.update()

    # -- Painting -------------------------------------------------------------

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Paint the canvas with zones, handles, and draw preview."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), _CANVAS_BG)

        # Draw grid lines every 1280px screen (every quarter)
        painter.setPen(QPen(QColor(60, 60, 80), 1, Qt.PenStyle.DotLine))
        for frac in (0.25, 0.5, 0.75):
            gx = int(CANVAS_WIDTH * frac)
            painter.drawLine(gx, 0, gx, CANVAS_HEIGHT)

        # Draw zones
        font = QFont("Segoe UI", 9)
        painter.setFont(font)

        for i, zone in enumerate(self.zones):
            cr = self._zone_canvas_rect(zone)
            is_selected = i == self.selected_index
            is_overlap = self._is_overlapping(i)

            # Fill
            fill = _ZONE_OVERLAP_FILL if is_overlap else _ZONE_FILL
            painter.fillRect(cr, fill)

            # Border
            border = _ZONE_SELECTED_BORDER if is_selected else _ZONE_BORDER
            pen_width = 2 if is_selected else 1
            painter.setPen(QPen(border, pen_width))
            painter.drawRect(cr)

            # Label
            painter.setPen(_ZONE_LABEL_COLOR)
            painter.drawText(cr, Qt.AlignmentFlag.AlignCenter, zone.name)

            # Resize handles on selected zone
            if is_selected:
                self._draw_handles(painter, cr)

        # Draw preview rect
        if self._mode == "drawing" and self._drag_start and self._drag_current:
            x1, y1 = self._drag_start.x(), self._drag_start.y()
            x2, y2 = self._drag_current.x(), self._drag_current.y()
            preview = QRect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
            painter.fillRect(preview, _DRAW_PREVIEW_FILL)
            painter.setPen(QPen(_DRAW_PREVIEW_BORDER, 2, Qt.PenStyle.DashLine))
            painter.drawRect(preview)

        painter.end()

    def _draw_handles(self, painter: QPainter, rect: QRect) -> None:
        """Draw resize handles at corners and edge midpoints."""
        painter.setBrush(_HANDLE_COLOR)
        painter.setPen(Qt.PenStyle.NoPen)
        hs = _HANDLE_SIZE
        points = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom()),
            (rect.center().x(), rect.top()),
            (rect.center().x(), rect.bottom()),
            (rect.left(), rect.center().y()),
            (rect.right(), rect.center().y()),
        ]
        for px, py in points:
            painter.drawRect(px - hs // 2, py - hs // 2, hs, hs)

    # -- Public ---------------------------------------------------------------

    def sizeHint(self) -> QSize:  # noqa: N802
        """Preferred widget size."""
        return QSize(CANVAS_WIDTH, CANVAS_HEIGHT)


class ZoneEditor(QDialog):
    """Visual zone editor with a scaled canvas and layout management.

    The canvas maps screen coordinates (5120x1392) to widget coordinates
    (~800x220). All drawing operations scale between the two.
    """

    def __init__(
        self,
        layouts: list[Layout],
        active_layout_name: str,
        screen_width: int,
        screen_height: int,
        on_save: Callable[[list[Layout], str], None],
        parent: QWidget | None = None,
    ) -> None:
        """Initialise the editor with existing layouts.

        Args:
            layouts: All available layouts (deep copied internally).
            active_layout_name: Name of the currently active layout.
            screen_width: Screen width in pixels (work area).
            screen_height: Screen height in pixels (work area).
            on_save: Callback(layouts, active_name) when user saves.
            parent: Parent widget.
        """
        super().__init__(parent)
        self._layouts = [_deep_copy_layout(lay) for lay in layouts]
        self._active_name = active_layout_name
        self._on_save = on_save

        self.setWindowTitle("ZoneSnap — Zone Editor")
        self.setMinimumWidth(CANVAS_WIDTH + 40)

        # Canvas
        self._canvas = _CanvasWidget(screen_width, screen_height, self)

        # Layout selector
        self._layout_combo = QComboBox()
        self._layout_combo.currentIndexChanged.connect(self._on_layout_changed)

        # Buttons
        self._btn_new_layout = QPushButton("New Layout")
        self._btn_new_layout.clicked.connect(self._new_layout)

        self._btn_rename = QPushButton("Rename")
        self._btn_rename.clicked.connect(self._rename_layout)

        self._btn_delete_layout = QPushButton("Delete Layout")
        self._btn_delete_layout.clicked.connect(self._delete_layout)

        self._btn_rename_zone = QPushButton("Rename Zone")
        self._btn_rename_zone.clicked.connect(self._rename_zone)

        self._btn_save = QPushButton("Save && Close")
        self._btn_save.clicked.connect(self._save_and_close)

        self._btn_cancel = QPushButton("Cancel")
        self._btn_cancel.clicked.connect(self.reject)

        # Layout hotkey input
        self._hotkey_input = QLineEdit()
        self._hotkey_input.setPlaceholderText("e.g. Ctrl+Alt+1")
        self._hotkey_input.setMaximumWidth(150)
        self._hotkey_input.textChanged.connect(self._on_hotkey_changed)

        # Layout
        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Layout:"))
        top_row.addWidget(self._layout_combo, stretch=1)
        top_row.addWidget(self._btn_new_layout)
        top_row.addWidget(self._btn_rename)
        top_row.addWidget(self._btn_delete_layout)

        hotkey_row = QHBoxLayout()
        hotkey_row.addWidget(QLabel("Layout hotkey:"))
        hotkey_row.addWidget(self._hotkey_input)
        hotkey_row.addStretch()

        info_label = QLabel(
            "Draw zones: click & drag  |  Move: drag zone  |  "
            "Resize: drag handles  |  Delete: right-click or Del key"
        )
        info_label.setStyleSheet("color: #888; font-size: 11px;")

        self._btn_set_app = QPushButton("Set App...")
        self._btn_set_app.clicked.connect(self._set_app_for_zone)

        self._btn_clear_app = QPushButton("Clear App")
        self._btn_clear_app.clicked.connect(self._clear_app_for_zone)

        self._app_label = QLabel("")
        self._app_label.setStyleSheet("color: #888; font-size: 11px;")

        zone_row = QHBoxLayout()
        zone_row.addWidget(self._btn_rename_zone)
        zone_row.addWidget(self._btn_set_app)
        zone_row.addWidget(self._btn_clear_app)
        zone_row.addWidget(self._app_label, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self._btn_save)
        btn_row.addWidget(self._btn_cancel)

        main_layout = QVBoxLayout(self)
        main_layout.addLayout(top_row)
        main_layout.addLayout(hotkey_row)
        main_layout.addWidget(self._canvas)
        main_layout.addWidget(info_label)
        main_layout.addLayout(zone_row)
        main_layout.addLayout(btn_row)

        self._populate_combo()
        self._select_layout(self._active_name)

        # Dark theme for editor window
        self.setStyleSheet(
            "QDialog { background: #1e1e2a; color: #c8c8dc; }"
            "QLabel { color: #c8c8dc; }"
            "QPushButton { background: #2a2a3e; color: #c8c8dc; border: 1px solid #555; "
            "padding: 6px 14px; border-radius: 3px; }"
            "QPushButton:hover { background: #3a3a55; }"
            "QComboBox { background: #2a2a3e; color: #c8c8dc; border: 1px solid #555; "
            "padding: 4px; }"
            "QComboBox QAbstractItemView { background: #2a2a3e; color: #c8c8dc; "
            "selection-background-color: #4a4a6e; }"
            "QLineEdit { background: #2a2a3e; color: #c8c8dc; border: 1px solid #555; "
            "padding: 4px; }"
        )

    # -- Layout management ----------------------------------------------------

    def _populate_combo(self) -> None:
        """Fill the layout combo box."""
        self._layout_combo.blockSignals(True)
        self._layout_combo.clear()
        for lay in self._layouts:
            self._layout_combo.addItem(lay.name)
        self._layout_combo.blockSignals(False)

    def _select_layout(self, name: str) -> None:
        """Select a layout by name in the combo box."""
        for i, lay in enumerate(self._layouts):
            if lay.name == name:
                self._layout_combo.setCurrentIndex(i)
                self._load_layout_into_canvas(i)
                return
        if self._layouts:
            self._layout_combo.setCurrentIndex(0)
            self._load_layout_into_canvas(0)

    def _load_layout_into_canvas(self, index: int) -> None:
        """Load a layout's zones into the canvas."""
        if 0 <= index < len(self._layouts):
            layout = self._layouts[index]
            self._canvas.zones = [
                Zone(z.name, Rect(z.rect.x, z.rect.y, z.rect.width, z.rect.height), z.index)
                for z in layout.zones
            ]
            self._canvas.selected_index = -1
            self._canvas._update_overlaps()
            self._canvas.update()
            self._hotkey_input.blockSignals(True)
            self._hotkey_input.setText(layout.hotkey)
            self._hotkey_input.blockSignals(False)

    def _save_canvas_to_layout(self) -> None:
        """Save the canvas zones back to the current layout."""
        idx = self._layout_combo.currentIndex()
        if 0 <= idx < len(self._layouts):
            # Re-index zones
            zones = []
            for i, z in enumerate(self._canvas.zones):
                zones.append(Zone(z.name, z.rect, index=i))
            self._layouts[idx] = Layout(
                name=self._layouts[idx].name,
                zones=zones,
                hotkey=self._hotkey_input.text().strip(),
                recipes=self._layouts[idx].recipes,
            )

    def _on_layout_changed(self, index: int) -> None:
        """Handle layout combo box selection change."""
        # Save current canvas state before switching
        self._save_canvas_to_layout()
        self._load_layout_into_canvas(index)

    def _new_layout(self) -> None:
        """Create a new empty layout."""
        name, ok = QInputDialog.getText(self, "New Layout", "Layout name:")
        if not ok or not name.strip():
            return
        name = name.strip()
        if any(lay.name == name for lay in self._layouts):
            QMessageBox.warning(self, "Duplicate Name", f"Layout '{name}' already exists.")
            return

        self._save_canvas_to_layout()
        self._layouts.append(Layout(name=name, zones=[]))
        self._populate_combo()
        self._select_layout(name)

    def _rename_layout(self) -> None:
        """Rename the current layout."""
        idx = self._layout_combo.currentIndex()
        if idx < 0:
            return
        old_name = self._layouts[idx].name
        name, ok = QInputDialog.getText(
            self,
            "Rename Layout",
            "New name:",
            text=old_name,
        )
        if not ok or not name.strip():
            return
        name = name.strip()
        if name != old_name and any(lay.name == name for lay in self._layouts):
            QMessageBox.warning(self, "Duplicate Name", f"Layout '{name}' already exists.")
            return
        self._layouts[idx] = Layout(
            name=name, zones=self._layouts[idx].zones, hotkey=self._layouts[idx].hotkey
        )
        if self._active_name == old_name:
            self._active_name = name
        self._populate_combo()
        self._layout_combo.setCurrentIndex(idx)

    def _delete_layout(self) -> None:
        """Delete the current layout."""
        if len(self._layouts) <= 1:
            QMessageBox.warning(self, "Cannot Delete", "Must keep at least one layout.")
            return
        idx = self._layout_combo.currentIndex()
        if idx < 0:
            return
        name = self._layouts[idx].name
        reply = QMessageBox.question(
            self,
            "Delete Layout",
            f"Delete layout '{name}'?",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        del self._layouts[idx]
        if self._active_name == name:
            self._active_name = self._layouts[0].name
        self._populate_combo()
        self._select_layout(self._active_name)

    def _rename_zone(self) -> None:
        """Rename the selected zone on the canvas."""
        idx = self._canvas.selected_index
        if idx < 0 or idx >= len(self._canvas.zones):
            QMessageBox.information(self, "No Selection", "Select a zone first.")
            return
        zone = self._canvas.zones[idx]
        name, ok = QInputDialog.getText(
            self,
            "Rename Zone",
            "Zone name:",
            text=zone.name,
        )
        if ok and name.strip():
            self._canvas.zones[idx] = Zone(
                name=name.strip(),
                rect=zone.rect,
                index=zone.index,
            )
            self._canvas.update()

    def _set_app_for_zone(self) -> None:
        """Assign an executable to the selected zone for quick-launch recipe."""
        idx = self._canvas.selected_index
        if idx < 0 or idx >= len(self._canvas.zones):
            QMessageBox.information(self, "No Selection", "Select a zone first.")
            return
        zone = self._canvas.zones[idx]
        path, _ = QFileDialog.getOpenFileName(
            self, f"Select app for '{zone.name}'", "", "Executables (*.exe);;All Files (*)"
        )
        if path:
            lay_idx = self._layout_combo.currentIndex()
            if 0 <= lay_idx < len(self._layouts):
                self._layouts[lay_idx].recipes[zone.name] = path
                self._app_label.setText(f"App: {path}")

    def _clear_app_for_zone(self) -> None:
        """Remove the recipe assignment for the selected zone."""
        idx = self._canvas.selected_index
        if idx < 0 or idx >= len(self._canvas.zones):
            return
        zone = self._canvas.zones[idx]
        lay_idx = self._layout_combo.currentIndex()
        if 0 <= lay_idx < len(self._layouts):
            self._layouts[lay_idx].recipes.pop(zone.name, None)
            self._app_label.setText("")

    def _on_hotkey_changed(self, _text: str) -> None:
        """Update the hotkey in the current layout when text changes."""
        idx = self._layout_combo.currentIndex()
        if 0 <= idx < len(self._layouts):
            self._layouts[idx] = Layout(
                name=self._layouts[idx].name,
                zones=self._layouts[idx].zones,
                hotkey=self._hotkey_input.text().strip(),
            )

    def _save_and_close(self) -> None:
        """Save all layouts and close the editor."""
        self._save_canvas_to_layout()

        # Validate: warn about overlaps but allow save
        for lay in self._layouts:
            overlaps = find_overlapping_pairs(lay.zones)
            if overlaps:
                names = ", ".join(f"'{a.name}'/'{b.name}'" for a, b in overlaps)
                reply = QMessageBox.warning(
                    self,
                    "Overlapping Zones",
                    f"Layout '{lay.name}' has overlapping zones: {names}.\n\nSave anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return

        self._on_save(self._layouts, self._active_name)
        self.accept()

    # -- Public ---------------------------------------------------------------

    def get_layout(self) -> Layout:
        """Return the currently displayed layout.

        Returns:
            A Layout instance reflecting the current editor state.
        """
        idx = self._layout_combo.currentIndex()
        if 0 <= idx < len(self._layouts):
            self._save_canvas_to_layout()
            return self._layouts[idx]
        return Layout(name="Default", zones=[])


def _deep_copy_layout(layout: Layout) -> Layout:
    """Create a deep copy of a Layout."""
    return Layout(
        name=layout.name,
        zones=[
            Zone(z.name, Rect(z.rect.x, z.rect.y, z.rect.width, z.rect.height), z.index)
            for z in layout.zones
        ],
        hotkey=layout.hotkey,
        recipes=dict(layout.recipes),
    )
