"""One record that says what a file is, and the safest way to run it.

The owner's rule is that nothing runs before he can see what it is: the kind of
file, whether it carries a signature, how big it is, and its digest. Only then
does the machine suggest a way to run it, and it always says why and always asks
before it runs anything.

This module assembles that record from facts that were already read. It opens no
file, runs nothing, and has no default route that skips the confirmation.
"""
KINDS = ("pe", "elf", "appimage", "deb", "unknown")
ROUTES = ("native", "wine", "vm", "inspect")
OK = "ok"
ATTENTION = "attention"
UNKNOWN = "unknown"
STATES = (OK, ATTENTION, UNKNOWN)
# A Windows program with a valid signature may use Wine; an unsigned one is
# offered the virtual machine first, because that keeps it away from the desktop.
UNSIGNED_WINDOWS_ROUTE = "vm"
SIGNED_WINDOWS_ROUTE = "wine"


def _record(state, reasons, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "reasons": list(reasons)}
    result.update(extra)
    return result


def _text(value, name, limit=400):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be text".format(name))
    if len(value) > limit:
        raise ValueError("{} is too long".format(name))
    return value.strip()


def _digest(value):
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("the digest must be 64 characters")
    lowered = value.lower()
    if any(char not in "0123456789abcdef" for char in lowered):
        raise ValueError("the digest must be hexadecimal")
    return lowered


def inspect(facts):
    """Build the inspector record for one file from facts already read."""
    if not isinstance(facts, dict):
        raise ValueError("the facts must be a mapping")
    path = _text(facts.get("path"), "the path")
    size = facts.get("size")
    if type(size) is not int or size < 0:
        raise ValueError("the size must be a whole number of bytes")
    digest = _digest(facts.get("sha256"))
    kind = facts.get("kind")
    if kind not in KINDS:
        raise ValueError("the kind must be one of {}".format(", ".join(KINDS)))
    arch = facts.get("arch")
    if arch is not None and (not isinstance(arch, str) or len(arch) > 20):
        raise ValueError("the architecture must be short text")
    signed = facts.get("signed")
    fields = [
        {"name": "kind", "value": kind},
        {"name": "size", "value": str(size)},
        {"name": "sha256", "value": digest},
    ]
    if arch:
        fields.append({"name": "architecture", "value": arch})
    reasons = []
    if kind == "unknown":
        record = _record(UNKNOWN, ["the file type could not be identified"], path=path,
                         fields=fields)
        return _with_route(record, "inspect", "the type has to be identified before anything runs")
    if signed is True:
        fields.append({"name": "signature", "value": "signed"})
    elif signed is False:
        fields.append({"name": "signature", "value": "unsigned"})
    else:
        fields.append({"name": "signature", "value": "not verified"})
    if kind == "pe":
        if signed is True:
            route, reason = SIGNED_WINDOWS_ROUTE, "a signed Windows program runs under Wine"
        else:
            route, reason = UNSIGNED_WINDOWS_ROUTE, "an unsigned Windows program runs in the VM first"
            reasons.append("the Windows program is not signed, so the VM is offered first")
    elif kind == "appimage":
        route, reason = "native", "an AppImage runs on the desktop itself"
        if signed is not True:
            reasons.append("an AppImage carries no verified signature")
    elif kind == "deb":
        route, reason = "native", "a Debian package is installed by the package manager"
    else:
        route, reason = "native", "a Linux program runs on the desktop itself"
    state = ATTENTION if reasons else OK
    record = _record(state, reasons or ["the file was identified and its digest recorded"],
                     path=path, fields=fields)
    return _with_route(record, route, reason)


def _with_route(record, route, reason):
    if route not in ROUTES:
        raise ValueError("unknown route")
    record["route"] = {"name": route, "reason": reason}
    record["needs_confirmation"] = True
    return record


def describe(record):
    """Return one short English sentence describing an inspection."""
    if not isinstance(record, dict) or record.get("state") not in STATES:
        raise ValueError("record must be a returned inspection")
    route = record.get("route") or {}
    if record["state"] == OK:
        return "Identified: run it with {} because {}.".format(route.get("name"),
                                                               route.get("reason"))
    if record["state"] == ATTENTION:
        return "Identified with a warning: {}.".format("; ".join(record["reasons"]))
    return "Not identified: {}.".format("; ".join(record["reasons"]))
