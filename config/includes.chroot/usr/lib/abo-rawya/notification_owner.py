"""Whether to take the notification name, and how to give it back.

On this desktop the notification service already exists. Taking the name means
the other service loses it, so the decision is made here, in the open, and the
way back is decided at the same time: whoever takes the name has to be able to
return it when the program exits, and has to say so when it cannot.
"""
NAME = "org.freedesktop.Notifications"
TAKE = "take"
KEEP = "keep"
LEAVE = "leave"
ASK = "ask"


def owner_of(reply, ours=""):
    """Read an owner answer: an empty name means nobody owns it right now."""
    if not isinstance(reply, str):
        raise ValueError("An owner is text")
    name = reply.strip()
    if not name:
        return None
    return "ours" if ours and name == ours.strip() else name


def take_plan(current, replace_allowed=False):
    """What to do about the name: take it, keep it, leave it, or ask first."""
    if type(replace_allowed) is not bool:
        raise ValueError("Replace allowed is yes or no")
    if current == "ours":
        return {"action": KEEP, "reason": "already ours"}
    if current is None:
        return {"action": TAKE, "reason": "nobody owns the name"}
    if replace_allowed:
        return {"action": TAKE, "reason": "the owner agreed to replace " + str(current)}
    return {"action": ASK, "reason": str(current) + " owns the name"}


def exit_plan(took, owner_after):
    """What to do on the way out: hand the name back, or say we could not."""
    if type(took) is not bool:
        raise ValueError("Took is yes or no")
    if not took:
        return {"action": LEAVE, "reason": "we never took it"}
    if owner_after in (None, "ours"):
        return {"action": LEAVE, "reason": "the name is free again"}
    return {"action": ASK, "reason": "someone else holds " + str(owner_after)}


def restart_plan(crashed, owner_after):
    """After a crash: the guard's job is to make sure the name is not left ours."""
    if type(crashed) is not bool:
        raise ValueError("Crashed is yes or no")
    if not crashed:
        return {"action": LEAVE, "reason": "no crash"}
    if owner_after == "ours":
        return {"action": ASK, "reason": "the name is still ours after a crash"}
    return {"action": LEAVE, "reason": "the name went back on its own"}
