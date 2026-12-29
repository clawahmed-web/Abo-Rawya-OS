"""Five honest words for a package: installed, available, missing, unknown, blocked.

The owner asks "is this program on my machine?" and the answer has to be one of five
things, never a guess dressed up as a yes. This module turns what the package tools
reported into one of those five, with the reason kept next to it.

Three rules:

* "Available" needs a candidate. Without one, a package that is not installed is
  either missing (the source was searched and had nothing) or unknown (nothing was
  searched at all) — and those two are not the same answer.
* "Blocked" wins over everything. A package the owner or the source refuses is
  blocked even if it could be installed.
* Nothing here runs a package tool. The caller brings what it found, so a test can
  put in exactly the case it wants to prove.
"""
STATES = ("installed", "available", "missing", "unknown", "blocked")
INSTALLED = "متثبّت عندك."
AVAILABLE = "مش متثبّت، ومتاح من المصدر."
MISSING = "مش متثبّت، ومش موجود في المصدر اللي اتفحص."
UNKNOWN = "مفيش معلومة كفاية، فمش هنقول إنه موجود ولا ناقص."
BLOCKED = "ممنوع."


def classify(name, facts):
    """One state, one reason, for one package."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a package has a name")
    if not isinstance(facts, dict):
        raise ValueError("the facts are a mapping")
    blocked = facts.get("blocked_reason")
    if blocked is not None:
        if not isinstance(blocked, str) or not blocked.strip():
            raise ValueError("a block reason is text")
        return {"name": name.strip(), "state": "blocked", "reason": BLOCKED, "because": blocked.strip()}
    installed = facts.get("installed")
    if not isinstance(installed, bool):
        raise ValueError("whether it is installed is true or false")
    if installed:
        version = facts.get("version")
        if version is not None and (not isinstance(version, str) or not version.strip()):
            raise ValueError("a version is text")
        row = {"name": name.strip(), "state": "installed", "reason": INSTALLED}
        if version:
            row["version"] = version.strip()
        return row
    candidate = facts.get("candidate")
    if candidate is not None:
        if not isinstance(candidate, str) or not candidate.strip():
            raise ValueError("a candidate is text")
        return {"name": name.strip(), "state": "available", "reason": AVAILABLE, "candidate": candidate.strip()}
    source = facts.get("source")
    if source is not None:
        if not isinstance(source, str) or not source.strip():
            raise ValueError("a source is text")
        return {"name": name.strip(), "state": "missing", "reason": MISSING, "source": source.strip()}
    return {"name": name.strip(), "state": "unknown", "reason": UNKNOWN}


def summary(rows):
    """How many of each, always all five, so nothing hides in a missing key."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows are a list")
    counts = {state: 0 for state in STATES}
    for row in rows:
        if not isinstance(row, dict) or row.get("state") not in STATES:
            raise ValueError("every row has one of the five states")
        counts[row["state"]] += 1
    return counts


def blocked_by_owner(rows):
    """The packages that are blocked, with the reason the owner gave."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows are a list")
    return [
        {"name": row.get("name"), "because": row.get("because")}
        for row in rows
        if isinstance(row, dict) and row.get("state") == "blocked"
    ]
