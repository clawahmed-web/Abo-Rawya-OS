"""Windows the island adopts when they are dropped on it.

A window has no progress bar of its own, so the island does what it can prove:
it takes the window when its title bar comes to rest over the island, shows it
as a running task, and calls it finished when the window closes. An application
that does publish progress (through island_tasks) gets a real bar on the same
row.

Nothing here talks to KWin; the caller supplies the window list, so the rule is
plain geometry and can be tested without a session.
"""

DWELL_SECONDS = 1.5


def overlaps(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def title_band(window, band=32):
    """The strip of a window a person actually drags: its title bar."""
    x, y, width, height = window
    return x, y, width, min(band, height)


def candidate(windows, island_rect, dwell, dwell_seconds=None):
    """The window resting on the island long enough to be adopted.

    `dwell` maps window id to the moment it first touched the island; it is
    updated in place so the caller keeps one record per window.
    """
    import time

    now = time.monotonic()
    dwell_seconds = DWELL_SECONDS if dwell_seconds is None else dwell_seconds
    present = set()
    chosen = None
    for window in windows:
        window_id = window.get("id")
        if not window_id or not window.get("visible", True):
            continue
        present.add(window_id)
        geometry = (window["x"], window["y"], window["w"], window["h"])
        if overlaps(title_band(geometry), island_rect):
            first = dwell.setdefault(window_id, now)
            if chosen is None and now - first >= dwell_seconds:
                chosen = window
        else:
            dwell.pop(window_id, None)
    for window_id in list(dwell):
        if window_id not in present:
            dwell.pop(window_id, None)
    return chosen


def still_open(window_id, windows):
    return any(window.get("id") == window_id and window.get("visible", True)
               for window in windows)


PERCH_OVERLAP = 6


def perch(windows, mascot_rect):
    """Where the companion sits on the window it is standing on, or None.

    It stands on the title bar's top edge, so it rides along when the window
    moves and stays visible when the window is raised.
    """
    mx, my, mw, mh = mascot_rect
    foot_x = mx + mw // 2
    foot_y = my + mh
    best = None
    for window in windows:
        if not window.get("visible", True):
            continue
        wx, wy, ww, wh = window["x"], window["y"], window["w"], window["h"]
        if not (wx <= foot_x <= wx + ww and wy <= foot_y <= wy + wh):
            continue
        if best is None or wy < best["y"]:
            best = window
    if best is None:
        return None
    x = min(max(mx, best["x"]), best["x"] + best["w"] - mw)
    y = best["y"] - mh + PERCH_OVERLAP
    return x, max(0, y)
