"""Zone overlay window for ZoneSnap.

Displays a full-screen, translucent, topmost overlay showing zone boundaries
and labels. Handles cursor tracking during Shift+drag for zone hit-testing
and triggers window snapping on drop.

Visual style:
- Background: rgba(20, 20, 30, 0.7)
- Zone borders: light colour, 1-2px
- Zone labels: clean sans-serif, centred in each zone
- Highlighted zone: brighter border + subtle fill change
"""

from __future__ import annotations

from src.core.models import Layout, Zone


class ZoneOverlay:
    """Full-screen overlay that shows zones and handles snap interactions.

    Lifecycle:
    1. Created once at app startup (hidden).
    2. Shown/hidden via hotkey toggle or tray menu.
    3. While visible and Shift is held during drag, tracks cursor
       and highlights the zone under the cursor.
    4. On mouse release in a zone, snaps the dragged window.

    This will be a PySide6 QWidget subclass in implementation.
    """

    def __init__(self, layout: Layout) -> None:
        """Initialise the overlay with the given layout.

        Args:
            layout: The active layout whose zones to display.
        """
        ...

    def show_overlay(self) -> None:
        """Show the overlay on top of all windows.

        Sets window flags for topmost, frameless, translucent.
        Covers the full work area.
        """
        ...

    def hide_overlay(self) -> None:
        """Hide the overlay. Snapped windows remain in position."""
        ...

    def toggle(self) -> None:
        """Toggle overlay visibility."""
        ...

    def update_layout(self, layout: Layout) -> None:
        """Switch to a different layout and redraw zones.

        Args:
            layout: The new layout to display.
        """
        ...

    def _highlight_zone(self, zone: Zone | None) -> None:
        """Highlight the given zone (or clear highlight if None).

        Args:
            zone: The zone to highlight, or None to clear.
        """
        ...
