# ruff: noqa: E402
"""ZoneSnap application entry point.

Bootstraps the application:
1. Create QApplication
2. Load config and layouts from disk
3. Create overlay (hidden)
4. Register global hotkey (Ctrl+Alt+Z)
5. Install native event filter for WM_HOTKEY
6. Enter Qt event loop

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
from PySide6.QtWidgets import QApplication

from src.persistence.config_store import load_config
from src.persistence.layout_store import load_layouts
from src.platform.hotkeys import (
    HOTKEY_OVERLAY_TOGGLE,
    parse_hotkey_string,
    register_hotkey,
    unregister_hotkey,
)
from src.ui.overlay import ZoneOverlay

log = logging.getLogger(__name__)

_WM_HOTKEY = 0x0312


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

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Load configuration
    config = load_config()
    layouts = load_layouts()

    # Find active layout
    active_layout = next(
        (lay for lay in layouts if lay.name == config.active_layout),
        layouts[0],
    )

    # Create overlay (hidden initially)
    overlay = ZoneOverlay(active_layout)

    # Register global hotkey
    try:
        mods, vk = parse_hotkey_string(config.hotkey)
    except ValueError:
        log.error("Invalid hotkey '%s', falling back to Ctrl+Alt+Z", config.hotkey)
        mods, vk = parse_hotkey_string("Ctrl+Alt+Z")

    if not register_hotkey(0, HOTKEY_OVERLAY_TOGGLE, mods, vk):
        log.error(
            "Could not register hotkey %s — may be in use by another app",
            config.hotkey,
        )

    # Install native event filter for WM_HOTKEY
    hotkey_filter = _HotkeyFilter(overlay)
    app.installNativeEventFilter(hotkey_filter)

    log.info("ZoneSnap started — press %s to toggle overlay", config.hotkey)

    ret = app.exec()

    # Cleanup
    unregister_hotkey(0, HOTKEY_OVERLAY_TOGGLE)
    sys.exit(ret)


if __name__ == "__main__":
    main()
