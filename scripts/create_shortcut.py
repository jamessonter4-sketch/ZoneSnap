"""Create a desktop shortcut for ZoneSnap.

Standalone script — uses win32com.client (from pywin32) to create
a .lnk file on the user's Desktop pointing to dist/ZoneSnap.exe.

Usage:
    python scripts/create_shortcut.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import win32com.client


def create_shortcut() -> Path:
    """Create a ZoneSnap.lnk on the user's Desktop.

    Returns:
        Path to the created shortcut.
    """
    project_root = Path(__file__).resolve().parent.parent
    exe_path = project_root / "dist" / "ZoneSnap.exe"
    ico_path = project_root / "assets" / "zonesnap.ico"
    desktop = Path.home() / "Desktop"

    if not exe_path.exists():
        print(f"ERROR: {exe_path} not found. Build the exe first with PyInstaller.")
        sys.exit(1)

    shortcut_path = desktop / "ZoneSnap.lnk"

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(str(shortcut_path))
    shortcut.TargetPath = str(exe_path)
    shortcut.WorkingDirectory = str(exe_path.parent)
    shortcut.Description = "ZoneSnap — Ultrawide window zone manager"
    if ico_path.exists():
        shortcut.IconLocation = str(ico_path)
    shortcut.save()

    print(f"Created shortcut: {shortcut_path}")
    return shortcut_path


if __name__ == "__main__":
    create_shortcut()
