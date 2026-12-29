"""Which models the engine uses, and which of them Cloudflare has taken away.

Cloudflare retires models. A model that worked in January answers with a
"deprecated" error in December, and an engine that never checked keeps asking and
keeps failing. This module compares the models the engine uses with a catalogue
someone fetched today, and says plainly which ones are gone.

Three rules:

* A withdrawn model is reported with the date it was withdrawn, and the engine is
  told to stop using it — not to keep trying it and hope.
* A model that is not in the catalogue at all is reported separately from one that
  is there but withdrawn. "I cannot find it" and "it was retired" are different
  facts.
* Nothing is guessed. A replacement is only offered when the catalogue has one
  from the same family, and the caller decides whether to take it.
"""
GONE = "الموديل ده اتشال من كلاودفلير، لازم يتغيّر في الكتالوج."
UNKNOWN = "الموديل ده مش موجود في كتالوج كلاودفلير الحالي."


def _catalogue(rows):
    if not isinstance(rows, (list, tuple)):
        raise ValueError("the catalogue is a list")
    known = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("a catalogue row is a mapping")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("a catalogue row has a name")
        since = row.get("deprecated_on")
        if since is not None and (not isinstance(since, str) or not since.strip()):
            raise ValueError("a withdrawal date is text")
        known[name.strip()] = {"deprecated_on": since.strip() if since else None}
    return known


def _used(models):
    if not isinstance(models, (list, tuple)) or not models:
        raise ValueError("the engine's models are a non-empty list")
    cleaned = []
    for item in models:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("a model id is text")
        if item.strip() not in cleaned:
            cleaned.append(item.strip())
    return cleaned


def check(models, catalogue):
    """Every model the engine uses, against today's catalogue."""
    used = _used(models)
    known = _catalogue(catalogue)
    gone = []
    unknown = []
    fine = []
    for model in used:
        row = known.get(model)
        if row is None:
            unknown.append({"model": model, "reason": UNKNOWN})
        elif row["deprecated_on"]:
            gone.append({"model": model, "since": row["deprecated_on"], "reason": GONE})
        else:
            fine.append(model)
    return {
        "ok": not gone and not unknown,
        "fine": fine,
        "gone": gone,
        "unknown": unknown,
        "checked": len(used),
    }


def family(model):
    """The family of a model id: everything before the model's own name."""
    if not isinstance(model, str) or not model.strip():
        raise ValueError("a model id is text")
    parts = model.strip().split("/")
    if len(parts) < 3:
        return parts[0] if parts else ""
    return "/".join(parts[:2]) + "/"


def replacement_for(model, catalogue):
    """The first model in the same family that is still available, or nothing."""
    known = _catalogue(catalogue)
    prefix = family(model)
    for name in sorted(known):
        if name == model.strip():
            continue
        if name.startswith(prefix) and not known[name]["deprecated_on"]:
            return name
    return None
