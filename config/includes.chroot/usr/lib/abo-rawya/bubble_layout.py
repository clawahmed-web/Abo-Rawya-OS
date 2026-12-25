"""Geometry rules for the compact, centered Rawya Top Bubble."""

COMPACT_WIDTH = 300
EXPANDED_WIDTH = 560


def bubble_width(expanded: bool) -> int:
    return EXPANDED_WIDTH if expanded else COMPACT_WIDTH


def bubble_position(screen_x: int, screen_y: int, screen_width: int,
                    widget_width: int, widget_height: int, top_margin: int = 8):
    """Center the bubble horizontally and keep it inside the available screen."""
    width = max(1, min(widget_width, screen_width))
    height = max(1, widget_height)
    x = screen_x + max(0, (screen_width - width) // 2)
    y = screen_y + max(0, top_margin)
    return x, y
