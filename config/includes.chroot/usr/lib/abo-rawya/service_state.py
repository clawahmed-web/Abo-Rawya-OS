"""Whether a service is really off, said only when the machine says so.

"Off" is a claim about the machine, so it is made only for the states that mean
stopped. Anything else — starting, stopping, reloading, a name systemd does not
know, an empty answer — is unknown, because a switch that reads off while
something is running is worse than a switch that admits it does not know.
"""
STOPPED = ("inactive", "failed", "not-found")
RUNNING = ("active", "reloading")
BETWEEN = ("activating", "deactivating", "reloading", "maintenance")
UNKNOWN = "unknown"

ARABIC = {"on": "شغّال", "off": "متوقف", "unknown": "مش معروف"}


def state_from(text):
    """The state word systemctl answered, folded to on, off or unknown."""
    if not isinstance(text, str):
        raise ValueError("An answer is text")
    words = text.strip().split()
    if not words:
        return UNKNOWN
    word = words[0].strip().lower()
    if word in STOPPED:
        return "off"
    if word in RUNNING and word != "reloading":
        return "on"
    return UNKNOWN


def switch(name, text):
    """One switch for one service: its name, its state, and whether it may read off."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("A service has a name")
    state = state_from(text)
    return {"service": name.strip(), "state": state,
            "may_read_off": state == "off", "may_read_on": state == "on"}


def describe(entry, language=None):
    """One Arabic line: the service and what its switch may say."""
    from localization import translate
    if not isinstance(entry, dict) or "service" not in entry or "state" not in entry:
        raise ValueError("A switch has a service and a state")
    word = ARABIC[entry["state"]] if entry["state"] in ARABIC else ARABIC[UNKNOWN]
    return entry["service"] + ": " + word


def all_off(entries):
    """True only when every switch is off — one unknown makes the answer unknown."""
    if not isinstance(entries, list):
        raise ValueError("Switches are a list")
    if not entries:
        return None
    states = [entry.get("state") for entry in entries]
    if all(state == "off" for state in states):
        return True
    if any(state == "on" for state in states):
        return False
    return None
