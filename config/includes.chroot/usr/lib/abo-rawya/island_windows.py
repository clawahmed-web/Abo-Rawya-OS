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
