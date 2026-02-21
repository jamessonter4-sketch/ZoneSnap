"""Tests for src/core/geometry.py."""

from __future__ import annotations

from src.core.geometry import (
    find_overlapping_pairs,
    hit_test,
    validate_layout,
    validate_zones_within_bounds,
)
from src.core.models import Layout, Rect, Zone

# Standard screen for tests: 5120x1392 usable area
SCREEN = Rect(0, 0, 5120, 1392)


class TestHitTest:
    def test_cursor_inside_single_zone(self) -> None:
        zones = [Zone("A", Rect(0, 0, 500, 500), index=0)]
        assert hit_test(250, 250, zones) == zones[0]

    def test_cursor_outside_all_zones(self) -> None:
        zones = [Zone("A", Rect(0, 0, 500, 500), index=0)]
        assert hit_test(600, 600, zones) is None

    def test_empty_zone_list(self) -> None:
        assert hit_test(100, 100, []) is None

    def test_cursor_on_zone_border_top_left(self) -> None:
        zones = [Zone("A", Rect(100, 100, 200, 200), index=0)]
        assert hit_test(100, 100, zones) == zones[0]

    def test_cursor_on_zone_right_edge_excluded(self) -> None:
        zones = [Zone("A", Rect(0, 0, 100, 100), index=0)]
        assert hit_test(100, 50, zones) is None

    def test_cursor_on_zone_bottom_edge_excluded(self) -> None:
        zones = [Zone("A", Rect(0, 0, 100, 100), index=0)]
        assert hit_test(50, 100, zones) is None

    def test_adjacent_zones_no_gap(self) -> None:
        """Cursor at boundary between two adjacent zones hits the right one."""
        left = Zone("Left", Rect(0, 0, 100, 100), index=0)
        right = Zone("Right", Rect(100, 0, 100, 100), index=1)
        # x=100 is outside left (half-open), inside right
        assert hit_test(100, 50, [left, right]) == right
        # x=99 is inside left
        assert hit_test(99, 50, [left, right]) == left

    def test_overlap_highest_index_wins(self) -> None:
        """When zones overlap, the one with the highest index wins."""
        a = Zone("A", Rect(0, 0, 200, 200), index=0)
        b = Zone("B", Rect(100, 100, 200, 200), index=1)
        # Point in overlap region
        assert hit_test(150, 150, [a, b]) == b
        # Reverse list order — index still wins
        assert hit_test(150, 150, [b, a]) == b

    def test_cursor_at_screen_origin(self) -> None:
        zones = [Zone("A", Rect(0, 0, 100, 100), index=0)]
        assert hit_test(0, 0, zones) == zones[0]

    def test_cursor_at_screen_edge(self) -> None:
        """Zone covering full screen, cursor at bottom-right corner (exclusive)."""
        zones = [Zone("Full", Rect(0, 0, 5120, 1392), index=0)]
        assert hit_test(5119, 1391, zones) == zones[0]
        assert hit_test(5120, 1392, zones) is None

    def test_multiple_non_overlapping_zones(self) -> None:
        zones = [
            Zone("Left", Rect(0, 0, 2560, 1392), index=0),
            Zone("Right", Rect(2560, 0, 2560, 1392), index=1),
        ]
        assert hit_test(1000, 500, zones) == zones[0]
        assert hit_test(3000, 500, zones) == zones[1]


class TestFindOverlappingPairs:
    def test_no_overlaps(self) -> None:
        zones = [
            Zone("A", Rect(0, 0, 100, 100)),
            Zone("B", Rect(100, 0, 100, 100)),
            Zone("C", Rect(200, 0, 100, 100)),
        ]
        assert find_overlapping_pairs(zones) == []

    def test_one_overlap(self) -> None:
        a = Zone("A", Rect(0, 0, 150, 100))
        b = Zone("B", Rect(100, 0, 150, 100))
        pairs = find_overlapping_pairs([a, b])
        assert pairs == [(a, b)]

    def test_adjacent_not_overlapping(self) -> None:
        zones = [
            Zone("Left", Rect(0, 0, 2560, 1392)),
            Zone("Right", Rect(2560, 0, 2560, 1392)),
        ]
        assert find_overlapping_pairs(zones) == []

    def test_contained_zone(self) -> None:
        outer = Zone("Outer", Rect(0, 0, 500, 500))
        inner = Zone("Inner", Rect(100, 100, 50, 50))
        pairs = find_overlapping_pairs([outer, inner])
        assert pairs == [(outer, inner)]

    def test_empty_list(self) -> None:
        assert find_overlapping_pairs([]) == []

    def test_single_zone(self) -> None:
        assert find_overlapping_pairs([Zone("A", Rect(0, 0, 100, 100))]) == []

    def test_multiple_overlaps(self) -> None:
        a = Zone("A", Rect(0, 0, 200, 200))
        b = Zone("B", Rect(100, 0, 200, 200))
        c = Zone("C", Rect(150, 0, 200, 200))
        pairs = find_overlapping_pairs([a, b, c])
        assert (a, b) in pairs
        assert (a, c) in pairs
        assert (b, c) in pairs
        assert len(pairs) == 3


class TestValidateZonesWithinBounds:
    def test_all_within(self) -> None:
        zones = [
            Zone("A", Rect(0, 0, 2560, 1392)),
            Zone("B", Rect(2560, 0, 2560, 1392)),
        ]
        assert validate_zones_within_bounds(zones, SCREEN) == []

    def test_extends_right(self) -> None:
        zone = Zone("Wide", Rect(4000, 0, 2000, 1392))
        result = validate_zones_within_bounds([zone], SCREEN)
        assert result == [zone]

    def test_extends_below(self) -> None:
        zone = Zone("Tall", Rect(0, 1000, 500, 500))
        result = validate_zones_within_bounds([zone], SCREEN)
        assert result == [zone]

    def test_negative_origin(self) -> None:
        zone = Zone("Neg", Rect(-10, 0, 500, 500))
        result = validate_zones_within_bounds([zone], SCREEN)
        assert result == [zone]

    def test_exactly_fills_screen(self) -> None:
        zone = Zone("Full", Rect(0, 0, 5120, 1392))
        assert validate_zones_within_bounds([zone], SCREEN) == []

    def test_empty_list(self) -> None:
        assert validate_zones_within_bounds([], SCREEN) == []


class TestValidateLayout:
    def test_valid_layout(self) -> None:
        layout = Layout(
            "Good",
            [
                Zone("Left", Rect(0, 0, 2560, 1392), index=0),
                Zone("Right", Rect(2560, 0, 2560, 1392), index=1),
            ],
        )
        assert validate_layout(layout, SCREEN) == []

    def test_empty_layout(self) -> None:
        layout = Layout("Empty")
        errors = validate_layout(layout, SCREEN)
        assert len(errors) == 1
        assert "at least one zone" in errors[0]

    def test_duplicate_zone_names(self) -> None:
        layout = Layout(
            "Dupes",
            [
                Zone("Same", Rect(0, 0, 100, 100)),
                Zone("Same", Rect(200, 0, 100, 100)),
            ],
        )
        errors = validate_layout(layout, SCREEN)
        assert any("Duplicate zone name" in e for e in errors)

    def test_overlapping_zones(self) -> None:
        layout = Layout(
            "Overlap",
            [
                Zone("A", Rect(0, 0, 200, 200)),
                Zone("B", Rect(100, 0, 200, 200)),
            ],
        )
        errors = validate_layout(layout, SCREEN)
        assert any("overlap" in e.lower() for e in errors)

    def test_out_of_bounds_zone(self) -> None:
        layout = Layout(
            "OOB",
            [Zone("Off", Rect(5000, 0, 500, 500))],
        )
        errors = validate_layout(layout, SCREEN)
        assert any("outside screen bounds" in e for e in errors)

    def test_multiple_errors(self) -> None:
        layout = Layout(
            "Bad",
            [
                Zone("A", Rect(0, 0, 200, 200)),
                Zone("A", Rect(100, 0, 200, 200)),  # duplicate name + overlap
            ],
        )
        errors = validate_layout(layout, SCREEN)
        assert len(errors) >= 2
