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
import os
import signal
import subprocess
import time
from collections.abc import Callable

from PySide6.QtCore import QAbstractNativeEventFilter, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from src.core.geometry import hit_test
from src.core.models import Config, Layout, Zone
from src.persistence.app_zone_store import AppZoneMemory
from src.persistence.config_store import load_config, save_config
from src.persistence.layout_store import load_layouts, save_layouts
from src.platform.hotkeys import (
    HOTKEY_OVERLAY_TOGGLE,
    HOTKEY_ZONE_NEXT,
    HOTKEY_ZONE_PREV,
    parse_hotkey_string,
    register_hotkey,
    unregister_hotkey,
)
from src.platform.system_info import get_work_area
from src.platform.window_manager import (
    enumerate_windows,
    get_extended_frame_bounds,
    get_process_exe,
    move_window,
)
from src.ui.editor import ZoneEditor
from src.ui.overlay import ZoneOverlay
from src.ui.settings import SettingsPanel
from src.ui.tray import SystemTray
from src.ui.welcome import WelcomeDialog

log = logging.getLogger(__name__)

_WM_HOTKEY = 0x0312
_MUTEX_NAME = "ZoneSnap_SingleInstance"
_ERROR_ALREADY_EXISTS = 183
_HOTKEY_LAYOUT_BASE = 100  # layout hotkey IDs: 100, 101, 102, ...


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

    def __init__(
        self,
        overlay: ZoneOverlay,
        on_layout_hotkey: Callable[[int], None] | None = None,
        on_zone_cycle: Callable[[int], None] | None = None,
    ) -> None:
        super().__init__()
        self._overlay = overlay
        self._on_layout_hotkey = on_layout_hotkey
        self._on_zone_cycle = on_zone_cycle

    def nativeEventFilter(  # noqa: N802
        self, event_type: bytes | bytearray, message: object
    ) -> tuple[bool, int]:
        if event_type == b"windows_generic_MSG":
            try:
                msg = ctypes.wintypes.MSG.from_address(int(message))  # type: ignore[arg-type]
                if msg.message == _WM_HOTKEY:
                    if msg.wParam == HOTKEY_OVERLAY_TOGGLE:
                        self._overlay.toggle()
                        return (True, 0)
                    if msg.wParam == HOTKEY_ZONE_PREV and self._on_zone_cycle is not None:
                        self._on_zone_cycle(-1)
                        return (True, 0)
                    if msg.wParam == HOTKEY_ZONE_NEXT and self._on_zone_cycle is not None:
                        self._on_zone_cycle(1)
                        return (True, 0)
                    if msg.wParam >= _HOTKEY_LAYOUT_BASE and self._on_layout_hotkey is not None:
                        self._on_layout_hotkey(msg.wParam - _HOTKEY_LAYOUT_BASE)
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
        self._app_zone_memory = AppZoneMemory()

        # Overlay
        self._overlay = ZoneOverlay(self._active_layout)
        self._overlay.set_snap_callback(self._on_snap)
        self._overlay.set_snap_record_callback(self._on_snap_record)

        # System tray
        self._tray = SystemTray(
            parent=self._overlay,
            on_toggle_overlay=self._toggle_overlay,
            on_open_editor=self._open_editor,
            on_open_settings=self._open_settings,
            on_switch_layout=self._switch_layout,
            on_launch_recipe=self._launch_recipe,
            on_open_help=self._open_help,
            on_quit=self._quit,
        )
        self._update_tray_layouts()

        # Hotkey
        self._register_hotkey(self._config.hotkey)
        self._register_zone_cycle_hotkeys()

        # Native event filter
        self._hotkey_filter = _HotkeyFilter(
            self._overlay,
            on_layout_hotkey=self._on_layout_hotkey,
            on_zone_cycle=self._cycle_zone,
        )
        qt_app.installNativeEventFilter(self._hotkey_filter)

        # Register layout-specific hotkeys
        self._register_layout_hotkeys()

        # Monitor resolution changes
        screen = qt_app.primaryScreen()
        if screen:
            screen.geometryChanged.connect(self._on_resolution_changed)

        # Show welcome dialog on first launch
        if self._config.show_welcome:
            QTimer.singleShot(0, self._open_help)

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

    def _register_layout_hotkeys(self) -> None:
        """Register hotkeys for all layouts that have one."""
        for i, layout in enumerate(self._layouts):
            if layout.hotkey:
                try:
                    mods, vk = parse_hotkey_string(layout.hotkey)
                    register_hotkey(0, _HOTKEY_LAYOUT_BASE + i, mods, vk)
                except ValueError:
                    log.error("Invalid layout hotkey '%s' for '%s'", layout.hotkey, layout.name)

    def _unregister_layout_hotkeys(self) -> None:
        """Unregister all layout-specific hotkeys."""
        for i in range(len(self._layouts)):
            unregister_hotkey(0, _HOTKEY_LAYOUT_BASE + i)

    def _on_layout_hotkey(self, layout_index: int) -> None:
        """Handle a layout-specific hotkey press."""
        if 0 <= layout_index < len(self._layouts):
            self._switch_layout(self._layouts[layout_index].name)

    def _register_zone_cycle_hotkeys(self) -> None:
        """Register Ctrl+Alt+Left and Ctrl+Alt+Right for zone cycling."""
        mods_left, vk_left = parse_hotkey_string("Ctrl+Alt+Left")
        mods_right, vk_right = parse_hotkey_string("Ctrl+Alt+Right")
        register_hotkey(0, HOTKEY_ZONE_PREV, mods_left, vk_left)
        register_hotkey(0, HOTKEY_ZONE_NEXT, mods_right, vk_right)

    def _cycle_zone(self, direction: int) -> None:
        """Cycle the focused window to the next (+1) or previous (-1) zone."""
        import win32gui

        hwnd = win32gui.GetForegroundWindow()
        overlay_hwnd = int(self._overlay.winId())
        if hwnd == overlay_hwnd or hwnd == 0:
            return

        zones = sorted(self._active_layout.zones, key=lambda z: z.index)
        if not zones:
            return

        # Determine which zone the window is currently in
        try:
            bounds = get_extended_frame_bounds(hwnd)
            cx = bounds.x + bounds.width // 2
            cy = bounds.y + bounds.height // 2
            current = hit_test(cx, cy, zones)
        except Exception:
            current = None

        if current is None:
            target = zones[0] if direction > 0 else zones[-1]
        else:
            current_idx = next((i for i, z in enumerate(zones) if z.name == current.name), 0)
            target = zones[(current_idx + direction) % len(zones)]

        try:
            title = win32gui.GetWindowText(hwnd) or "Window"
            move_window(hwnd, target.rect)
            self._tray.show_message("ZoneSnap", f"'{title}' → {target.name}")
            log.info("Cycled '%s' to zone '%s'", title, target.name)
        except Exception:
            log.exception("Failed to cycle window to zone '%s'", target.name)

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

    def _on_snap_record(self, exe_path: str, layout_name: str, zone_name: str) -> None:
        """Record a snap for per-app zone memory."""
        self._app_zone_memory.record(exe_path, layout_name, zone_name)

    def _launch_recipe(self) -> None:
        """Launch all apps assigned to zones in the current layout's recipe."""
        recipes = self._active_layout.recipes
        if not recipes:
            self._tray.show_message("ZoneSnap", "No recipe set for this layout.")
            return

        zone_map = {z.name: z for z in self._active_layout.zones}
        launched = 0
        for zone_name, exe_path in recipes.items():
            zone = zone_map.get(zone_name)
            if not zone:
                log.warning("Recipe references unknown zone '%s'", zone_name)
                continue
            if not os.path.isfile(exe_path):
                log.warning("Recipe exe not found: %s", exe_path)
                continue
            try:
                subprocess.Popen(
                    [exe_path],
                    creationflags=subprocess.DETACHED_PROCESS,
                )
                launched += 1
            except OSError:
                log.exception("Failed to launch %s", exe_path)

        if launched:
            # Wait briefly for windows to appear, then snap them
            self._qt_app.processEvents()
            time.sleep(1.5)
            self._snap_recipe_windows(recipes, zone_map)
            self._tray.show_message("ZoneSnap", f"Launched {launched} app(s)")

    def _snap_recipe_windows(
        self,
        recipes: dict[str, str],
        zone_map: dict[str, Zone],
    ) -> None:
        """Snap recently launched recipe windows to their assigned zones."""
        # Build exe→zone lookup (lowercase exe paths)
        exe_to_zone: dict[str, Zone] = {}
        for zone_name, exe_path in recipes.items():
            zone = zone_map.get(zone_name)
            if zone:
                exe_to_zone[exe_path.lower()] = zone

        windows = enumerate_windows()
        for win in windows:
            exe = get_process_exe(win.hwnd)
            if exe and exe.lower() in exe_to_zone:
                zone = exe_to_zone[exe.lower()]
                try:
                    move_window(win.hwnd, zone.rect)
                    log.info("Recipe: snapped '%s' to '%s'", win.title, zone.name)
                except Exception:
                    log.exception("Recipe: failed to snap '%s'", win.title)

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
        self._unregister_layout_hotkeys()
        self._layouts = layouts
        save_layouts(self._layouts)
        self._active_layout = self._find_layout(active_name)
        self._config.active_layout = self._active_layout.name
        save_config(self._config)
        self._overlay.update_layout(self._active_layout)
        self._update_tray_layouts()
        self._register_layout_hotkeys()
        log.info("Layouts saved from editor")

    def _open_help(self) -> None:
        """Open the welcome / help dialog."""
        dialog = WelcomeDialog(
            show_on_startup=self._config.show_welcome,
            on_toggle_changed=self._on_welcome_toggle,
        )
        dialog.exec()

    def _on_welcome_toggle(self, checked: bool) -> None:
        """Persist the show-on-startup preference."""
        self._config.show_welcome = checked
        save_config(self._config)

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
        unregister_hotkey(0, HOTKEY_ZONE_PREV)
        unregister_hotkey(0, HOTKEY_ZONE_NEXT)
        self._unregister_layout_hotkeys()
        self._qt_app.quit()

    def cleanup(self) -> None:
        """Cleanup on exit."""
        unregister_hotkey(0, HOTKEY_OVERLAY_TOGGLE)
        unregister_hotkey(0, HOTKEY_ZONE_PREV)
        unregister_hotkey(0, HOTKEY_ZONE_NEXT)
        self._unregister_layout_hotkeys()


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
