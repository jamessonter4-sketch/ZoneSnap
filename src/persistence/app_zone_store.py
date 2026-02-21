"""Per-app zone memory persistence for ZoneSnap.

Reads and writes app-zones.json from %APPDATA%\\ZoneSnap\\. Maps
executable paths to their last-used zone name per layout.

Schema:
    {
        "mappings": {
            "C:\\path\\to\\app.exe": {
                "layout_name": "zone_name"
            }
        }
    }

This module must NOT import from src/ui/ or PySide6.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

DEFAULT_CONFIG_DIR: Path = Path.home() / "AppData" / "Roaming" / "ZoneSnap"
APP_ZONES_FILENAME: str = "app-zones.json"


class AppZoneMemory:
    """In-memory store for per-app zone assignments, backed by JSON file."""

    def __init__(self, config_dir: Path = DEFAULT_CONFIG_DIR) -> None:
        self._config_dir = config_dir
        self._mappings: dict[str, dict[str, str]] = {}
        self._load()

    def _path(self) -> Path:
        return self._config_dir / APP_ZONES_FILENAME

    def _load(self) -> None:
        """Load mappings from disk."""
        path = self._path()
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            log.warning("Could not read %s, starting with empty app-zone memory", path)
            return
        if isinstance(data, dict):
            raw = data.get("mappings", {})
            if isinstance(raw, dict):
                for exe, layouts in raw.items():
                    if isinstance(exe, str) and isinstance(layouts, dict):
                        self._mappings[exe.lower()] = {
                            k: v
                            for k, v in layouts.items()
                            if isinstance(k, str) and isinstance(v, str)
                        }

    def save(self) -> None:
        """Persist mappings to disk."""
        self._config_dir.mkdir(parents=True, exist_ok=True)
        data: dict[str, Any] = {"mappings": self._mappings}
        self._path().write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def record(self, exe_path: str, layout_name: str, zone_name: str) -> None:
        """Record that an app was snapped to a zone.

        Args:
            exe_path: Full path to the executable.
            layout_name: Name of the active layout.
            zone_name: Name of the zone the window was snapped to.
        """
        key = exe_path.lower()
        if key not in self._mappings:
            self._mappings[key] = {}
        self._mappings[key][layout_name] = zone_name
        self.save()

    def get_zone(self, exe_path: str, layout_name: str) -> str | None:
        """Look up the remembered zone for an app in a layout.

        Args:
            exe_path: Full path to the executable.
            layout_name: Name of the active layout.

        Returns:
            Zone name if found, None otherwise.
        """
        layouts = self._mappings.get(exe_path.lower())
        if layouts is None:
            return None
        return layouts.get(layout_name)

    def get_all_for_layout(self, layout_name: str) -> dict[str, str]:
        """Get all app→zone mappings for a specific layout.

        Args:
            layout_name: Name of the layout.

        Returns:
            Dict mapping exe_path → zone_name.
        """
        result: dict[str, str] = {}
        for exe, layouts in self._mappings.items():
            zone = layouts.get(layout_name)
            if zone is not None:
                result[exe] = zone
        return result
