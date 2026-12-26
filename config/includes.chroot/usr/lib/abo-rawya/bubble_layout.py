"""Geometry rules for the compact, centered Rawya Top Bubble."""

COMPACT_WIDTH = 300
EXPANDED_WIDTH = 560
TOP_MARGIN = 8
# Measured heights of the two states; the home keeps clear of the taller one so
# the two windows never overlap whichever state the bubble is in.
COMPACT_HEIGHT = 36
EXPANDED_HEIGHT = 160
GAP = 10


def bubble_width(expanded: bool, screen_width: int | None = None) -> int:
    """Width for the state, never wider than the screen it has to live on."""
    width = EXPANDED_WIDTH if expanded else COMPACT_WIDTH
    if isinstance(screen_width, int) and screen_width > 0:
        width = min(width, screen_width)
    return width


def bubble_position(screen_x: int, screen_y: int, screen_width: int,
                    widget_width: int, widget_height: int, top_margin: int = 8):
    """Center the bubble horizontally and keep it inside the available screen."""
    width = max(1, min(widget_width, screen_width))
    height = max(1, widget_height)
    x = screen_x + max(0, (screen_width - width) // 2)
    y = screen_y + max(0, top_margin)
    return x, y


def bubble_rect(screen_x: int, screen_y: int, screen_width: int, expanded: bool):
    """(x, y, width, height) of the top bubble for a screen."""
    width = bubble_width(expanded, screen_width)
    height = EXPANDED_HEIGHT if expanded else COMPACT_HEIGHT
    x, y = bubble_position(screen_x, screen_y, screen_width, width, height, TOP_MARGIN)
    return x, y, width, height


def home_top_offset():
    """Where the companion's home may start, clear of the bubble in any state."""
    return TOP_MARGIN + EXPANDED_HEIGHT + GAP
