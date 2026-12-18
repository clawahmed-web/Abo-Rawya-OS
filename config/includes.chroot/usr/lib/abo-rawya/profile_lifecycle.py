"""Validated desired-profile lifecycle; no package transactions or file deletion."""
from install_profiles import CORE, plan, validate_selection

MAX_HISTORY = 20
MAX_REVISION = 2**31 - 1
FIELDS = ("installation_modes", "installation_modes_language",
          "profile_revision", "profile_history")


class ProfileConflict(ValueError):
    """Another committed profile choice changed the baseline."""


class ProfileStateError(ValueError):
    """Invalid lifecycle state; do not overwrite the stored preferences."""


def read_state(raw):
    """Normalize a legacy selection or strictly validate the recorded revision chain."""
    if not isinstance(raw, dict):
        raise ProfileStateError("Invalid preferences")
    try:
        modes = list(validate_selection(raw.get("installation_modes", [])))
        language = raw.get("installation_modes_language", "en")
        if language not in ("en", "ar"):
            raise ValueError("Invalid language")
        revision = raw.get("profile_revision", 0)
        entries = raw.get("profile_history", [])
        if (type(revision) is not int or not 0 <= revision <= MAX_REVISION or
                not isinstance(entries, list) or len(entries) != min(revision, MAX_HISTORY)):
            raise ValueError("Invalid revision/history length")
        history = []
        previous = None
        for number, entry in enumerate(entries, revision - len(entries) + 1):
            if not isinstance(entry, dict) or set(entry) != {"revision", "operation", "before", "after"}:
                raise ValueError("Invalid history record")
            if type(entry["revision"]) is not int or entry["revision"] != number:
                raise ValueError("Invalid history revision")
            before = list(validate_selection(entry["before"]))
            after = list(validate_selection(entry["after"]))
            operation = entry["operation"]
            if before == after or operation not in ("change", "restore") or (number == 1 and operation == "restore"):
                raise ValueError("Invalid history transition")
            if previous is not None:
                if previous["after"] != before:
                    raise ValueError("Disconnected history")
                if operation == "restore" and previous["before"] != after:
                    raise ValueError("Invalid restoration")
            record = {"revision": number, "operation": operation, "before": before, "after": after}
            history.append(record)
            previous = record
        if history and history[-1]["after"] != modes:
            raise ValueError("History does not describe selected modes")
        return {"installation_modes": modes, "installation_modes_language": language,
                "profile_revision": revision, "profile_history": history}
    except (ValueError, TypeError) as exc:
        raise ProfileStateError("Invalid profile state; preferences were not changed") from exc


def transition_preview(before, after):
    """Explain changes to desired packages, never suggest an uninstall set."""
    before, after = validate_selection(before), validate_selection(after)
    old = set(plan(before)["requested"])
    new = set(plan(after)["requested"])
    return {
        "added_profiles": tuple(key for key in after if key not in before),
        "deactivated_profiles": tuple(key for key in before if key not in after),
        "newly_requested": tuple(sorted(new - old)),
        "no_longer_requested_but_kept": tuple(sorted(old - new)),
        "still_requested": tuple(sorted(old & new)),
        "protected_core": tuple(sorted(CORE)),
    }


def change_state(raw, expected_revision, expected_modes, target, language, *, restore=False):
    """Compare-and-set desired modes and append a bounded, reversible revision."""
    current = read_state(raw)
    if (type(expected_revision) is not int or expected_revision != current["profile_revision"] or
            list(validate_selection(expected_modes)) != current["installation_modes"]):
        raise ProfileConflict("Profile changed in another window; reopen before saving")
    target = list(validate_selection(target))
    if language not in ("en", "ar") or type(restore) is not bool:
        raise ValueError("Invalid profile change")
    old = current["installation_modes"]
    history = current["profile_history"]
    if restore and (not history or target != history[-1]["before"]):
        raise ProfileConflict("Previous selection is no longer available")
    current["installation_modes_language"] = language
    if target == old:
        return current
    revision = current["profile_revision"] + 1
    if revision > MAX_REVISION:
        raise ProfileStateError("Profile revision limit reached")
    event = {"revision": revision, "operation": "restore" if restore else "change",
             "before": list(old), "after": list(target)}
    current.update(installation_modes=target, profile_revision=revision,
                   profile_history=(history + [event])[-MAX_HISTORY:])
    return current
