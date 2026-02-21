"""Configuration file I/O for ZoneSnap.

Reads and writes config.json from %APPDATA%\\ZoneSnap\\. Handles
missing files, malformed JSON, and missing fields by falling back
to sensible defaults.

This module must NOT import from src/ui/ or PySide6.
"""

from __future__ import annotations

from pathlib import Path

from src.core.models import Config

# Default config directory: %APPDATA%\ZoneSnap\
DEFAULT_CONFIG_DIR: Path = Path.home() / "AppData" / "Roaming" / "ZoneSnap"
CONFIG_FILENAME: str = "config.json"


def get_config_path(config_dir: Path = DEFAULT_CONFIG_DIR) -> Path:
    """Return the full path to config.json, creating the directory if needed.

    Args:
        config_dir: Override for the config directory (useful for testing).

    Returns:
        Path to the config.json file.
    """
    ...


def load_config(config_dir: Path = DEFAULT_CONFIG_DIR) -> Config:
    """Load config from disk, falling back to defaults.

    Behaviour:
    - File missing → return Config() with all defaults
    - File malformed (invalid JSON) → log warning, return defaults
    - File valid but missing fields → fill in defaults for missing fields
    - Unknown extra fields → ignore silently

    Args:
        config_dir: Override for the config directory.

    Returns:
        A Config instance.
    """
    ...


def save_config(
    config: Config, config_dir: Path = DEFAULT_CONFIG_DIR
) -> None:
    """Write config to disk as human-readable JSON.

    Creates the config directory if it does not exist.

    Args:
        config: The Config to persist.
        config_dir: Override for the config directory.
    """
    ...
