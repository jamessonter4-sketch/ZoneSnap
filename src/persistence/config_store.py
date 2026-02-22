"""Configuration file I/O for ZoneSnap.

Reads and writes config.json from %APPDATA%\\ZoneSnap\\. Handles
missing files, malformed JSON, and missing fields by falling back
to sensible defaults.

This module must NOT import from src/ui/ or PySide6.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any

from src.core.models import Config

log = logging.getLogger(__name__)

# Default config directory: %APPDATA%\ZoneSnap\
DEFAULT_CONFIG_DIR: Path = Path.home() / "AppData" / "Roaming" / "ZoneSnap"
CONFIG_FILENAME: str = "config.json"


def _str_field(data: dict[str, Any], key: str, default: str) -> str:
    """Extract a string field from *data*, falling back to *default*."""
    value = data.get(key, default)
    return value if isinstance(value, str) else default


def _int_field(data: dict[str, Any], key: str, default: int) -> int:
    """Extract an int field from *data*, falling back to *default*."""
    value = data.get(key, default)
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def _bool_field(data: dict[str, Any], key: str, default: bool) -> bool:
    """Extract a bool field from *data*, falling back to *default*."""
    value = data.get(key, default)
    return value if isinstance(value, bool) else default


def get_config_path(config_dir: Path = DEFAULT_CONFIG_DIR) -> Path:
    """Return the full path to config.json, creating the directory if needed.

    Args:
        config_dir: Override for the config directory (useful for testing).

    Returns:
        Path to the config.json file.
    """
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / CONFIG_FILENAME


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
    path = config_dir / CONFIG_FILENAME
    if not path.exists():
        return Config()

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        log.warning("Could not read %s, using defaults", path)
        return Config()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        log.warning("Malformed JSON in %s, using defaults", path)
        return Config()

    if not isinstance(data, dict):
        log.warning("Config root is not an object in %s, using defaults", path)
        return Config()

    defaults = Config()
    return Config(
        hotkey=_str_field(data, "hotkey", defaults.hotkey),
        gap_px=_int_field(data, "gap_px", defaults.gap_px),
        active_layout=_str_field(data, "active_layout", defaults.active_layout),
        snap_modifier=_str_field(data, "snap_modifier", defaults.snap_modifier),
        show_welcome=_bool_field(data, "show_welcome", defaults.show_welcome),
    )


def save_config(config: Config, config_dir: Path = DEFAULT_CONFIG_DIR) -> None:
    """Write config to disk as human-readable JSON.

    Creates the config directory if it does not exist.

    Args:
        config: The Config to persist.
        config_dir: Override for the config directory.
    """
    path = get_config_path(config_dir)
    data = asdict(config)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
