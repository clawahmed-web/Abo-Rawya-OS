"""A signature is only worth something if it is the right key over the right bytes.

Three things can each be true on their own and still leave you unprotected: the
signature is good, the key is ours, and the bytes are the ones we meant to sign.
This module refuses unless all three hold.
"""
KEY_FINGERPRINT = "CC49EB9E13EED97A6B69AB0D8FBD343019B3C7BC"

BAD_SIGNATURE = "التوقيع مش سليم."
UNKNOWN_KEY = "المفتاح اللي وقّع مش موجود عندنا."
EXPIRED_KEY = "المفتاح اللي وقّع منتهي."
WRONG_KEY = "التوقيع بمفتاح تاني، مش مفتاح الإصدار."
SHORT_KEY = "بصمة ناقصة: لازم البصمة الكاملة مش آخر ٨ حروف."
BAD_DIGEST = "البصمة مش sha256 صحيحة."
WRONG_BYTES = "التوقيع على ملف تاني، مش الملف اللي عندنا."
READY = "التوقيع سليم ومربوط بالملف الصح."


def normalise(fingerprint):
    """A fingerprint without the spaces or colons people paste it with."""
    if not isinstance(fingerprint, str):
        raise ValueError("a fingerprint is text")
    return "".join(ch for ch in fingerprint.upper() if ch not in " :\t\n")


def _report(row):
    if not isinstance(row, dict):
        raise ValueError("a verification report is a mapping")
    status = row.get("status")
    if not isinstance(status, str) or not status.strip():
        raise ValueError("a report has a status")
    return {
        "status": status.strip().lower(),
        "fingerprint": normalise(row.get("fingerprint") or ""),
        "digest": (row.get("digest") or "").strip().lower()
        if isinstance(row.get("digest") or "", str) else "",
    }


def check(report, expected=KEY_FINGERPRINT):
    """Does this verification report describe a signature we accept?"""
    row = _report(report)
    wanted = normalise(expected)
    if len(wanted) != 40:
        return {"ok": False, "reason": SHORT_KEY, "fingerprint": row["fingerprint"]}
    if row["status"] in ("bad", "invalid", "badsig"):
        return {"ok": False, "reason": BAD_SIGNATURE, "fingerprint": row["fingerprint"]}
    if row["status"] in ("expired", "keyexpired"):
        return {"ok": False, "reason": EXPIRED_KEY, "fingerprint": row["fingerprint"]}
    if row["status"] != "good":
        return {"ok": False, "reason": UNKNOWN_KEY, "fingerprint": row["fingerprint"]}
    if len(row["fingerprint"]) != 40:
        return {"ok": False, "reason": SHORT_KEY, "fingerprint": row["fingerprint"]}
    if row["fingerprint"] != wanted:
        return {"ok": False, "reason": WRONG_KEY, "fingerprint": row["fingerprint"]}
    digest = row["digest"]
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        return {"ok": False, "reason": BAD_DIGEST, "fingerprint": row["fingerprint"]}
    return {"ok": True, "reason": READY, "fingerprint": row["fingerprint"], "digest": digest}


def binds(document, report, expected=KEY_FINGERPRINT):
    """Is this signature over this document, and not over some other one?"""
    verdict = check(report, expected)
    if not verdict["ok"]:
        return verdict
    try:  # imported flat by the tests, as a package by the installer
        from . import sbom
    except ImportError:
        import sbom
    try:
        found = sbom.digest(document)
    except ValueError as error:
        raise ValueError(str(error))
    if found != verdict["digest"]:
        return {"ok": False, "reason": WRONG_BYTES, "digest": found}
    return {"ok": True, "reason": READY, "digest": found}


def line(verdict):
    """One line for the log."""
    if not isinstance(verdict, dict) or "ok" not in verdict:
        raise ValueError("a verdict is a check result")
    if not verdict["ok"]:
        return "توقيع: مرفوض — %s" % verdict["reason"]
    return "توقيع: مقبول، بصمة %s." % verdict["digest"][:12]
