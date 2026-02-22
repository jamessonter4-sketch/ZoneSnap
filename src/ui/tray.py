"""System tray icon for ZoneSnap.

Provides a QSystemTrayIcon with a context menu for:
- Toggle overlay (left-click shortcut)
- Switch between saved layouts
- Open zone editor
- Open settings
- Quit

This is the primary always-visible UI element.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

log = logging.getLogger(__name__)


def _create_icon() -> QIcon:
    """Create a simple programmatic tray icon (dark square with Z)."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(30, 30, 50))

    painter = QPainter(pixmap)
    painter.setPen(QPen(QColor(120, 160, 255), 3))
    painter.drawRect(2, 2, size - 5, size - 5)

    painter.setPen(QColor(200, 200, 220))
    font = painter.font()
    font.setPixelSize(40)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), 0x0084, "Z")  # AlignCenter

    painter.end()
    return QIcon(pixmap)


class SystemTray:
    """System tray icon with context menu.

    Left-click: toggle overlay.
    Right-click: show context menu with all actions.
    """

    def __init__(
        self,
        parent: QWidget,
        on_toggle_overlay: Callable[[], None],
        on_open_editor: Callable[[], None],
        on_open_settings: Callable[[], None],
        on_switch_layout: Callable[[str], None],
        on_launch_recipe: Callable[[], None],
        on_open_help: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        """Initialise the system tray icon.

        Args:
            parent: Parent widget (keeps references alive).
            on_toggle_overlay: Callback when user clicks toggle overlay.
            on_open_editor: Callback when user clicks open editor.
            on_open_settings: Callback when user clicks open settings.
            on_switch_layout: Callback with layout name when user switches.
            on_launch_recipe: Callback when user clicks launch recipe.
            on_open_help: Callback when user clicks help.
            on_quit: Callback when user clicks quit.
        """
        self._on_toggle_overlay = on_toggle_overlay
        self._on_switch_layout = on_switch_layout

        self._tray = QSystemTrayIcon(_create_icon(), parent)
        self._tray.setToolTip("ZoneSnap")

        self._menu = QMenu()
        self._layouts_menu = QMenu("Switch Layout")
        self._layout_actions: list[QAction] = []

        # Build context menu
        toggle_action = self._menu.addAction("Toggle Overlay")
        toggle_action.triggered.connect(on_toggle_overlay)

        self._menu.addSeparator()
        self._menu.addMenu(self._layouts_menu)
        self._menu.addSeparator()

        launch_recipe_action = self._menu.addAction("Launch Recipe")
        launch_recipe_action.triggered.connect(on_launch_recipe)

        self._menu.addSeparator()

        editor_action = self._menu.addAction("Zone Editor...")
        editor_action.triggered.connect(on_open_editor)

        settings_action = self._menu.addAction("Settings...")
        settings_action.triggered.connect(on_open_settings)

        help_action = self._menu.addAction("Help...")
        help_action.triggered.connect(on_open_help)

        self._menu.addSeparator()

        quit_action = self._menu.addAction("Quit")
        quit_action.triggered.connect(on_quit)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)
        self._tray.show()
        log.info("System tray icon created")

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Handle tray icon click — left-click toggles overlay."""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._on_toggle_overlay()

    def update_layout_menu(self, layout_names: list[str], active: str) -> None:
        """Rebuild the layout submenu with current layout names.

        Args:
            layout_names: List of all available layout names.
            active: Name of the currently active layout (shown with checkmark).
        """
        self._layouts_menu.clear()
        self._layout_actions.clear()

        for name in layout_names:
            action = QAction(name, self._layouts_menu)
            action.setCheckable(True)
            action.setChecked(name == active)
            action.triggered.connect(lambda checked, n=name: self._on_switch_layout(n))
            self._layouts_menu.addAction(action)
            self._layout_actions.append(action)

    def show_message(self, title: str, message: str) -> None:
        """Show a brief system tray notification (toast).

        Args:
            title: Notification title.
            message: Notification body text.
        """
        self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 2000)
