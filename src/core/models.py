"""Core data models for ZoneSnap.

Defines the foundational dataclasses used throughout the application:
- Rect: axis-aligned rectangle in screen coordinates
- Zone: named screen region that windows snap into
- Layout: named collection of non-overlapping zones
- Config: user preferences persisted to config.json

This module has zero dependencies on src/ui/, src/platform/, or PySide6.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in screen pixel coordinates.

    Origin is top-left of the screen. All values are in pixels.
    Width and height must be positive.
    """

    x: int
    y: int
    width: int
    height: int

    def __post_init__(self) -> None:
        if self.width <= 0:
            raise ValueError(f"width must be positive, got {self.width}")
        if self.height <= 0:
            raise ValueError(f"height must be positive, got {self.height}")

    @property
    def right(self) -> int:
        """X coordinate of the right edge."""
        return self.x + self.width

    @property
    def bottom(self) -> int:
        """Y coordinate of the bottom edge."""
        return self.y + self.height

    def contains_point(self, px: int, py: int) -> bool:
        """Return True if the point (px, py) lies inside this rectangle.

        Points on the left/top borders are included.
        Points on the right/bottom borders are excluded (half-open interval).
        """
        return self.x <= px < self.right and self.y <= py < self.bottom

    def intersects(self, other: Rect) -> bool:
        """Return True if this rectangle overlaps with *other*.

        Adjacent rectangles (sharing an edge but no area) do NOT intersect.
        """
        return (
            self.x < other.right
            and other.x < self.right
            and self.y < other.bottom
            and other.y < self.bottom
        )

    def area(self) -> int:
        """Return the area in square pixels."""
        return self.width * self.height


@dataclass
class Zone:
    """A named rectangular region on screen that windows can snap into.

    Attributes:
        name: Display label shown on the overlay, e.g. "Browser", "Terminal".
        rect: Position and size in screen pixels.
        index: Order within the layout. Used for keyboard shortcuts (1-9)
               and as tie-breaker for overlapping zones in manual JSON.
    """

    name: str
    rect: Rect
    index: int = 0


@dataclass
class Layout:
    """A named collection of non-overlapping zones.

    Attributes:
        name: Unique display name, e.g. "Deep Work", "Research Mode".
        zones: Ordered list of zones. Should not overlap (enforced by editor).
        hotkey: Optional hotkey string for instant switching (e.g. "Ctrl+Alt+1").
        recipes: Map of zone_name → exe_path for quick-launch.
    """

    name: str
    zones: list[Zone] = field(default_factory=list)
    hotkey: str = ""
    recipes: dict[str, str] = field(default_factory=dict)

    def zone_names(self) -> list[str]:
        """Return a list of zone names in index order."""
        return [z.name for z in sorted(self.zones, key=lambda z: z.index)]


@dataclass
class Config:
    """User preferences persisted to config.json.

    All fields have sensible defaults so a missing or empty config file
    produces a working configuration.
    """

    hotkey: str = "Ctrl+Alt+Z"
    gap_px: int = 0
    active_layout: str = "Default"
    snap_modifier: str = "Shift"
    show_welcome: bool = True
