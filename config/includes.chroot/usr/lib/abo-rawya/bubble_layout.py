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


# --- Dynamic island -------------------------------------------------------
# One floating element at the top centre. Collapsed it is a pill that holds the
# mascot and the clock; expanded it grows to hold the shortcuts and the home
# controls that used to live in their own window.
ISLAND_HEIGHT = 46
ISLAND_WIDTH = 320
ISLAND_EXPANDED_HEIGHT = 210
ISLAND_RADIUS = 23
ISLAND_TOP_MARGIN = 8
ISLAND_MASCOT = 34
ISLAND_PADDING = 10


def island_size(expanded: bool, screen_width: int | None = None):
    """(width, height) of the island in the requested state."""
    width = EXPANDED_WIDTH if expanded else ISLAND_WIDTH
    height = ISLAND_EXPANDED_HEIGHT if expanded else ISLAND_HEIGHT
    if isinstance(screen_width, int) and screen_width > 0:
        width = min(width, screen_width)
    return width, height


def island_rect(screen_x: int, screen_y: int, screen_width: int, expanded: bool):
    """(x, y, width, height) of the island for a screen."""
    width, height = island_size(expanded, screen_width)
    x, y = bubble_position(screen_x, screen_y, screen_width, width, height, ISLAND_TOP_MARGIN)
    return x, y, width, height


def mascot_rect(island_x: int, island_y: int, island_width: int, island_height: int,
                rtl: bool = False, size: int = ISLAND_MASCOT):
    """Square the mascot occupies inside the island, never taller than it."""
    room = max(8, min(island_height - ISLAND_PADDING, island_width - 2 * ISLAND_PADDING))
    side = max(8, min(int(size), room))
    y = island_y + (island_height - side) // 2
    x = island_x + island_width - ISLAND_PADDING - side if rtl else island_x + ISLAND_PADDING
    return x, y, side, side


SLIM_HEIGHT = 6
SLIM_WIDTH = 180


def island_state(maximized: bool, hovered: bool, pinned: bool = False) -> str:
    """Which shape the island takes right now.

    A maximized window owns the top of the screen, so the island shrinks to a
    thin line there instead of sitting on the window's title bar. Hovering, or
    pinning it open, always brings it back.
    """
    if hovered or pinned:
        return "expanded"
    if maximized:
        return "slim"
    return "collapsed"


def island_rect_state(screen_x: int, screen_y: int, screen_width: int, state: str):
    """(x, y, width, height) of the island for one state."""
    if state == "slim":
        width = min(SLIM_WIDTH, screen_width) if screen_width > 0 else SLIM_WIDTH
        x, y = bubble_position(screen_x, screen_y, screen_width, width, SLIM_HEIGHT, 0)
        return x, y, width, SLIM_HEIGHT
    width, height = island_size(state == "expanded", screen_width)
    x, y = bubble_position(screen_x, screen_y, screen_width, width, height, ISLAND_TOP_MARGIN)
    return x, y, width, height
