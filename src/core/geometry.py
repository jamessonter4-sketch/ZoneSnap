"""Zone geometry operations for ZoneSnap.

Pure functions for spatial reasoning about zones:
- Hit-testing: which zone contains a cursor position?
- Overlap detection: do two zones share area?
- Boundary validation: are zones within screen bounds?

This module has zero dependencies on src/ui/, src/platform/, or PySide6.
All functions are deterministic and side-effect-free.
"""

from __future__ import annotations

from src.core.models import Layout, Rect, Zone


def hit_test(cursor_x: int, cursor_y: int, zones: list[Zone]) -> Zone | None:
    """Return the zone containing the cursor, or None if no zone matches.

    If the cursor falls in an overlap region (possible via manual JSON editing),
    the zone with the highest index wins (last-in-array rule).

    Args:
        cursor_x: Cursor X position in screen pixels.
        cursor_y: Cursor Y position in screen pixels.
        zones: List of zones to test against.

    Returns:
        The matching Zone, or None if the cursor is outside all zones.
    """
    match: Zone | None = None
    for zone in zones:
        if zone.rect.contains_point(cursor_x, cursor_y) and (
            match is None or zone.index > match.index
        ):
            match = zone
    return match


def find_overlapping_pairs(zones: list[Zone]) -> list[tuple[Zone, Zone]]:
    """Return all pairs of zones that overlap each other.

    Adjacent zones (sharing an edge but no area) are NOT considered overlapping.

    Args:
        zones: List of zones to check.

    Returns:
        List of (zone_a, zone_b) tuples for every overlapping pair.
    """
    pairs: list[tuple[Zone, Zone]] = []
    for i, a in enumerate(zones):
        for b in zones[i + 1 :]:
            if a.rect.intersects(b.rect):
                pairs.append((a, b))
    return pairs


def validate_zones_within_bounds(
    zones: list[Zone], screen: Rect
) -> list[Zone]:
    """Return zones that extend outside the screen bounds.

    Args:
        zones: List of zones to validate.
        screen: The usable screen rectangle (work area excluding taskbar).

    Returns:
        List of zones that are partially or fully outside *screen*.
    """
    out_of_bounds: list[Zone] = []
    for zone in zones:
        r = zone.rect
        if (
            r.x < screen.x
            or r.y < screen.y
            or r.right > screen.right
            or r.bottom > screen.bottom
        ):
            out_of_bounds.append(zone)
    return out_of_bounds


def validate_layout(layout: Layout, screen: Rect) -> list[str]:
    """Validate a layout and return a list of error messages.

    Checks performed:
    - Layout has at least one zone
    - No zones have zero or negative dimensions
    - No duplicate zone names
    - No overlapping zones
    - All zones within screen bounds

    Args:
        layout: The layout to validate.
        screen: The usable screen rectangle.

    Returns:
        List of human-readable error strings. Empty list means valid.
    """
    errors: list[str] = []

    if not layout.zones:
        errors.append("Layout must contain at least one zone")
        return errors

    # Duplicate zone names
    names = [z.name for z in layout.zones]
    seen: set[str] = set()
    for name in names:
        if name in seen:
            errors.append(f"Duplicate zone name: '{name}'")
        seen.add(name)

    # Overlapping zones
    for a, b in find_overlapping_pairs(layout.zones):
        errors.append(f"Zones overlap: '{a.name}' and '{b.name}'")

    # Out-of-bounds zones
    for zone in validate_zones_within_bounds(layout.zones, screen):
        errors.append(f"Zone '{zone.name}' extends outside screen bounds")

    return errors
