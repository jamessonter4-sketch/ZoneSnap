"""ZoneSnap application entry point.

Bootstraps the application:
1. Check single-instance mutex (exit if already running)
2. Create QApplication
3. Load config and layouts from disk
4. Register global hotkey
5. Create overlay, system tray, and wire them together
6. Enter Qt event loop

Usage:
    python src/main.py
"""

from __future__ import annotations


def check_single_instance() -> bool:
    """Attempt to acquire the ZoneSnap single-instance mutex.

    Uses Win32 CreateMutex with name "ZoneSnap_SingleInstance".

    Returns:
        True if this is the only instance, False if another is running.
    """
    ...


def main() -> None:
    """Application entry point.

    Wires all components together and starts the Qt event loop.
    """
    ...


if __name__ == "__main__":
    main()
