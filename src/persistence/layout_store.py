"""Layout file I/O for ZoneSnap.

Reads and writes layouts.json from %APPDATA%\\ZoneSnap\\. Handles
missing files, malformed JSON, and structural validation.

This module must NOT import from src/ui/ or PySide6.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from src.core.models import Layout, Rect, Zone

log = logging.getLogger(__name__)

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
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / LAYOUTS_FILENAME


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
    path = config_dir / LAYOUTS_FILENAME
    if not path.exists():
        return [create_default_layout()]

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        log.warning("Could not read %s, using default layout", path)
        return [create_default_layout()]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        log.warning("Malformed JSON in %s, using default layout", path)
        return [create_default_layout()]

    if not isinstance(data, dict) or "layouts" not in data:
        log.warning("Missing 'layouts' key in %s, using default layout", path)
        return [create_default_layout()]

    raw_layouts = data["layouts"]
    if not isinstance(raw_layouts, list) or len(raw_layouts) == 0:
        log.warning("Empty or invalid layouts array in %s, using default layout", path)
        return [create_default_layout()]

    layouts: list[Layout] = []
    for raw_layout in raw_layouts:
        parsed = _parse_layout(raw_layout)
        if parsed is not None:
            layouts.append(parsed)

    if not layouts:
        log.warning("No valid layouts found in %s, using default layout", path)
        return [create_default_layout()]

    return layouts


def save_layouts(layouts: list[Layout], config_dir: Path = DEFAULT_CONFIG_DIR) -> None:
    """Write all layouts to disk as human-readable JSON.

    Creates the config directory if it does not exist.

    Args:
        layouts: List of layouts to persist.
        config_dir: Override for the config directory.
    """
    path = get_layouts_path(config_dir)
    data = {
        "layouts": [_layout_to_dict(layout) for layout in layouts],
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def create_default_layout() -> Layout:
    """Create a default two-zone layout splitting the screen in half.

    Uses 5120x1392 as the default usable area (5120x1440 minus ~48px taskbar).

    Returns:
        A Layout named "Default" with two equal zones.
    """
    return Layout(
        name="Default",
        zones=[
            Zone("Left", Rect(0, 0, 2560, 1392), index=0),
            Zone("Right", Rect(2560, 0, 2560, 1392), index=1),
        ],
    )


def _parse_zone(data: Any) -> Zone | None:
    """Parse a zone dict into a Zone, or None if invalid."""
    if not isinstance(data, dict):
        return None

    name = data.get("name")
    if not isinstance(name, str) or not name:
        return None

    try:
        x = int(data["x"])
        y = int(data["y"])
        width = int(data["width"])
        height = int(data["height"])
    except (KeyError, TypeError, ValueError):
        return None

    index = data.get("index", 0)
    if not isinstance(index, int):
        index = 0

    try:
        rect = Rect(x, y, width, height)
    except ValueError:
        return None

    return Zone(name=name, rect=rect, index=index)


def _parse_layout(data: Any) -> Layout | None:
    """Parse a layout dict into a Layout, or None if invalid."""
    if not isinstance(data, dict):
        return None

    name = data.get("name")
    if not isinstance(name, str) or not name:
        return None

    raw_zones = data.get("zones", [])
    if not isinstance(raw_zones, list):
        return None

    zones: list[Zone] = []
    for raw_zone in raw_zones:
        zone = _parse_zone(raw_zone)
        if zone is not None:
            zones.append(zone)

    if not zones:
        return None

    hotkey = data.get("hotkey", "")
    if not isinstance(hotkey, str):
        hotkey = ""

    raw_recipes = data.get("recipes", {})
    recipes: dict[str, str] = {}
    if isinstance(raw_recipes, dict):
        for k, v in raw_recipes.items():
            if isinstance(k, str) and isinstance(v, str):
                recipes[k] = v

    return Layout(name=name, zones=zones, hotkey=hotkey, recipes=recipes)


def _layout_to_dict(layout: Layout) -> dict[str, Any]:
    """Serialise a Layout to a JSON-compatible dict."""
    d: dict[str, Any] = {
        "name": layout.name,
        "zones": [
            {
                "name": zone.name,
                "x": zone.rect.x,
                "y": zone.rect.y,
                "width": zone.rect.width,
                "height": zone.rect.height,
                "index": zone.index,
            }
            for zone in layout.zones
        ],
    }
    if layout.hotkey:
        d["hotkey"] = layout.hotkey
    if layout.recipes:
        d["recipes"] = layout.recipes
    return d
