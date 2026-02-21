"""Tests for src/core/models.py."""

from __future__ import annotations

import pytest

from src.core.models import Config, Layout, Rect, Zone


class TestRect:
    def test_right_and_bottom(self) -> None:
        r = Rect(10, 20, 100, 50)
        assert r.right == 110
        assert r.bottom == 70

    def test_area(self) -> None:
        assert Rect(0, 0, 100, 200).area() == 20_000

    def test_contains_point_inside(self) -> None:
        r = Rect(100, 100, 200, 200)
        assert r.contains_point(150, 150)

    def test_contains_point_top_left_corner(self) -> None:
        r = Rect(100, 100, 200, 200)
        assert r.contains_point(100, 100)

    def test_contains_point_right_edge_excluded(self) -> None:
        r = Rect(100, 100, 200, 200)
        assert not r.contains_point(300, 150)

    def test_contains_point_bottom_edge_excluded(self) -> None:
        r = Rect(100, 100, 200, 200)
        assert not r.contains_point(150, 300)

    def test_contains_point_outside(self) -> None:
        r = Rect(100, 100, 200, 200)
        assert not r.contains_point(50, 50)

    def test_contains_point_just_inside_right(self) -> None:
        r = Rect(0, 0, 100, 100)
        assert r.contains_point(99, 99)

    def test_intersects_overlapping(self) -> None:
        a = Rect(0, 0, 100, 100)
        b = Rect(50, 50, 100, 100)
        assert a.intersects(b)
        assert b.intersects(a)

    def test_intersects_adjacent_horizontal(self) -> None:
        a = Rect(0, 0, 100, 100)
        b = Rect(100, 0, 100, 100)
        assert not a.intersects(b)

    def test_intersects_adjacent_vertical(self) -> None:
        a = Rect(0, 0, 100, 100)
        b = Rect(0, 100, 100, 100)
        assert not a.intersects(b)

    def test_intersects_no_overlap(self) -> None:
        a = Rect(0, 0, 50, 50)
        b = Rect(200, 200, 50, 50)
        assert not a.intersects(b)

    def test_intersects_contained(self) -> None:
        outer = Rect(0, 0, 500, 500)
        inner = Rect(100, 100, 50, 50)
        assert outer.intersects(inner)
        assert inner.intersects(outer)

    def test_frozen(self) -> None:
        r = Rect(0, 0, 10, 10)
        with pytest.raises(AttributeError):
            r.x = 5  # type: ignore[misc]

    def test_zero_width_raises(self) -> None:
        with pytest.raises(ValueError, match="width must be positive"):
            Rect(0, 0, 0, 10)

    def test_negative_height_raises(self) -> None:
        with pytest.raises(ValueError, match="height must be positive"):
            Rect(0, 0, 10, -5)

    def test_negative_coordinates_allowed(self) -> None:
        r = Rect(-10, -20, 100, 200)
        assert r.x == -10
        assert r.right == 90


class TestZone:
    def test_default_index(self) -> None:
        z = Zone("Test", Rect(0, 0, 100, 100))
        assert z.index == 0

    def test_custom_index(self) -> None:
        z = Zone("Test", Rect(0, 0, 100, 100), index=3)
        assert z.index == 3


class TestLayout:
    def test_zone_names_sorted_by_index(self) -> None:
        layout = Layout(
            "Test",
            [
                Zone("C", Rect(200, 0, 100, 100), index=2),
                Zone("A", Rect(0, 0, 100, 100), index=0),
                Zone("B", Rect(100, 0, 100, 100), index=1),
            ],
        )
        assert layout.zone_names() == ["A", "B", "C"]

    def test_zone_names_empty(self) -> None:
        layout = Layout("Empty")
        assert layout.zone_names() == []


class TestConfig:
    def test_defaults(self) -> None:
        c = Config()
        assert c.hotkey == "Ctrl+Alt+Z"
        assert c.gap_px == 0
        assert c.active_layout == "Default"
        assert c.snap_modifier == "Shift"

    def test_custom_values(self) -> None:
        c = Config(hotkey="Ctrl+Shift+Z", gap_px=4, active_layout="Work")
        assert c.hotkey == "Ctrl+Shift+Z"
        assert c.gap_px == 4
        assert c.active_layout == "Work"
