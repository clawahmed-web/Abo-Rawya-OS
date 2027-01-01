"""Where the bubble sits when there is more than one screen.

`bubble_layout` centres the bubble on one screen and `display_layout` holds the
arrangement of several. This module joins them: it puts the bubble on the screen the
owner is working on, keeps it inside that screen, and falls back to the primary
screen rather than guessing when the cursor is on no screen at all.

The rules, and they are the whole design:

* The bubble goes on the screen the cursor is on, not always on the primary. A bubble
  that stays on the laptop screen while the owner works on the big one is a bubble he
  has to go looking for.
* It never lands in a gap between screens, because a window there is a window lost.
  A cursor in a gap falls back to the primary screen and the answer says so.
* It stays inside the screen it was given: the width is clamped to the screen and the
  top margin is kept, so it cannot hang off an edge.
* Nothing here moves a window. It answers where the bubble would go, and whether that
  is a different place from where it was.
"""
import bubble_layout
import display_layout

BAD_SIZE = "مقاس الفقاعة لازم يكون عرض وارتفاع موجبين."
BAD_POINT = "المؤشر محتاج إحداثيات صحيحة."

ON_CURSOR = "الفقاعة على شاشة «{}»."
FELL_BACK = "المؤشر مش على أي شاشة، فالفقاعة رجعت لشاشة «{}»."


def _size(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(BAD_SIZE)
    width, height = value
    for number in (width, height):
        if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
            raise ValueError(BAD_SIZE)
    return int(width), int(height)


def _point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(BAD_POINT)
    for number in value:
        if isinstance(number, bool) or not isinstance(number, int):
            raise ValueError(BAD_POINT)
    return int(value[0]), int(value[1])


def _screen_of(checked, name):
    for item in checked:
        if item["name"] == name:
            return item
    raise ValueError("الشاشة «{}» مش في الترتيب.".format(name))


def place(layout, size, cursor=None):
    """Where the bubble goes, and which screen it lands on."""
    width, height = _size(size)
    checked = display_layout.screens(layout)
    fell_back = False
    if cursor is None:
        name = display_layout.primary(layout)
    else:
        left, top = _point(cursor)
        found = display_layout.screen_at(layout, (left, top))
        if found is None:
            fell_back = True
            name = display_layout.primary(layout)
        else:
            name = found
    screen = _screen_of(checked, name)
    start_x, start_y = screen["position"]
    screen_width, _ = screen["size"]
    drawn_width = bubble_layout.bubble_width(False, screen_width)
    x, y = bubble_layout.bubble_position(start_x, start_y, screen_width,
                                        drawn_width, height, bubble_layout.TOP_MARGIN)
    return {"screen": name, "x": x, "y": y, "width": drawn_width, "height": height,
            "fell_back": fell_back,
            "reason": FELL_BACK.format(name) if fell_back else ON_CURSOR.format(name)}


def moved(previous, current):
    """Whether the bubble has to be moved for the new answer."""
    if not isinstance(previous, dict) or not isinstance(current, dict):
        raise ValueError("المقارنة محتاجة نتيجتين.")
    return any(previous.get(key) != current.get(key) for key in ("screen", "x", "y"))
