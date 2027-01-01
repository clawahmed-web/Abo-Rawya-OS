"""When the mascot keeps still, and what it keeps doing.

The owner asked that the companion step aside while he plays, that incognito mean it
sees nothing at all rather than simply hiding, and that his own pause switch win over
everything. This module owns that decision: it is the only place that answers what the
mascot may do right now, from the facts it is given — a game, incognito, a fullscreen
window, a focus session, or the owner's own pause.

It returns the motions that are allowed, whether the mascot may look at the screen,
whether it may raise a notification, why it is paused, and what a pause never stops.
It watches nothing itself and changes no setting: the caller asks and then obeys.
"""
MANUAL = "manual"
GAME = "game"
FULLSCREEN = "fullscreen"
INCOGNITO_FACT = "incognito"
FOCUS = "focus"
FACTS = (MANUAL, GAME, FULLSCREEN, INCOGNITO_FACT, FOCUS)
QUIET_FACTS = (GAME, FULLSCREEN, FOCUS)
ALWAYS_ON = ("updates", "scans", "record")

ALL_MOTIONS = ("sleep", "wake", "eat", "curiosity", "approach", "hide", "chase")
QUIET_MOTIONS = ("sleep", "hide")
IDLE_ONLY = ("sleep",)
NORMAL = "normal"
PLAYING = "playing"
INCOGNITO = "incognito"
MODES = (NORMAL, PLAYING, INCOGNITO)


def _facts(value):
    if not isinstance(value, dict):
        raise ValueError("the state of the desktop must be a mapping")
    clean = {}
    for key in value:
        if key not in FACTS:
            raise ValueError("{} is not a fact this module knows".format(key))
    for key in FACTS:
        flag = value.get(key, False)
        if not isinstance(flag, bool):
            raise ValueError("{} is either on or off".format(key))
        clean[key] = flag
    return clean


def mode(facts):
    """Which of the three situations the desktop is in.

    A fullscreen window, a focus session and the owner's own pause leave the mode as
    it was: they are reasons to keep still, not a different kind of desktop. What they
    do change is the policy, which is the one place that decides.
    """
    state = _facts(facts)
    if state[INCOGNITO_FACT]:
        return INCOGNITO
    if state[GAME]:
        return PLAYING
    return NORMAL


def reasons(facts):
    """Why the mascot is keeping still, the owner's own pause first and alone."""
    state = _facts(facts)
    if state[MANUAL]:
        return [MANUAL]
    return [name for name in QUIET_FACTS if state[name]] + \
           ([INCOGNITO_FACT] if state[INCOGNITO_FACT] else [])


def state(facts):
    """The whole answer: paused or not, why, what is open, and what never stops."""
    checked = _facts(facts)
    found = reasons(checked)
    paused = bool(found)
    if not paused:
        motions = ALL_MOTIONS
    elif INCOGNITO_FACT in found or MANUAL in found:
        motions = IDLE_ONLY
    else:
        motions = QUIET_MOTIONS
    return {"mode": mode(checked), "paused": paused, "reasons": found,
            "motions": motions, "observe": not paused, "notify": not paused,
            "still_running": list(ALWAYS_ON),
            "reason": _reason_line(found)}


def _reason_line(found):
    if not found:
        return "nothing is in the way"
    if MANUAL in found:
        return "the owner paused it himself"
    if INCOGNITO_FACT in found:
        return "incognito is on, so the mascot looks at nothing"
    if GAME in found:
        return "a game is running, so the mascot keeps still"
    if FULLSCREEN in found:
        return "a fullscreen window is up, so the mascot keeps still"
    return "a focus session is on, so the mascot keeps still"


def policy(facts):
    """What the mascot may do in this situation, decided in one place."""
    answer = state(facts)
    return {"mode": answer["mode"], "motions": answer["motions"],
            "observe": answer["observe"], "notify": answer["notify"],
            "paused": answer["paused"], "reasons": list(answer["reasons"]),
            "still_running": list(answer["still_running"]),
            "reason": answer["reason"]}


def may(policy_result, action):
    """Whether this situation allows a motion, looking, or a notification."""
    if not isinstance(policy_result, dict) or policy_result.get("mode") not in MODES:
        raise ValueError("that is not a policy")
    if not isinstance(action, str) or not action.strip():
        raise ValueError("an action is written as text")
    wanted = action.strip()
    if wanted in ("observe", "look", "capture"):
        return bool(policy_result["observe"])
    if wanted in ("notify", "tell"):
        return bool(policy_result["notify"])
    if wanted in ALL_MOTIONS:
        return wanted in policy_result["motions"]
    raise ValueError("that is not something the mascot does")


def allowed_motions(policy_result):
    """The motions this situation leaves open, in the order they are listed."""
    if not isinstance(policy_result, dict) or policy_result.get("mode") not in MODES:
        raise ValueError("that is not a policy")
    return tuple(policy_result["motions"])


def resume(facts):
    """Whether the mascot may go back to its own motions now."""
    return not policy(facts)["paused"]


def explain(facts):
    """One short English sentence a status line can show."""
    result = policy(facts)
    if result["paused"]:
        return "Paused: {}.".format(result["reason"])
    return "Active: {}.".format(result["reason"])
