"""The last screen before a disk is written: what will happen, and who agreed.

Every question on that screen already has an owner. `install_preflight` answers
whether the four checks allow a start, `install_readiness` answers whether the
profile and the gathered facts allow one, and `disk_write_guard` answers whether
this exact write on this exact device is allowed. None of them answers for the
others, and this module does not either: it asks all three and reports what they
said, so the screen has one place to read and one verdict to show.

Four rules hold:

* The verdict is yes only when all three owners say yes. Two out of three is a no.
* A refusal is never summarised away: the review names which owner refused.
* The device and the action are the ones the request named; this module never
  picks a disk, a default, or "the biggest one".
* Nothing here partitions, formats, mounts, unmounts or writes. The review is
  the last thing said before a write, not the write.
"""
import disk_write_guard
import install_preflight
import install_readiness

BAD_REQUEST = "طلب الكتابة لازم يكون فيه القرص والإجراء."
BAD_FACTS = "حقائق التثبيت لازم تكون mapping."


def _mapping(value, message):
    if not isinstance(value, dict):
        raise ValueError(message)
    return value


def build(*, request, preflight_state, profile_document, storage_summary,
          driver_summary, language="en"):
    """The review for one installation attempt, as data."""
    asked = _mapping(request, BAD_REQUEST)
    device = asked.get("device")
    action = asked.get("action")
    if not isinstance(device, str) or not device.strip().startswith("/dev/"):
        raise ValueError(BAD_REQUEST)
    # Each owner is asked its own question, and its own answer is kept whole.
    preflight = install_preflight.check(_mapping(preflight_state, BAD_FACTS))
    readiness = install_readiness.build_readiness(
        profile_document=profile_document,
        storage_summary=_mapping(storage_summary, BAD_FACTS),
        driver_summary=_mapping(driver_summary, BAD_FACTS))
    guard = disk_write_guard.check(asked)

    refused = []
    if not preflight["can_start"]:
        refused.append("preflight")
    if readiness["state"] == "blocked":
        refused.append("readiness")
    if not guard["allowed"]:
        refused.append("guard")

    review = {
        "device": device.strip(),
        "action": action,
        "profile_name": readiness["profile_name"],
        "package_count": readiness["package_count"],
        "external_requirements": list(readiness["external_requirements"]),
        "preflight": {"verdict": preflight["verdict"], "line": preflight["line"],
                      "blocking": list(preflight["blocking"])},
        "readiness": {"state": readiness["state"],
                      "line": install_readiness.describe(readiness, language),
                      "blockers": list(readiness["blockers"]),
                      "warnings": list(readiness["warnings"])},
        "guard": {"allowed": guard["allowed"], "line": guard["line"]},
        "refused_by": refused,
        "may_write": not refused,
    }
    review["line"] = describe(review)
    return review


def join_arabic(names):
    """Names joined the way Arabic joins them: a و on the last one, not a comma."""
    names = [name for name in names if name]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return "، ".join(names[:-1]) + " و" + names[-1]


def describe(review):
    """One Arabic line for the screen: what will happen, or who said no."""
    if not isinstance(review, dict):
        raise ValueError(BAD_FACTS)
    device = review.get("device") or "?"
    if review.get("may_write"):
        return "جاهز للكتابة على {}: التجهيز والملف الشخصي والحارس قالوا آه.".format(device)
    refused = review.get("refused_by") or []
    names = {"preflight": "التجهيز", "readiness": "الملف الشخصي", "guard": "حارس القرص"}
    who = join_arabic([names.get(name, name) for name in refused]) or "حد"
    return "مفيش كتابة على {}: {} قالوا لأ.".format(device, who)
