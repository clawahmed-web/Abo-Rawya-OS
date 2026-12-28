"""A local record of what ran, so a permission can be taken back later.

The owner's rule is that anything this machine ran on his behalf can be seen
afterwards, and can be undone: the record of the run goes, and the data the
application kept goes with it when he says so. The record lives on this machine
and is not sent anywhere.

This module is the ledger itself: it validates an entry, keeps the list bounded,
and plans the removal. It writes no file and deletes nothing - the caller saves
the list and performs the steps it is given.
"""
MAX_ENTRIES = 500
MAX_PER_APP = 100
ROUTES = ("native", "wine", "proton", "vm")
OUTCOMES = ("running", "finished", "failed", "refused")
ALLOW = "allow"
REFUSE = "refuse"


def _result(state, reasons, **extra):
    if state not in (ALLOW, REFUSE):
        raise ValueError("unknown state")
    result = {"state": state, "reasons": list(reasons)}
    result.update(extra)
    return result


def _text(value, name, limit=200):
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


def add_entry(entries, entry):
    """Add one run to the ledger, keeping it bounded and refusing a duplicate run."""
    if not isinstance(entries, list):
        raise ValueError("the ledger must be a list")
    if not isinstance(entry, dict):
        raise ValueError("an entry must be a mapping")
    run_id = _text(entry.get("run_id"), "the run id", 64)
    app = _text(entry.get("app"), "the application name", 80)
    path = _text(entry.get("path"), "the path", 400)
    digest = _digest(entry.get("sha256"))
    route = entry.get("route")
    if route not in ROUTES:
        raise ValueError("the route must be one of {}".format(", ".join(ROUTES)))
    outcome = entry.get("outcome")
    if outcome not in OUTCOMES:
        raise ValueError("the outcome must be one of {}".format(", ".join(OUTCOMES)))
    started = _text(entry.get("started_at"), "the start time", 32)
    if any(item.get("run_id") == run_id for item in entries):
        raise ValueError("this run is already in the ledger")
    row = {"run_id": run_id, "app": app, "path": path, "sha256": digest,
           "route": route, "outcome": outcome, "started_at": started}
    kept = entries + [row]
    same_app = [item for item in kept if item.get("app") == app]
    if len(same_app) > MAX_PER_APP:
        drop = same_app[0]
        kept = [item for item in kept if item is not drop]
    if len(kept) > MAX_ENTRIES:
        kept = kept[-MAX_ENTRIES:]
    return kept


def app_history(entries, app):
    """Every recorded run of one application, newest first."""
    if not isinstance(entries, list):
        raise ValueError("the ledger must be a list")
    name = _text(app, "the application name", 80)
    return [item for item in reversed(entries) if item.get("app") == name]


def revoke_plan(entries, app, prefix=None, delete_data=False, app_running=False):
    """Plan taking one application's permission back, and its data with it."""
    if not isinstance(entries, list):
        raise ValueError("the ledger must be a list")
    name = _text(app, "the application name", 80)
    history = app_history(entries, name)
    if not history:
        return _result(REFUSE, ["this application has no recorded run"])
    if app_running:
        return _result(REFUSE, ["the application is still running; stop it first"])
    steps = ["remove the {} recorded run(s) of {}".format(len(history), name)]
    if delete_data:
        if not prefix or not isinstance(prefix, str) or not prefix.strip():
            return _result(REFUSE, ["no data folder was named for this application"])
        steps.append("delete the data folder {}".format(prefix.strip()))
        steps.append("the files the application wrote outside that folder are not touched")
    return _result(ALLOW, ["{} recorded run(s) will be forgotten".format(len(history))],
                   steps=steps, runs=len(history))


def describe(result):
    """Return one short English sentence describing a revoke plan."""
    if not isinstance(result, dict) or result.get("state") not in (ALLOW, REFUSE):
        raise ValueError("result must be a returned plan")
    if result["state"] == ALLOW:
        return "Allowed: {}.".format(result["reasons"][0])
    return "Refused: {}.".format("; ".join(result["reasons"]))
