"""What the engine may take, and when it has to give it back.

The owner asked that the assistant never squeeze the machine he is working or
playing on. This module keeps the budget: a share of memory and graphics memory the
engine may hold, a check before a model is loaded, and a stop the moment a game
starts.

It measures nothing itself and kills nothing. It answers what is allowed, and the
caller unloads what it says to unload.
"""
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
DEFAULT_CAP = 70
GAME_CAP = 0
MIN_CAP = 10
MAX_CAP = 95
RESERVE_MB = 1024


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("{} is a whole number of megabytes".format(what))
    if value < 0:
        raise ValueError("{} cannot be below nothing".format(what))
    return value


def _cap(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("a share is a whole number of percent")
    if value < MIN_CAP or value > MAX_CAP:
        raise ValueError("a share has to be between {} and {} percent".format(MIN_CAP, MAX_CAP))
    return value


def limits(ram_mb, vram_mb, cap_percent=DEFAULT_CAP, game=False):
    """How much memory and graphics memory the engine may hold right now."""
    total_ram = _number(ram_mb, "memory")
    total_vram = _number(vram_mb, "graphics memory")
    share = _cap(cap_percent)
    if not isinstance(game, bool):
        raise ValueError("a game is running, or it is not")
    if game:
        return {"ram_mb": 0, "vram_mb": 0, "cap_percent": GAME_CAP, "paused": True,
                "reason": "a game is running, so the engine holds nothing"}
    allowed_ram = max(0, int(total_ram * share / 100) - RESERVE_MB)
    allowed_vram = int(total_vram * share / 100)
    return {"ram_mb": allowed_ram, "vram_mb": allowed_vram, "cap_percent": share,
            "paused": False,
            "reason": "up to {} percent, less a reserve".format(share)}


def check(model, ram_mb, vram_mb, cap_percent=DEFAULT_CAP, game=False):
    """Whether this model may be loaded under the budget, and why not when it may not."""
    if not isinstance(model, dict):
        raise ValueError("a model is a mapping")
    need_ram = _number(model.get("ram_mb"), "memory need")
    need_vram = _number(model.get("vram_mb"), "graphics memory need")
    room = limits(ram_mb, vram_mb, cap_percent, game)
    if room["paused"]:
        return {"state": REFUSED, "paused": True, "budget": room,
                "reason": "a game is running, so nothing is loaded"}
    if need_ram > room["ram_mb"]:
        return {"state": REFUSED, "paused": False, "budget": room,
                "reason": "needs {} MB of memory, the budget is {}".format(
                    need_ram, room["ram_mb"])}
    if need_vram > room["vram_mb"]:
        return {"state": REFUSED, "paused": False, "budget": room,
                "reason": "needs {} MB of graphics memory, the budget is {}".format(
                    need_vram, room["vram_mb"])}
    return {"state": OK, "paused": False, "budget": room,
            "reason": "fits inside the budget"}


def must_pause(game):
    """Whether the engine has to stop because a game started."""
    if not isinstance(game, bool):
        raise ValueError("a game is running, or it is not")
    if game:
        return {"state": OK, "pause": True, "reason": "a game started, so the engine stops"}
    return {"state": OK, "pause": False, "reason": "no game, so the engine may run"}


def release(loaded):
    """What has to be let go when the engine stops."""
    if not isinstance(loaded, dict):
        raise ValueError("what is loaded is a mapping")
    freed = 0
    for key in ("ram_mb", "vram_mb"):
        freed += _number(loaded.get(key, 0), "the memory held")
    if freed == 0:
        return {"state": OK, "freed_mb": 0, "reason": "nothing was held"}
    return {"state": OK, "freed_mb": freed,
            "reason": "{} MB handed back".format(freed)}


def describe(result):
    """One short English sentence describing a budget answer."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned answer")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing loaded: {}.".format(result["reason"])
