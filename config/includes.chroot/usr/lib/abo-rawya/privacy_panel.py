"""What would leave this machine, to where, and how much of it.

The owner asked for a panel that says plainly what the assistant would send, to
which service, and how big it is, with the local answer always first. This module is
that panel's arithmetic: it takes the pieces of a request, marks each one with the
service that would carry it, and adds up only what is actually allowed to leave.

Nothing is sent here. A service that is not enabled keeps its pieces on this
machine, and the panel says so rather than quietly counting them as outbound.
"""
LOCAL = "local"
SERVICES = (LOCAL, "search", "cloud-model")
KINDS = ("question", "file", "image", "audio", "memory")
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
MAX_ITEMS = 500


def _service(value):
    if not isinstance(value, str) or value.strip() not in SERVICES:
        raise ValueError("that is not a service this panel knows")
    return value.strip()


def _kind(value):
    if not isinstance(value, str) or value.strip() not in KINDS:
        raise ValueError("that is not a kind of thing the panel counts")
    return value.strip()


def _size(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("a size is a whole number of bytes")
    if value < 0:
        raise ValueError("a size cannot be below nothing")
    return value


def item(kind, size_bytes, service):
    """One piece of a request, with where it would go."""
    return {"kind": _kind(kind), "bytes": _size(size_bytes), "service": _service(service)}


def clean(items):
    """The pieces of a request, checked, in the order given."""
    if not isinstance(items, (list, tuple)):
        raise ValueError("the panel counts a list of pieces")
    if len(items) > MAX_ITEMS:
        raise ValueError("that is more pieces than the panel counts")
    kept = []
    for one in items:
        if not isinstance(one, dict):
            raise ValueError("each piece is a mapping")
        kept.append(item(one.get("kind"), one.get("bytes"), one.get("service")))
    return kept


def enabled_services(value):
    """The services the owner has allowed, always with the local one."""
    if value is None:
        return (LOCAL,)
    if not isinstance(value, (list, tuple)):
        raise ValueError("the allowed services are a list")
    kept = [LOCAL]
    for name in value:
        service = _service(name)
        if service not in kept:
            kept.append(service)
    return tuple(kept)


def outbound(items, enabled=None):
    """Only the pieces that would really leave this machine."""
    allowed = enabled_services(enabled)
    return [one for one in clean(items) if one["service"] != LOCAL and one["service"] in allowed]


def staying(items, enabled=None):
    """The pieces that stay on this machine because their service is not allowed."""
    allowed = enabled_services(enabled)
    return [one for one in clean(items) if one["service"] == LOCAL or one["service"] not in allowed]


def human(size_bytes):
    """A size as a person reads it."""
    value = _size(size_bytes)
    for unit, scale in (("GB", 1024 ** 3), ("MB", 1024 ** 2), ("KB", 1024)):
        if value >= scale:
            return "{:.1f} {}".format(value / float(scale), unit)
    return "{} B".format(value)


def panel(items, enabled=None):
    """The whole panel: what leaves, where to, how much, and what stays."""
    allowed = enabled_services(enabled)
    leaving = outbound(items, allowed)
    staying_here = staying(items, allowed)
    by_service = {}
    for one in leaving:
        by_service[one["service"]] = by_service.get(one["service"], 0) + one["bytes"]
    total = sum(one["bytes"] for one in leaving)
    return {"state": OK, "outbound_bytes": total, "outbound": human(total),
            "by_service": {name: human(size) for name, size in by_service.items()},
            "outbound_count": len(leaving), "staying_count": len(staying_here),
            "staying": human(sum(one["bytes"] for one in staying_here)),
            "reason": "{} of {} pieces would leave".format(human(total), len(leaving) + len(staying_here))}


def allow(service, allowed):
    """Whether a service may carry anything at all."""
    wanted = _service(service)
    if not isinstance(allowed, bool):
        raise ValueError("a service is allowed, or it is not")
    if wanted == LOCAL:
        return {"state": OK, "service": wanted, "allowed": True,
                "reason": "the local answer never leaves this machine"}
    if allowed:
        return {"state": OK, "service": wanted, "allowed": True,
                "reason": "{} is allowed to carry a request".format(wanted)}
    return {"state": REFUSED, "service": wanted, "allowed": False,
            "reason": "{} is not allowed, so its pieces stay here".format(wanted)}


def describe(result):
    """One short English sentence describing the panel."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned panel")
    return "{}".format(result["reason"])
