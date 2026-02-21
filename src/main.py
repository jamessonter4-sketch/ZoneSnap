# ruff: noqa: E402
"""ZoneSnap application entry point.

Bootstraps the application:
1. Create QApplication
2. Load config and layouts from disk
3. Create overlay (hidden)
4. Create system tray icon with context menu
5. Register global hotkey (Ctrl+Alt+Z)
6. Install native event filter for WM_HOTKEY
7. Enter Qt event loop

Usage:
    python src/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on sys.path for `python src/main.py` invocation
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import ctypes
import ctypes.wintypes
import logging
import signal

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QApplication, QMessageBox

from src.core.models import Config, Layout
from src.persistence.config_store import load_config, save_config
from src.persistence.layout_store import load_layouts, save_layouts
from src.platform.hotkeys import (
    HOTKEY_OVERLAY_TOGGLE,
    parse_hotkey_string,
    register_hotkey,
    unregister_hotkey,
)
from src.platform.system_info import get_work_area
from src.ui.editor import ZoneEditor
from src.ui.overlay import ZoneOverlay
from src.ui.settings import SettingsPanel
from src.ui.tray import SystemTray

log = logging.getLogger(__name__)

_WM_HOTKEY = 0x0312
_MUTEX_NAME = "ZoneSnap_SingleInstance"
_ERROR_ALREADY_EXISTS = 183


def _acquire_single_instance_mutex() -> int | None:
    """Try to create a named mutex to prevent multiple instances.

    Returns:
        The mutex handle on success, or None if another instance is running.
    """
    handle = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if not handle:
        return None
    if ctypes.windll.kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        ctypes.windll.kernel32.CloseHandle(handle)
        return None
    return handle


class _HotkeyFilter(QAbstractNativeEventFilter):
    """Intercepts Win32 WM_HOTKEY messages in the Qt event loop."""

    def __init__(self, overlay: ZoneOverlay) -> None:
        super().__init__()
        self._overlay = overlay

    def nativeEventFilter(  # noqa: N802
        self, event_type: bytes | bytearray, message: object
    ) -> tuple[bool, int]:
        if event_type == b"windows_generic_MSG":
            try:
                msg = ctypes.wintypes.MSG.from_address(int(message))  # type: ignore[arg-type]
                if msg.message == _WM_HOTKEY and msg.wParam == HOTKEY_OVERLAY_TOGGLE:
                    self._overlay.toggle()
                    return (True, 0)
            except Exception:
                log.debug("Failed to parse native event", exc_info=True)
        return (False, 0)


class _App:
    """Application controller wiring all components together."""

    def __init__(self, qt_app: QApplication) -> None:
        self._qt_app = qt_app
        self._config = load_config()
        self._layouts = load_layouts()
        self._active_layout = self._find_layout(self._config.active_layout)

        # Overlay
        self._overlay = ZoneOverlay(self._active_layout)
        self._overlay.set_snap_callback(self._on_snap)

        # System tray
        self._tray = SystemTray(
            parent=self._overlay,
            on_toggle_overlay=self._toggle_overlay,
            on_open_editor=self._open_editor,
            on_open_settings=self._open_settings,
            on_switch_layout=self._switch_layout,
            on_quit=self._quit,
        )
        self._update_tray_layouts()

        # Hotkey
        self._register_hotkey(self._config.hotkey)

        # Native event filter
        self._hotkey_filter = _HotkeyFilter(self._overlay)
        qt_app.installNativeEventFilter(self._hotkey_filter)

        # Monitor resolution changes
        screen = qt_app.primaryScreen()
        if screen:
            screen.geometryChanged.connect(self._on_resolution_changed)

        log.info("ZoneSnap started — press %s to toggle overlay", self._config.hotkey)

    def _find_layout(self, name: str) -> Layout:
        """Find a layout by name, falling back to the first layout."""
        return next(
            (lay for lay in self._layouts if lay.name == name),
            self._layouts[0],
        )

    def _update_tray_layouts(self) -> None:
        """Refresh the tray layout submenu."""
        names = [lay.name for lay in self._layouts]
        self._tray.update_layout_menu(names, self._active_layout.name)

    def _register_hotkey(self, hotkey_str: str) -> None:
        """Parse and register the global hotkey."""
        try:
            mods, vk = parse_hotkey_string(hotkey_str)
        except ValueError:
            log.error("Invalid hotkey '%s', falling back to Ctrl+Alt+Z", hotkey_str)
            mods, vk = parse_hotkey_string("Ctrl+Alt+Z")

        if not register_hotkey(0, HOTKEY_OVERLAY_TOGGLE, mods, vk):
            log.error(
                "Could not register hotkey %s — may be in use by another app",
                hotkey_str,
            )

    # -- Actions --------------------------------------------------------------

    def _toggle_overlay(self) -> None:
        """Toggle overlay visibility."""
        self._overlay.toggle()

    def _on_snap(self, title: str, zone_name: str, detail: str) -> None:
        """Handle snap result notification."""
        if detail:
            self._tray.show_message("ZoneSnap", f"'{title}' → {zone_name} ({detail})")
        else:
            self._tray.show_message("ZoneSnap", f"'{title}' → {zone_name}")

    def _switch_layout(self, name: str) -> None:
        """Switch to a different layout by name."""
        self._active_layout = self._find_layout(name)
        self._overlay.update_layout(self._active_layout)
        self._config.active_layout = name
        save_config(self._config)
        self._update_tray_layouts()
        self._tray.show_message("ZoneSnap", f"Layout: {name}")
        log.info("Switched to layout '%s'", name)

    def _open_editor(self) -> None:
        """Open the zone editor dialog."""
        work = get_work_area()
        editor = ZoneEditor(
            layouts=self._layouts,
            active_layout_name=self._active_layout.name,
            screen_width=work.width,
            screen_height=work.height,
            on_save=self._on_editor_save,
        )
        editor.exec()

    def _on_editor_save(self, layouts: list[Layout], active_name: str) -> None:
        """Handle editor save: persist layouts and update state."""
        self._layouts = layouts
        save_layouts(self._layouts)
        self._active_layout = self._find_layout(active_name)
        self._config.active_layout = self._active_layout.name
        save_config(self._config)
        self._overlay.update_layout(self._active_layout)
        self._update_tray_layouts()
        log.info("Layouts saved from editor")

    def _open_settings(self) -> None:
        """Open the settings dialog."""
        panel = SettingsPanel(
            config=self._config,
            on_save=self._on_settings_save,
        )
        panel.exec()

    def _on_settings_save(self, new_config: Config) -> None:
        """Handle settings save: persist config and re-register hotkey if changed."""
        old_hotkey = self._config.hotkey
        new_config.active_layout = self._config.active_layout
        self._config = new_config
        save_config(self._config)

        # Re-register hotkey if it changed
        if new_config.hotkey != old_hotkey:
            unregister_hotkey(0, HOTKEY_OVERLAY_TOGGLE)
            self._register_hotkey(new_config.hotkey)

        log.info("Settings saved")

    def _on_resolution_changed(self) -> None:
        """Handle screen resolution change — hide overlay and notify user."""
        log.warning("Screen resolution changed, hiding overlay")
        if self._overlay.isVisible():
            self._overlay.hide_overlay()
        self._tray.show_message(
            "ZoneSnap",
            "Screen resolution changed. Layouts may need re-editing.",
        )

    def _quit(self) -> None:
        """Quit the application."""
        unregister_hotkey(0, HOTKEY_OVERLAY_TOGGLE)
        self._qt_app.quit()

    def cleanup(self) -> None:
        """Cleanup on exit."""
        unregister_hotkey(0, HOTKEY_OVERLAY_TOGGLE)


def main() -> None:
    """Application entry point.

    Wires all components together and starts the Qt event loop.
    """
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    # Allow Ctrl+C in terminal to exit the Qt event loop
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Single-instance check
    mutex_handle = _acquire_single_instance_mutex()
    if mutex_handle is None:
        qt_app = QApplication(sys.argv)
        QMessageBox.warning(
            None,
            "ZoneSnap",
            "ZoneSnap is already running.\n\nCheck the system tray for the existing instance.",
        )
        sys.exit(1)

    qt_app = QApplication(sys.argv)
    qt_app.setQuitOnLastWindowClosed(False)

    app = _App(qt_app)

    ret = qt_app.exec()
    app.cleanup()
    ctypes.windll.kernel32.CloseHandle(mutex_handle)
    sys.exit(ret)


if __name__ == "__main__":
    main()
