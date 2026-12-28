"""When the mascot keeps still: a game on screen, or the incognito switch on.

The owner asked that the companion step aside while he plays, and that incognito
mean it sees nothing at all rather than simply hiding. This module answers what the
mascot may do right now from two facts it is given: whether a game is running and
whether incognito is on.

It returns the motions that are allowed, whether the mascot may look at the screen,
and whether it may raise a notification. It watches nothing itself and changes no
setting: the caller asks and then obeys.
"""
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
    for key in ("game", "incognito"):
        flag = value.get(key, False)
        if not isinstance(flag, bool):
            raise ValueError("{} is either on or off".format(key))
        clean[key] = flag
    return clean


def mode(facts):
    """Which of the three situations the desktop is in."""
    state = _facts(facts)
    if state["incognito"]:
        return INCOGNITO
    if state["game"]:
        return PLAYING
    return NORMAL


def policy(facts):
    """What the mascot may do in this situation."""
    situation = mode(facts)
    if situation == INCOGNITO:
        return {"mode": situation, "motions": IDLE_ONLY, "observe": False,
                "notify": False, "paused": True,
                "reason": "incognito is on, so the mascot looks at nothing"}
    if situation == PLAYING:
        return {"mode": situation, "motions": QUIET_MOTIONS, "observe": False,
                "notify": False, "paused": True,
                "reason": "a game is running, so the mascot keeps still"}
    return {"mode": situation, "motions": ALL_MOTIONS, "observe": True,
            "notify": True, "paused": False,
            "reason": "nothing is in the way"}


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
