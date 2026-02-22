"""Welcome / Help dialog for ZoneSnap.

Dark-themed dialog showing a quick-start guide, keybindings table,
and a "Show on startup" checkbox.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

_DARK_BG = "#14141e"
_ACCENT = "#78a0ff"
_TEXT = "#c8c8dc"
_DIM = "#808098"

_KEYBINDINGS: list[tuple[str, str]] = [
    ("Toggle overlay", "Ctrl+Alt+Z"),
    ("Snap mode (while dragging)", "Hold Shift"),
    ("Dismiss overlay", "Escape"),
    ("Cycle zone right", "Ctrl+Alt+Right"),
    ("Cycle zone left", "Ctrl+Alt+Left"),
    ("Assign zone by number", "1-9 (overlay open)"),
    ("Span adjacent zones", "Ctrl + drop"),
    ("Switch layout", "Layout-specific hotkey"),
    ("System tray menu", "Right-click tray icon"),
]

_STYLESHEET = f"""
QDialog {{
    background-color: {_DARK_BG};
}}
QLabel {{
    color: {_TEXT};
}}
QLabel#title {{
    color: #ffffff;
    font-size: 22px;
    font-weight: bold;
}}
QLabel#subtitle {{
    color: {_DIM};
    font-size: 12px;
}}
QLabel#section {{
    color: {_ACCENT};
    font-size: 14px;
    font-weight: bold;
}}
QLabel#step {{
    color: {_TEXT};
    font-size: 13px;
}}
QTableWidget {{
    background-color: #1a1a2e;
    color: {_TEXT};
    border: 1px solid #303050;
    gridline-color: #303050;
    font-size: 12px;
}}
QTableWidget::item {{
    padding: 4px 8px;
}}
QHeaderView::section {{
    background-color: #22223a;
    color: {_ACCENT};
    border: 1px solid #303050;
    padding: 4px 8px;
    font-weight: bold;
    font-size: 12px;
}}
QCheckBox {{
    color: {_DIM};
    font-size: 12px;
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
}}
QPushButton {{
    background-color: {_ACCENT};
    color: #14141e;
    border: none;
    padding: 8px 24px;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: #8ab4ff;
}}
"""


def _make_icon_pixmap(size: int = 48) -> QPixmap:
    """Render a small Z-logo pixmap for the dialog header."""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(30, 30, 50))
    painter = QPainter(pixmap)
    painter.setPen(QPen(QColor(120, 160, 255), 2))
    painter.drawRect(1, 1, size - 3, size - 3)
    painter.setPen(QColor(200, 200, 220))
    font = painter.font()
    font.setPixelSize(int(size * 0.6))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), int(Qt.AlignmentFlag.AlignCenter), "Z")
    painter.end()
    return pixmap


class WelcomeDialog(QDialog):
    """Welcome / Help dialog shown on first launch and from tray menu."""

    def __init__(
        self,
        show_on_startup: bool = True,
        on_toggle_changed: Callable[[bool], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Initialise the welcome dialog.

        Args:
            show_on_startup: Initial state of the "Show on startup" checkbox.
            on_toggle_changed: Callback fired when the checkbox state changes.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._on_toggle_changed = on_toggle_changed

        self.setWindowTitle("ZoneSnap — Welcome")
        self.setFixedSize(480, 520)
        self.setStyleSheet(_STYLESHEET)
        self.setWindowIcon(QIcon(_make_icon_pixmap()))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        # -- Header --
        header = QHBoxLayout()
        icon_label = QLabel()
        icon_label.setPixmap(_make_icon_pixmap(48))
        icon_label.setFixedSize(52, 52)
        header.addWidget(icon_label)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("ZoneSnap")
        title.setObjectName("title")
        title_col.addWidget(title)
        subtitle = QLabel("Ultrawide window zone manager")
        subtitle.setObjectName("subtitle")
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()
        layout.addLayout(header)

        # -- Quick Start --
        qs_label = QLabel("Quick Start")
        qs_label.setObjectName("section")
        layout.addWidget(qs_label)

        steps = [
            "1.  Press Ctrl+Alt+Z to show the zone overlay",
            "2.  Hold Shift and drag a window into a zone to snap it",
            "3.  Right-click the tray icon to edit zones, switch layouts, or quit",
        ]
        for step_text in steps:
            step = QLabel(step_text)
            step.setObjectName("step")
            step.setWordWrap(True)
            layout.addWidget(step)

        # -- Keybindings table --
        kb_label = QLabel("Keybindings")
        kb_label.setObjectName("section")
        layout.addWidget(kb_label)

        table = QTableWidget(len(_KEYBINDINGS), 2)
        table.setHorizontalHeaderLabels(["Action", "Shortcut"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        h_header = table.horizontalHeader()
        h_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h_header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)

        for row, (action, shortcut) in enumerate(_KEYBINDINGS):
            table.setItem(row, 0, QTableWidgetItem(action))
            sc_item = QTableWidgetItem(shortcut)
            sc_item.setFont(QFont("Consolas", 10))
            table.setItem(row, 1, sc_item)
            table.setRowHeight(row, 28)

        table.setMinimumHeight(len(_KEYBINDINGS) * 28 + 30)
        layout.addWidget(table)

        layout.addStretch()

        # -- Footer: checkbox + close button --
        footer = QHBoxLayout()
        self._checkbox = QCheckBox("Show this on startup")
        self._checkbox.setChecked(show_on_startup)
        self._checkbox.toggled.connect(self._on_checkbox_toggled)
        footer.addWidget(self._checkbox)
        footer.addStretch()

        close_btn = QPushButton("Got it")
        close_btn.clicked.connect(self.accept)
        close_btn.setFixedWidth(100)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

    def _on_checkbox_toggled(self, checked: bool) -> None:
        """Forward checkbox state to the callback."""
        if self._on_toggle_changed:
            self._on_toggle_changed(checked)
