"""A package is only accepted when the file, the record and the key all agree.

The bill of materials says what a package should hash to. The signature says who
signed it. This module refuses to accept a package unless the bytes match the
record and the signature came from a key the caller already trusts — and it says
which of the two failed, because "unsigned" and "signed by a stranger" are not
the same problem.
"""
import re

NO_NAME = "اسم الحزمة ناقص."
NO_VERSION = "إصدار الحزمة ناقص."
NO_DIGEST = "بصمة الحزمة ناقصة في السجل."
BAD_DIGEST = "البصمة لازم تكون ٦٤ حرف hex."
NO_ACTUAL = "مفيش بصمة محسوبة للملف."
NO_SIGNATURE = "الحزمة مش موقّعة."
BAD_SIGNATURE = "التوقيع غلط."
NO_KEY = "مفيش مفتاح موقّع."
SHORT_KEY = "البصمة لازم تكون ٤٠ حرف hex كاملة، مش معرّف قصير."
UNKNOWN_KEY = "المفتاح مش من المفاتيح الموثوقة."
NO_PINNED = "لازم تحدد المفاتيح الموثوقة."
DIGEST_MISMATCH = "الملف مش مطابق للسجل."
VERIFIED = "الحزمة متحققة."
HEX40 = re.compile(r"^[0-9A-Fa-f]{40}$")
HEX64 = re.compile(r"^[0-9A-Fa-f]{64}$")
SIGNATURES = ("good", "bad", "missing")


def _hex(value, pattern, missing, malformed):
    """A hex value, or which of the two things went wrong: absent or wrong shape."""
    if not isinstance(value, str) or not value.strip():
        return None, missing
    text = value.strip().lower()
    if not pattern.match(text):
        return None, malformed
    return text, None


def verify(entry, evidence):
    """One package, accepted or refused with the reason it failed."""
    if not isinstance(entry, dict) or not isinstance(evidence, dict):
        raise ValueError("an entry and its evidence are mappings")
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        return {"ok": False, "reason": NO_NAME, "name": None}
    name = name.strip()
    version = entry.get("version")
    if not isinstance(version, str) or not version.strip():
        return {"ok": False, "reason": NO_VERSION, "name": name}
    version = version.strip()

    declared, problem = _hex(entry.get("sha256"), HEX64, NO_DIGEST, BAD_DIGEST)
    if problem:
        return {"ok": False, "reason": problem, "name": name}
    actual, problem = _hex(evidence.get("actual_sha256"), HEX64, NO_ACTUAL, BAD_DIGEST)
    if problem:
        return {"ok": False, "reason": problem, "name": name}

    pinned = evidence.get("pinned")
    if not isinstance(pinned, list) or not pinned:
        return {"ok": False, "reason": NO_PINNED, "name": name}
    trusted = []
    for item in pinned:
        fingerprint, problem = _hex(item, HEX40, SHORT_KEY, SHORT_KEY)
        if problem:
            return {"ok": False, "reason": problem, "name": name}
        trusted.append(fingerprint)

    signature = (evidence.get("signature") or "missing").strip().lower()
    if signature not in SIGNATURES:
        return {"ok": False, "reason": BAD_SIGNATURE, "name": name}
    if signature == "missing":
        return {"ok": False, "reason": NO_SIGNATURE, "name": name, "status": "unsigned"}
    if signature == "bad":
        return {"ok": False, "reason": BAD_SIGNATURE, "name": name, "status": "bad"}

    key, problem = _hex(evidence.get("key"), HEX40, NO_KEY, SHORT_KEY)
    if problem:
        return {"ok": False, "reason": problem, "name": name}
    if key not in trusted:
        return {"ok": False, "reason": UNKNOWN_KEY, "name": name, "status": "untrusted"}
    if declared != actual:
        return {"ok": False, "reason": DIGEST_MISMATCH, "name": name, "status": "mismatch"}

    return {
        "ok": True,
        "reason": VERIFIED,
        "name": name,
        "version": version,
        "sha256": actual,
        "key": key,
        "status": "verified",
    }


def summary(results):
    """Every package, refused as a whole if one of them is not accepted."""
    if not isinstance(results, list):
        return {"ok": False, "reason": NO_NAME, "accepted": [], "refused": []}
    accepted = []
    refused = []
    for result in results:
        if not isinstance(result, dict) or "ok" not in result:
            raise ValueError("a result has an outcome")
        if result["ok"]:
            accepted.append(result)
        else:
            refused.append(result)
    return {
        "ok": not refused,
        "reason": VERIFIED if not refused else refused[0]["reason"],
        "accepted": accepted,
        "refused": refused,
    }


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a result has an outcome")
    if "accepted" in result:
        if result["ok"]:
            return "توقيع الحزم: %d حزمة متحققة." % len(result["accepted"])
        return "توقيع الحزم: %d متحققة، %d مرفوضة — %s." % (
            len(result["accepted"]), len(result["refused"]), result["reason"])
    if not result["ok"]:
        return "توقيع الحزمة: مرفوضة — %s" % result["reason"]
    return "توقيع الحزمة: %s %s متحققة بمفتاح %s." % (
        result["name"], result["version"], result["key"][-8:])
