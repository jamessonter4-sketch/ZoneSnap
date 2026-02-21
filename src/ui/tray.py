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

from collections.abc import Callable


class SystemTray:
    """System tray icon with context menu.

    Left-click: toggle overlay.
    Right-click: show context menu with all actions.

    This will be a PySide6 QSystemTrayIcon wrapper in implementation.
    """

    def __init__(
        self,
        on_toggle_overlay: Callable[[], None],
        on_open_editor: Callable[[], None],
        on_open_settings: Callable[[], None],
        on_switch_layout: Callable[[str], None],
        on_quit: Callable[[], None],
    ) -> None:
        """Initialise the system tray icon.

        Args:
            on_toggle_overlay: Callback when user clicks toggle overlay.
            on_open_editor: Callback when user clicks open editor.
            on_open_settings: Callback when user clicks open settings.
            on_switch_layout: Callback with layout name when user switches.
            on_quit: Callback when user clicks quit.
        """
        ...

    def update_layout_menu(self, layout_names: list[str], active: str) -> None:
        """Rebuild the layout submenu with current layout names.

        Args:
            layout_names: List of all available layout names.
            active: Name of the currently active layout (shown with checkmark).
        """
        ...

    def show_message(self, title: str, message: str) -> None:
        """Show a brief system tray notification (toast).

        Args:
            title: Notification title.
            message: Notification body text.
        """
        ...
