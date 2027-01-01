"""What is playing: read from what playerctl prints, never remembered.

playerctl is asked for three lines in a fixed order (status, artist, title), so
this file only reads that answer. A player that says nothing, or says something
this file does not recognise, is reported as unknown rather than as stopped.
"""
STATES = {"playing": "playing", "paused": "paused", "stopped": "stopped"}
UNKNOWN = "unknown"
ARABIC = {"playing": "بيشتغل", "paused": "متوقف مؤقتًا", "stopped": "متوقف", UNKNOWN: "مش معروف"}


def state_from(text):
    """One player state word, folded to playing, paused, stopped or unknown."""
    if not isinstance(text, str):
        raise ValueError("A state is text")
    word = text.strip().lower()
    return STATES.get(word, UNKNOWN)


def parse_metadata(text):
    """The three lines playerctl was asked for: status, artist, title."""
    if not isinstance(text, str):
        raise ValueError("An answer is text")
    lines = text.splitlines()
    if len(lines) < 3:
        return {"state": UNKNOWN, "artist": "", "title": ""}
    return {"state": state_from(lines[0]), "artist": lines[1].strip(),
            "title": lines[2].strip()}


def progress(position_us, length_us):
    """How far into the track, as a whole percentage, or None when it makes none."""
    try:
        position, length = int(str(position_us).strip()), int(str(length_us).strip())
    except (TypeError, ValueError):
        return None
    if length <= 0 or position < 0 or position > length:
        return None
    return round(100 * position / length)


def describe(entry, language=None):
    """One Arabic line for the bar: what it is doing, and what it is."""
    from localization import translate
    if not isinstance(entry, dict) or "state" not in entry:
        raise ValueError("A track has a state")
    state = entry["state"] if entry["state"] in ARABIC else UNKNOWN
    head = ARABIC[state]
    title = (entry.get("title") or "").strip()
    artist = (entry.get("artist") or "").strip()
    if not title:
        return head
    return head + ": " + title + (" — " + artist if artist else "")
