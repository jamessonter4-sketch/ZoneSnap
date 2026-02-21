"""Zone editor for ZoneSnap.

Provides a scaled canvas (~800x220px) representing the 5120x1392 usable
screen area. Users can draw, resize, and delete zones with the mouse.

Features:
- Click-and-drag to draw new zones
- Drag zone edges/corners to resize
- Right-click or Delete key to remove a zone
- Overlap prevention with visual warning
- Save/load/rename/delete layouts
"""

from __future__ import annotations

from src.core.models import Layout


class ZoneEditor:
    """Visual zone editor with a scaled canvas.

    The canvas maps screen coordinates (5120x1392) to widget coordinates
    (~800x220). All drawing operations scale between the two.

    This will be a PySide6 QWidget/QDialog subclass in implementation.
    """

    # Scale factor: canvas pixels / screen pixels
    CANVAS_WIDTH: int = 800
    CANVAS_HEIGHT: int = 220

    def __init__(self, layout: Layout) -> None:
        """Initialise the editor with an existing layout.

        Args:
            layout: The layout to edit. A copy is made internally so
                    the original is not modified until save.
        """
        ...

    def screen_to_canvas(self, x: int, y: int) -> tuple[float, float]:
        """Convert screen pixel coordinates to canvas widget coordinates.

        Args:
            x: Screen X coordinate.
            y: Screen Y coordinate.

        Returns:
            Tuple of (canvas_x, canvas_y).
        """
        ...

    def canvas_to_screen(self, cx: float, cy: float) -> tuple[int, int]:
        """Convert canvas widget coordinates to screen pixel coordinates.

        Args:
            cx: Canvas X coordinate.
            cy: Canvas Y coordinate.

        Returns:
            Tuple of (screen_x, screen_y).
        """
        ...

    def get_layout(self) -> Layout:
        """Return the current state of the layout being edited.

        Returns:
            A Layout instance reflecting the current editor state.
        """
        ...
