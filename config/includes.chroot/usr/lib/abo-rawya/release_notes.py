"""Release notes that say what changed and what is still wrong.

A release is read by somebody deciding whether to install it, so the note has to
answer three things in order: what is new, what was fixed, and what is still
broken. This module builds that note from entries the work already produced, and
refuses the notes that would mislead.

Five rules hold:

* Every entry points at its work. A feature or a fix without a patch number or a
  pull request reference is not an entry, it is a claim.
* Nothing is said twice. The same line in two sections is refused, because a reader
  cannot tell which one is true.
* A stable note carries no blocking issue. If something blocking is still open, the
  release is not stable and the note says so by refusing to be written.
* The version is numbers and the channel is one of the three known ones.
* Nothing here writes a file or publishes anything: it returns the note as data and
  as text, and the caller decides where it goes.
"""
import re

CHANNELS = ("stable", "beta", "experimental")
SECTIONS = (("features", "الميزات"), ("fixes", "الإصلاحات"), ("known", "المشاكل المعروفة"))

VERSION = re.compile(r"^[0-9]+(\.[0-9]+)*$")
REFERENCE = re.compile(r"^(P[0-9]{1,4}|PR #[0-9]{1,5})$")

NOT_A_VERSION = "رقم الإصدار لازم يكون أرقام بنقط."
BAD_CHANNEL = "القناة مش stable ولا beta ولا experimental."
NOT_A_LIST = "قسم {} لازم يبقى قائمة."
BAD_ENTRY = "كل بند محتاج نص، والبند بيشاور على شغله بـP### أو PR #N."
NO_TEXT = "البند من غير نص."
DUPLICATE = "نفس البند مكرر في أكتر من قسم."
BLOCKING_ON_STABLE = "فيه مشكلة مانعة، والإصدار ده مش stable."


def _version(value):
    if not isinstance(value, str) or not VERSION.match(value.strip()):
        raise ValueError(NOT_A_VERSION)
    return value.strip()


def _channel(value):
    if value not in CHANNELS:
        raise ValueError(BAD_CHANNEL)
    return value


def _entry(item, key, needs_reference=True):
    if not isinstance(item, dict):
        raise ValueError(BAD_ENTRY)
    text = item.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError(NO_TEXT)
    clean = {"text": text.strip()}
    reference = item.get("ref")
    if reference is not None:
        if not isinstance(reference, str) or not REFERENCE.match(reference.strip()):
            raise ValueError(BAD_ENTRY)
        clean["ref"] = reference.strip()
    elif needs_reference:
        raise ValueError(BAD_ENTRY)
    if key == "known":
        blocking = item.get("blocking", False)
        if not isinstance(blocking, bool):
            raise ValueError(BAD_ENTRY)
        clean["blocking"] = blocking
    return clean


def _section(items, key):
    if items is None:
        return []
    if not isinstance(items, (list, tuple)):
        raise ValueError(NOT_A_LIST.format(key))
    return [_entry(item, key, needs_reference=(key != "known")) for item in items]


def note(version, channel="beta", features=None, fixes=None, known=None):
    """The note as data, or a refusal when it would mislead."""
    clean_version = _version(version)
    clean_channel = _channel(channel)
    built = {"features": _section(features, "features"),
             "fixes": _section(fixes, "fixes"),
             "known": _section(known, "known")}
    seen = {}
    for key, _ in SECTIONS:
        for item in built[key]:
            lowered = item["text"].lower()
            if lowered in seen:
                raise ValueError(DUPLICATE)
            seen[lowered] = key
    if clean_channel == "stable" and any(item["blocking"] for item in built["known"]):
        raise ValueError(BLOCKING_ON_STABLE)
    counts = {key: len(built[key]) for key, _ in SECTIONS}
    result = {"version": clean_version, "channel": clean_channel, "sections": built,
              "counts": counts, "total": sum(counts.values())}
    result["text"] = markdown(result)
    return result


def _lines(items):
    return ["- {} ({})".format(item["text"], item["ref"]) if item.get("ref")
            else "- {}".format(item["text"]) for item in items]


def markdown(entry):
    """The note as text somebody can paste into a release page."""
    if not isinstance(entry, dict) or "sections" not in entry:
        raise ValueError("الملاحظات مش معروفة.")
    head = "# إصدار {} ({})".format(entry["version"], entry["channel"])
    parts = [head]
    for key, title in SECTIONS:
        items = entry["sections"].get(key) or []
        if not items:
            continue
        parts.append("## {}".format(title))
        parts.extend(_lines(items))
    if entry["total"] == 0:
        parts.append("مفيش تغييرات مكتوبة في الإصدار ده.")
    return "\n".join(parts)


def describe(entry):
    """One Arabic line for the panel."""
    if not isinstance(entry, dict) or "counts" not in entry:
        raise ValueError("الملاحظات مش معروفة.")
    counts = entry["counts"]
    return "إصدار {} ({}): {} ميزة، {} إصلاح، {} مشكلة معروفة.".format(
        entry["version"], entry["channel"], counts["features"], counts["fixes"],
        counts["known"])
