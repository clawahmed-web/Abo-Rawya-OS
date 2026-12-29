"""Syncing a folder somewhere else, without ever deleting anything.

The owner may want a folder kept in step with somewhere else. This module plans
that and nothing more: it compares what is here with what is there, says exactly
what it would copy in each direction, and stops at a conflict rather than choosing
a winner. Both copies are kept, always, and nothing is ever removed on either side.

Three rules, and they are the whole design:

* No deletion, ever. The plan has no delete action to give.
* A conflict is not resolved by overwriting. Both files stay, one of them under a
  name that says which side it came from.
* Nothing moves without an explicit yes. The transfer is a function the caller
  passes in, so a plan can be run against a recorder in a test and against the real
  thing only when the owner asked.
"""
DIRECTIONS = ("up", "down", "both")
CONFLICT = "keep_both"
SUFFIX = (".local", ".remote")
NO_CONSENT = "المزامنة محتاجة موافقتك على الخطة دي الأول، ومفيش حاجة بتتنقل من غيرها."


def _index(value, what):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("{} is a mapping of paths".format(what))
    cleaned = {}
    for path, facts in value.items():
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a path is text")
        if not isinstance(facts, dict):
            raise ValueError("every entry is a mapping")
        size = facts.get("size", 0)
        mtime = facts.get("mtime", 0)
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("a size is a whole number")
        cleaned[path.strip()] = {"size": size, "mtime": mtime}
    return cleaned


def _differs(here, there):
    return here["size"] != there["size"] or here["mtime"] != there["mtime"]


def plan(local, remote, direction="up"):
    """What would move in each direction, and where the two sides disagree."""
    if direction not in DIRECTIONS:
        raise ValueError("a direction is one of {}".format(", ".join(DIRECTIONS)))
    here = _index(local, "the local folder")
    there = _index(remote, "the destination")
    actions = []
    conflicts = []
    for path in sorted(set(here) | set(there)):
        mine = here.get(path)
        theirs = there.get(path)
        if mine and not theirs:
            if direction in ("up", "both"):
                actions.append({"action": "upload", "path": path, "size": mine["size"]})
            continue
        if theirs and not mine:
            if direction in ("down", "both"):
                actions.append({"action": "download", "path": path, "size": theirs["size"]})
            continue
        if _differs(mine, theirs):
            conflicts.append({"path": path, "local": mine, "remote": theirs,
                              "keep": [path + SUFFIX[0], path + SUFFIX[1]]})
    return {"actions": actions, "conflicts": conflicts, "direction": direction,
            "deletes": []}


def run(local, remote, transport, direction="up", consent=False):
    """Carry out the plan, only after a yes, and never at the cost of a copy."""
    if not callable(transport):
        raise ValueError("the transfer is a function")
    if not isinstance(consent, bool):
        raise ValueError("consent is on, or it is off")
    planned = plan(local, remote, direction)
    if not consent:
        return {"ran": False, "reason": "no_consent", "message": NO_CONSENT,
                "done": [], "conflicts": planned["conflicts"], "deletes": []}
    done = []
    for action in planned["actions"]:
        transport(action["action"], action["path"])
        done.append({"action": action["action"], "path": action["path"]})
    return {"ran": True, "reason": "ran", "message": "", "done": done,
            "conflicts": planned["conflicts"], "deletes": []}


def report(planned):
    """What the panel shows: how much would move each way, and what needs a decision."""
    if not isinstance(planned, dict):
        raise ValueError("a plan is a mapping")
    actions = planned.get("actions") or []
    uploads = [item for item in actions if item["action"] == "upload"]
    downloads = [item for item in actions if item["action"] == "download"]
    return {"uploads": len(uploads), "downloads": len(downloads),
            "upload_bytes": sum(item.get("size") or 0 for item in uploads),
            "download_bytes": sum(item.get("size") or 0 for item in downloads),
            "conflicts": len(planned.get("conflicts") or []),
            "deletes": len(planned.get("deletes") or []),
            "policy": CONFLICT}
