"""Is this the exact version that was reviewed, or just one with the same name?

A program reviewed as version 1.4.2 is not the same program when the file on disk
says 1.4.3. This module compares the version the file reports with the version that
was reviewed, and answers whether it is the same one.

The rules, and they are the whole design:

* Only the same version passes. A newer version is a different program that nobody
  reviewed, so it is refused with the two numbers named, not waved through because
  the name matches.
* A file that will not say what version it is has not been identified. Missing is a
  refusal, not an "unknown, carry on".
* Comparison is on numbers, not text: 1.4 and 1.4.0.0 are the same version, and a
  part that is not a number is refused rather than compared as a string.
* Nothing here opens a file or reads a resource. The caller hands in the two version
  strings, so a test can hand in exactly the case it wants to prove.
"""
SAME = "same"
NEWER = "newer"
OLDER = "older"
VERDICTS = (SAME, NEWER, OLDER)
MAX_PARTS = 4

BAD_VERSION = "رقم النسخة لازم يكون أرقام مفصولة بنقط، من جزئين لأربعة."
BAD_FOUND = "الملف مابيقولش رقم نسخته، فمش متعرّف."

SAME_LINE = "«{}» نفس النسخة اللي اتفحصت ({})."
NEWER_LINE = "«{}» نسخة أحدث ({} مقابل {}): حد ما راجعهاش."
OLDER_LINE = "«{}» نسخة أقدم ({} مقابل {}): مش اللي اتفحصت."
MISSING_LINE = "«{}» مابيقولش رقم نسخته، فمش هيتشغّل."


def _parts(value, what=BAD_VERSION):
    if not isinstance(value, str):
        raise ValueError(what)
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(what)
    pieces = cleaned.split(".")
    if not 2 <= len(pieces) <= MAX_PARTS:
        raise ValueError(what)
    numbers = []
    for piece in pieces:
        if not piece.isdigit():
            raise ValueError(what)
        numbers.append(int(piece))
    while len(numbers) < MAX_PARTS:
        numbers.append(0)
    return tuple(numbers)


def normalize(value):
    """The version as four numbers, so 1.4 and 1.4.0.0 compare equal."""
    return _parts(value)


def compare(found, expected):
    """Which of the four answers holds for this pair of versions."""
    have = _parts(found)
    want = _parts(expected)
    if have == want:
        return SAME
    for left, right in zip(have, want):
        if left > right:
            return NEWER
        if left < right:
            return OLDER
    return SAME


def verdict(name, found, expected):
    """Whether the file on disk is the exact version that was reviewed."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("الملف محتاج اسم.")
    if found is None or (isinstance(found, str) and not found.strip()):
        return {"name": name.strip(), "allowed": False, "verdict": "missing",
                "found": "", "expected": expected, "reason": MISSING_LINE.format(name.strip())}
    answer = compare(found, expected)
    if answer == SAME:
        reason = SAME_LINE.format(name.strip(), found.strip())
    elif answer == NEWER:
        reason = NEWER_LINE.format(name.strip(), found.strip(), expected.strip())
    else:
        reason = OLDER_LINE.format(name.strip(), found.strip(), expected.strip())
    return {"name": name.strip(), "allowed": answer == SAME, "verdict": answer,
            "found": found.strip(), "expected": expected.strip(), "reason": reason}


def describe(answer):
    """One Arabic line for the review panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    return answer["reason"]
