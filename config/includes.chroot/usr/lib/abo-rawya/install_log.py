"""A record of what an install was going to do, and what it actually did.

An install is the one operation that can leave the machine half-changed. This module
keeps the two halves apart: the plan that was shown to the owner, and the result that
came back afterwards. It refuses to call an install done because the tool exited
cleanly — done means the things that were promised are there.

Four rules:

* A result without a plan is not a result. An install that was never shown to the
  owner is not recorded as one.
* "Finished" is not "worked". Each step is marked by what was found afterwards, not
  by an exit code.
* A step that was skipped stays visible as skipped. Nothing is quietly dropped from
  the record.
* Nothing here runs an installer or reads a disk. The caller brings both halves in.
"""
NO_PLAN = "مفيش خطة موثقة، فمفيش سجل تثبيت."
INCOMPLETE = "التثبيت ماخلصش: فيه خطوات ناقصة."
DONE = "التثبيت خلص والخطوات اللي اتوعدت موجودة."


def _steps(rows, what):
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("{} are a non-empty list".format(what))
    cleaned = []
    for row in rows:
        name = row.get("step") if isinstance(row, dict) else row
        if not isinstance(name, str) or not name.strip():
            raise ValueError("a step has a name")
        cleaned.append(name.strip())
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("a step appears twice")
    return cleaned


def open_plan(plan):
    """A plan the owner was shown, in a shape the result can be checked against."""
    if not isinstance(plan, dict):
        raise ValueError("a plan is a mapping")
    steps = _steps(plan.get("steps"), "steps")
    for key in ("packages", "size_bytes"):
        if key in plan and plan[key] is not None:
            if key == "size_bytes" and (isinstance(plan[key], bool) or not isinstance(plan[key], int) or plan[key] < 0):
                raise ValueError("a size is a whole number")
    return {"steps": steps, "packages": list(plan.get("packages") or []), "size_bytes": plan.get("size_bytes") or 0}


def close(plan, result):
    """What actually happened, against what was promised."""
    if plan is None:
        return {"ok": False, "reason": NO_PLAN, "done": [], "missing": [], "skipped": []}
    promised = open_plan(plan)
    if not isinstance(result, dict):
        raise ValueError("a result is a mapping")
    found = result.get("steps")
    if not isinstance(found, dict):
        raise ValueError("a result says what happened to every step")
    done = []
    missing = []
    skipped = []
    for step in promised["steps"]:
        outcome = found.get(step)
        if outcome == "done":
            done.append(step)
        elif outcome == "skipped":
            skipped.append(step)
        else:
            missing.append(step)
    ok = not missing
    return {
        "ok": ok,
        "reason": DONE if ok else INCOMPLETE,
        "done": done,
        "missing": missing,
        "skipped": skipped,
        "packages": promised["packages"],
        "size_bytes": promised["size_bytes"],
        "steps_planned": len(promised["steps"]),
    }


def line(record):
    """One line for the local run log."""
    if not isinstance(record, dict) or "ok" not in record:
        raise ValueError("a record comes from close()")
    return "تثبيت: {} خطوة، نجح {}، فشل {}، اتخطّى {} — {}".format(
        record.get("steps_planned", 0),
        len(record.get("done") or []),
        len(record.get("missing") or []),
        len(record.get("skipped") or []),
        DONE if record["ok"] else INCOMPLETE,
    )
