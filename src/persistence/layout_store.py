"""Layout file I/O for ZoneSnap.

Reads and writes layouts.json from %APPDATA%\\ZoneSnap\\. Handles
missing files, malformed JSON, and structural validation.

This module must NOT import from src/ui/ or PySide6.
"""

from __future__ import annotations

from pathlib import Path

from src.core.models import Layout, Zone

# Default config directory: %APPDATA%\ZoneSnap\
DEFAULT_CONFIG_DIR: Path = Path.home() / "AppData" / "Roaming" / "ZoneSnap"
LAYOUTS_FILENAME: str = "layouts.json"


def get_layouts_path(config_dir: Path = DEFAULT_CONFIG_DIR) -> Path:
    """Return the full path to layouts.json, creating the directory if needed.

    Args:
        config_dir: Override for the config directory (useful for testing).

    Returns:
        Path to the layouts.json file.
    """
    ...


def load_layouts(config_dir: Path = DEFAULT_CONFIG_DIR) -> list[Layout]:
    """Load all layouts from disk.

    Behaviour:
    - File missing → return a single default layout (two equal halves)
    - File malformed → log warning, return default layout
    - Valid file → parse and return all layouts

    Args:
        config_dir: Override for the config directory.

    Returns:
        List of Layout instances. Always contains at least one layout.
    """
    ...


def save_layouts(
    layouts: list[Layout], config_dir: Path = DEFAULT_CONFIG_DIR
) -> None:
    """Write all layouts to disk as human-readable JSON.

    Creates the config directory if it does not exist.

    Args:
        layouts: List of layouts to persist.
        config_dir: Override for the config directory.
    """
    ...


def create_default_layout() -> Layout:
    """Create a default two-zone layout splitting the screen in half.

    Uses 5120×1392 as the default usable area (5120×1440 minus ~48px taskbar).

    Returns:
        A Layout named "Default" with two equal zones.
    """
    ...
