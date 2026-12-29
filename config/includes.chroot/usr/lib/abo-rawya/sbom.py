"""What is inside the image, written down in a form somebody else can check.

The bill of materials is only worth something if it is complete and if it can
be verified later. So this module refuses an entry it cannot describe, keeps
the order stable, and gives the document a digest that a later check can
compare against.
"""
import hashlib
import json

SCHEMA = 1
NOASSERTION = "NOASSERTION"

NOT_A_LIST = "مفيش قائمة حزم، فمفيش قائمة مكونات."
EMPTY = "القائمة فاضية، ومفيش صورة من غير حزم."
BAD_ENTRY = "حزمة ناقصة وصف: لازم اسم وإصدار ومصدر."
CONFLICT = "نفس الحزمة متكررة بوصفين مختلفين."
DIGEST_MISMATCH = "البصمة مش مطابقة — الملف اتغيّر بعد ما اتكتب."
READY = "قائمة المكونات جاهزة."


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a package needs a %s" % field)
    return value.strip()


def _entry(row):
    if not isinstance(row, dict):
        raise ValueError(BAD_ENTRY)
    return {
        "name": _text(row.get("name"), "name"),
        "version": _text(row.get("version"), "version"),
        "source": _text(row.get("source"), "source"),
        "license": (row.get("license") or NOASSERTION).strip()
        if isinstance(row.get("license") or NOASSERTION, str) else NOASSERTION,
    }


def build(packages, project=None):
    """A deterministic document, or a refusal with a reason."""
    if not isinstance(packages, list):
        return {"ok": False, "reason": NOT_A_LIST, "packages": [], "count": 0}
    if not packages:
        return {"ok": False, "reason": EMPTY, "packages": [], "count": 0}
    cleaned = [_entry(row) for row in packages]
    cleaned.sort(key=lambda p: (p["name"], p["version"], p["source"]))
    seen = {}
    for entry in cleaned:
        key = (entry["name"], entry["version"])
        if key in seen and seen[key] != (entry["source"], entry["license"]):
            return {"ok": False, "reason": CONFLICT, "packages": [], "count": 0}
        seen[key] = (entry["source"], entry["license"])
    doc = {
        "schema": SCHEMA,
        "project": (project or "").strip() if isinstance(project, str) else "",
        "packages": cleaned,
        "count": len(cleaned),
    }
    doc["digest"] = digest(doc)
    doc["ok"] = True
    doc["reason"] = READY
    return doc


def digest(doc):
    """A digest over the package list only, so the digest line can change."""
    if not isinstance(doc, dict) or "packages" not in doc:
        raise ValueError("a document has a package list")
    body = json.dumps(doc["packages"], sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def verify(doc, expected=None):
    """Does the list still match the digest written with it?"""
    if not isinstance(doc, dict) or "packages" not in doc:
        raise ValueError("a document has a package list")
    found = digest(doc)
    want = expected if isinstance(expected, str) and expected.strip() else doc.get("digest")
    if not isinstance(want, str) or not want.strip():
        return {"ok": False, "reason": DIGEST_MISMATCH, "digest": found}
    if want.strip() != found:
        return {"ok": False, "reason": DIGEST_MISMATCH, "digest": found}
    return {"ok": True, "reason": READY, "digest": found}


def gaps(doc):
    """Which packages the document cannot describe fully."""
    if not isinstance(doc, dict) or "packages" not in doc:
        raise ValueError("a document has a package list")
    missing = []
    for entry in doc["packages"]:
        if not isinstance(entry, dict):
            raise ValueError("a package is a mapping")
        if (entry.get("license") or NOASSERTION) == NOASSERTION:
            missing.append(entry.get("name") or "?")
    return sorted(set(missing))


def line(doc):
    """One line for the log."""
    if not isinstance(doc, dict) or "count" not in doc:
        raise ValueError("a document has a count")
    if not doc.get("ok"):
        return "قائمة مكونات: مفيش — %s" % doc.get("reason", "")
    return "قائمة مكونات: %d حزمة، %d من غير ترخيص، بصمة %s." % (
        doc["count"], len(gaps(doc)), (doc.get("digest") or "")[:12]
    )
