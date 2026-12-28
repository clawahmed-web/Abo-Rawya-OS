"""The mascot's own seven motions, and the rules for starting and ending them.

The owner asked for a companion that sleeps, wakes, eats, gets curious, comes
close, hides and chases, on its own. This module is that set of motions: how long
each one lasts, whether it can be cut short, what it needs before it can start, and
which motion may follow which.

It refuses a motion nobody defined, a motion that needs something the desktop has
not got (food to eat, a target to chase), a second motion on top of one that cannot
be cut short, and a finish for a motion that is not running. It animates nothing
and reads nothing: the caller keeps the state it returns.
"""
MOTIONS = ("sleep", "wake", "eat", "curiosity", "approach", "hide", "chase")
SPECS = {
    "sleep": {"min": 20, "max": 600, "interruptible": True, "needs": ()},
    "wake": {"min": 2, "max": 6, "interruptible": False, "needs": ()},
    "eat": {"min": 3, "max": 12, "interruptible": False, "needs": ("food",)},
    "curiosity": {"min": 2, "max": 8, "interruptible": True, "needs": ()},
    "approach": {"min": 1, "max": 5, "interruptible": True, "needs": ("target",)},
    "hide": {"min": 3, "max": 30, "interruptible": True, "needs": ()},
    "chase": {"min": 1, "max": 6, "interruptible": True, "needs": ("target",)},
}
IDLE = None
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def _motion(value):
    if not isinstance(value, str) or value.strip() not in MOTIONS:
        raise ValueError("that is not one of the mascot's motions")
    return value.strip()


def _state(value):
    if not isinstance(value, dict):
        raise ValueError("the state must be a mapping")
    running = value.get("motion")
    if running is not None:
        running = _motion(running)
    elapsed = value.get("elapsed", 0)
    if isinstance(elapsed, bool) or not isinstance(elapsed, int) or elapsed < 0:
        raise ValueError("the time already spent is a whole number of seconds")
    return {"motion": running, "elapsed": elapsed}


def _refusal(current, reason):
    return {"state": current["motion"], "elapsed": current["elapsed"],
            "result": REFUSED, "reason": reason}


def spec(name):
    """What a motion needs, how long it runs and whether it can be cut short."""
    wanted = _motion(name)
    return dict(SPECS[wanted])


def needs(name):
    """What has to be true before this motion can start."""
    return tuple(spec(name)["needs"])


def interruptible(name):
    """Whether another motion may start while this one is running."""
    return spec(name)["interruptible"]


def duration(name, factor=1.0):
    """How many seconds this motion runs, kept inside its own limits."""
    wanted = spec(name)
    if isinstance(factor, bool) or not isinstance(factor, (int, float)):
        raise ValueError("the length is a number")
    if factor <= 0:
        raise ValueError("the length must be more than nothing")
    seconds = int(round(wanted["max"] * float(factor)))
    if seconds < wanted["min"]:
        return wanted["min"]
    if seconds > wanted["max"]:
        return wanted["max"]
    return seconds


def start(state, name, facts=None):
    """Begin a motion, unless something about it says no."""
    current = _state(state)
    wanted = _motion(name)
    facts = {} if facts is None else facts
    if not isinstance(facts, dict):
        raise ValueError("what the desktop has is a mapping")
    if current["motion"] == wanted:
        return _refusal(current, "{} is already running".format(wanted))
    if current["motion"] is not None and not interruptible(current["motion"]):
        return _refusal(current, "{} has to finish first".format(current["motion"]))
    for need in needs(wanted):
        if not facts.get(need):
            return _refusal(current, "{} needs {}".format(wanted, need))
    return {"state": wanted, "elapsed": 0, "result": OK,
            "reason": "{} started".format(wanted), "motion": wanted,
            "runs": duration(wanted)}


def finish(state, name=None):
    """End the motion that is running, if it has run its shortest length."""
    current = _state(state)
    if current["motion"] is None:
        return _refusal(current, "nothing is running")
    if name is not None and _motion(name) != current["motion"]:
        return _refusal(current, "{} is not the motion running".format(_motion(name)))
    if current["elapsed"] < spec(current["motion"])["min"]:
        return _refusal(current, "{} has not run its shortest length".format(current["motion"]))
    return {"state": IDLE, "elapsed": 0, "result": OK,
            "reason": "{} finished".format(current["motion"]), "motion": IDLE}


def tick(state, seconds=1):
    """The state after this many more seconds of the same motion."""
    current = _state(state)
    if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds < 0:
        raise ValueError("time moves forward in whole seconds")
    return {"motion": current["motion"], "elapsed": current["elapsed"] + seconds}


def describe(result):
    """One short English sentence describing a motion change."""
    if not isinstance(result, dict) or result.get("result") not in STATES:
        raise ValueError("result must be a returned change")
    if result["result"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
