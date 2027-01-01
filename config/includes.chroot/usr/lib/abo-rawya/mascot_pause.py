"""When the mascot stops, why, and what it keeps doing.

A mascot that keeps dancing through a game, or keeps watching in an incognito window,
is a mascot the owner turns off for good. This module decides the pause from the
signals it is given, and says plainly what a pause does and does not stop.

The rules, and they are the whole design:

* The owner's own pause wins. While it is on, nothing else lifts it and no signal
  overrides it; only the owner turns it off.
* A game, a fullscreen window, an incognito window, or a focus session pauses the
  mascot by itself, and each one is named in the answer so the owner can see why it
  went quiet.
* Incognito also stops the observations. A paused mascot still gets no cursor or
  window geometry in that mode, so nothing is watched while the owner thinks nothing
  is.
* A pause never stops the security side. Updates, scans and the record keep working,
  and the answer says so, because "paused" must not read as "unprotected".
* Nothing here reads a process list or a window. The caller hands in the signals.
"""
MANUAL = "manual"
GAME = "game"
FULLSCREEN = "fullscreen"
INCOGNITO = "incognito"
FOCUS = "focus"

AUTOMATIC = (GAME, FULLSCREEN, INCOGNITO, FOCUS)
SIGNALS = (MANUAL, GAME, FULLSCREEN, INCOGNITO, FOCUS)

ALWAYS_ON = ("updates", "scans", "record")

BAD_SIGNALS = "الإشارات لازم تكون قاموس."
UNKNOWN_SIGNAL = "الإشارة «{}» مش معروفة."
BAD_VALUE = "الإشارة «{}» لازم تكون أيوه أو لأ."

PAUSED = "الماسك واقف: {}."
RUNNING = "الماسك شغال."
MANUAL_LINE = "الوقفة دي وقفتك إنت، ومحدش بيرفعها غيرك."


def _signals(value):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(BAD_SIGNALS)
    checked = {}
    for name, flag in value.items():
        if name not in SIGNALS:
            raise ValueError(UNKNOWN_SIGNAL.format(name))
        if not isinstance(flag, bool):
            raise ValueError(BAD_VALUE.format(name))
        checked[name] = flag
    return checked


def reasons(signals=None):
    """Why the mascot is paused, the owner's own pause first."""
    checked = _signals(signals)
    found = [name for name in SIGNALS if checked.get(name)]
    if MANUAL in found:
        return [MANUAL]
    return [name for name in found if name in AUTOMATIC]


def state(signals=None):
    """Whether the mascot is paused, why, and what a pause leaves running."""
    found = reasons(signals)
    paused = bool(found)
    return {"paused": paused, "reasons": found,
            "observations": not paused,
            "still_running": list(ALWAYS_ON),
            "reason": PAUSED.format("، ".join(found)) if paused else RUNNING}


def observations_allowed(signals=None):
    """Whether the mascot may notice the desktop right now."""
    return not reasons(signals)


def resume_when(signals=None):
    """What has to clear before the mascot comes back by itself."""
    found = reasons(signals)
    if MANUAL in found:
        return [MANUAL]
    return list(found)


def describe(answer):
    """One Arabic line for the mascot's panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    if answer.get("reasons") == [MANUAL]:
        return answer["reason"] + " " + MANUAL_LINE
    return answer["reason"]
