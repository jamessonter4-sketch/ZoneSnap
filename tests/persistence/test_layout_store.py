"""Tests for src/persistence/layout_store.py."""

from __future__ import annotations

import json
from pathlib import Path

from src.core.models import Layout, Rect, Zone
from src.persistence.layout_store import (
    LAYOUTS_FILENAME,
    create_default_layout,
    get_layouts_path,
    load_layouts,
    save_layouts,
)


class TestGetLayoutsPath:
    def test_creates_directory(self, tmp_path: Path) -> None:
        subdir = tmp_path / "nested" / "dir"
        path = get_layouts_path(subdir)
        assert subdir.is_dir()
        assert path == subdir / LAYOUTS_FILENAME

    def test_existing_directory(self, tmp_path: Path) -> None:
        path = get_layouts_path(tmp_path)
        assert path == tmp_path / LAYOUTS_FILENAME


class TestCreateDefaultLayout:
    def test_has_two_zones(self) -> None:
        layout = create_default_layout()
        assert len(layout.zones) == 2

    def test_named_default(self) -> None:
        assert create_default_layout().name == "Default"

    def test_zones_cover_full_width(self) -> None:
        layout = create_default_layout()
        total_width = sum(z.rect.width for z in layout.zones)
        assert total_width == 5120

    def test_zones_are_adjacent(self) -> None:
        layout = create_default_layout()
        left, right = sorted(layout.zones, key=lambda z: z.rect.x)
        assert left.rect.right == right.rect.x

    def test_zones_fill_usable_height(self) -> None:
        layout = create_default_layout()
        for zone in layout.zones:
            assert zone.rect.height == 1392


class TestLoadLayouts:
    def test_missing_file_returns_default(self, tmp_path: Path) -> None:
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Default"

    def test_valid_single_layout(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Work",
                    "zones": [
                        {"name": "Main", "x": 0, "y": 0, "width": 3000, "height": 1392, "index": 0},
                        {
                            "name": "Side",
                            "x": 3000,
                            "y": 0,
                            "width": 2120,
                            "height": 1392,
                            "index": 1,
                        },
                    ],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Work"
        assert len(layouts[0].zones) == 2
        assert layouts[0].zones[0].name == "Main"
        assert layouts[0].zones[0].rect == Rect(0, 0, 3000, 1392)

    def test_valid_multiple_layouts(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "A",
                    "zones": [{"name": "Z1", "x": 0, "y": 0, "width": 5120, "height": 1392}],
                },
                {
                    "name": "B",
                    "zones": [{"name": "Z2", "x": 0, "y": 0, "width": 2560, "height": 1392}],
                },
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 2
        assert layouts[0].name == "A"
        assert layouts[1].name == "B"

    def test_malformed_json_returns_default(self, tmp_path: Path) -> None:
        (tmp_path / LAYOUTS_FILENAME).write_text("not json{{{", encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Default"

    def test_missing_layouts_key_returns_default(self, tmp_path: Path) -> None:
        (tmp_path / LAYOUTS_FILENAME).write_text('{"other": 1}', encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Default"

    def test_empty_layouts_array_returns_default(self, tmp_path: Path) -> None:
        (tmp_path / LAYOUTS_FILENAME).write_text('{"layouts": []}', encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Default"

    def test_layout_missing_name_skipped(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {"zones": [{"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100}]},
                {
                    "name": "Good",
                    "zones": [
                        {"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100},
                    ],
                },
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Good"

    def test_zone_missing_fields_skipped(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Test",
                    "zones": [
                        {"name": "Bad"},  # missing x, y, width, height
                        {"name": "Good", "x": 0, "y": 0, "width": 100, "height": 100},
                    ],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert len(layouts[0].zones) == 1
        assert layouts[0].zones[0].name == "Good"

    def test_zone_zero_width_skipped(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Test",
                    "zones": [
                        {"name": "Bad", "x": 0, "y": 0, "width": 0, "height": 100},
                        {"name": "Good", "x": 0, "y": 0, "width": 100, "height": 100},
                    ],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts[0].zones) == 1
        assert layouts[0].zones[0].name == "Good"

    def test_layout_with_no_valid_zones_skipped(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {"name": "Empty", "zones": [{"name": "Bad"}]},
                {
                    "name": "Good",
                    "zones": [
                        {"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100},
                    ],
                },
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Good"

    def test_all_layouts_invalid_returns_default(self, tmp_path: Path) -> None:
        data = {"layouts": [{"name": "Bad", "zones": [{"name": "Z"}]}]}
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert len(layouts) == 1
        assert layouts[0].name == "Default"

    def test_zone_index_defaults_to_zero(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Test",
                    "zones": [{"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100}],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert layouts[0].zones[0].index == 0

    def test_zone_index_parsed(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Test",
                    "zones": [
                        {"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100, "index": 5},
                    ],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert layouts[0].zones[0].index == 5


class TestSaveLayouts:
    def test_save_creates_file(self, tmp_path: Path) -> None:
        save_layouts([create_default_layout()], tmp_path)
        assert (tmp_path / LAYOUTS_FILENAME).exists()

    def test_save_creates_directory(self, tmp_path: Path) -> None:
        subdir = tmp_path / "new" / "dir"
        save_layouts([create_default_layout()], subdir)
        assert (subdir / LAYOUTS_FILENAME).exists()

    def test_save_structure(self, tmp_path: Path) -> None:
        layout = Layout(
            "Test",
            [Zone("A", Rect(0, 0, 100, 200), index=1)],
        )
        save_layouts([layout], tmp_path)
        data = json.loads((tmp_path / LAYOUTS_FILENAME).read_text(encoding="utf-8"))
        assert "layouts" in data
        assert len(data["layouts"]) == 1
        assert data["layouts"][0]["name"] == "Test"
        zone = data["layouts"][0]["zones"][0]
        assert zone == {"name": "A", "x": 0, "y": 0, "width": 100, "height": 200, "index": 1}

    def test_roundtrip(self, tmp_path: Path) -> None:
        original = [
            Layout(
                "Work",
                [
                    Zone("Main", Rect(0, 0, 3000, 1392), index=0),
                    Zone("Side", Rect(3000, 0, 2120, 1392), index=1),
                ],
            ),
            Layout(
                "Chill",
                [Zone("Full", Rect(0, 0, 5120, 1392), index=0)],
            ),
        ]
        save_layouts(original, tmp_path)
        loaded = load_layouts(tmp_path)
        assert len(loaded) == len(original)
        for orig, load in zip(original, loaded, strict=True):
            assert orig.name == load.name
            assert len(orig.zones) == len(load.zones)
            for oz, lz in zip(orig.zones, load.zones, strict=True):
                assert oz.name == lz.name
                assert oz.rect == lz.rect
                assert oz.index == lz.index

    def test_human_readable_format(self, tmp_path: Path) -> None:
        save_layouts([create_default_layout()], tmp_path)
        raw = (tmp_path / LAYOUTS_FILENAME).read_text(encoding="utf-8")
        assert "\n" in raw
        assert raw.endswith("\n")

    def test_save_multiple_layouts(self, tmp_path: Path) -> None:
        layouts = [
            Layout("A", [Zone("Z1", Rect(0, 0, 100, 100))]),
            Layout("B", [Zone("Z2", Rect(0, 0, 200, 200))]),
        ]
        save_layouts(layouts, tmp_path)
        data = json.loads((tmp_path / LAYOUTS_FILENAME).read_text(encoding="utf-8"))
        assert len(data["layouts"]) == 2

    def test_hotkey_roundtrip(self, tmp_path: Path) -> None:
        layouts = [
            Layout("Work", [Zone("Z", Rect(0, 0, 100, 100))], hotkey="Ctrl+Alt+1"),
        ]
        save_layouts(layouts, tmp_path)
        loaded = load_layouts(tmp_path)
        assert loaded[0].hotkey == "Ctrl+Alt+1"

    def test_hotkey_omitted_when_empty(self, tmp_path: Path) -> None:
        layouts = [Layout("Work", [Zone("Z", Rect(0, 0, 100, 100))])]
        save_layouts(layouts, tmp_path)
        data = json.loads((tmp_path / LAYOUTS_FILENAME).read_text(encoding="utf-8"))
        assert "hotkey" not in data["layouts"][0]

    def test_hotkey_default_empty(self, tmp_path: Path) -> None:
        data = {
            "layouts": [
                {
                    "name": "Test",
                    "zones": [{"name": "Z", "x": 0, "y": 0, "width": 100, "height": 100}],
                }
            ]
        }
        (tmp_path / LAYOUTS_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        layouts = load_layouts(tmp_path)
        assert layouts[0].hotkey == ""

    def test_recipes_roundtrip(self, tmp_path: Path) -> None:
        layouts = [
            Layout(
                "Work",
                [Zone("Browser", Rect(0, 0, 100, 100))],
                recipes={"Browser": r"C:\Apps\chrome.exe"},
            ),
        ]
        save_layouts(layouts, tmp_path)
        loaded = load_layouts(tmp_path)
        assert loaded[0].recipes == {"Browser": r"C:\Apps\chrome.exe"}

    def test_recipes_omitted_when_empty(self, tmp_path: Path) -> None:
        layouts = [Layout("Work", [Zone("Z", Rect(0, 0, 100, 100))])]
        save_layouts(layouts, tmp_path)
        data = json.loads((tmp_path / LAYOUTS_FILENAME).read_text(encoding="utf-8"))
        assert "recipes" not in data["layouts"][0]
