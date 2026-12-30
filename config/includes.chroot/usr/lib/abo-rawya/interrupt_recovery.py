"""What the machine is in the middle of, after the power went out.

An update, a download or a restore can stop halfway: the power dies, the network
drops, or the disk fills. When the machine comes back, the question is not "what
happened" but "what state am I in, and what is the safe next move". This module
answers that from the journal the operation left behind.

Five rules hold:

* The phase decides the danger. Before the swap nothing has been applied, so
  throwing the staging away and starting again is safe. During the swap the files
  are half old and half new, and that is the only place where a wrong step loses
  the system.
* No snapshot, no guessing. A swap with no verified snapshot is reported as
  unknown, and the only advice is to stop and say so.
* A full disk stops the recovery before it starts. Freeing space is a step, not an
  assumption.
* An unknown phase is not guessed at. It comes back as unknown with the safe move.
* Nothing here deletes, mounts or writes: it returns the state and the order of
  steps, and the caller performs them.
"""
import re

CLEAN = "clean"
INTERRUPTED = "interrupted"
UNKNOWN = "unknown"
STATES = (CLEAN, INTERRUPTED, UNKNOWN)

KINDS = ("update", "download", "restore")
PHASES = ("snapshot", "staging", "verify", "swap", "post_check", "done")
SAFE_PHASES = ("snapshot", "staging", "verify")

RESERVE_MB = 512
SHA256 = re.compile(r"^[0-9a-f]{64}$")

NOT_A_JOURNAL = "السجل لازم يبقى تفاصيل العملية."
BAD_KIND = "العملية يا تحديث يا تنزيل يا استعادة."
BAD_PHASE = "المرحلة مش معروفة."
BAD_TIME = "وقت البداية لازم يبقى ثواني صحيحة."
NO_SNAPSHOT = "التبديل حصل من غير لقطة متحققة، ومش هخمّن."


def _journal(value):
    if not isinstance(value, dict):
        raise ValueError(NOT_A_JOURNAL)
    kind = value.get("kind")
    if kind not in KINDS:
        raise ValueError(BAD_KIND)
    phase = value.get("phase")
    if phase not in PHASES:
        raise ValueError(BAD_PHASE)
    started = value.get("started_at")
    if isinstance(started, bool) or not isinstance(started, int) or started < 0:
        raise ValueError(BAD_TIME)
    return {"kind": kind, "phase": phase, "started_at": started,
            "snapshot": value.get("snapshot"),
            "staging": value.get("staging") or "",
            "free_mb": value.get("free_mb")}


def _snapshot(value):
    if not isinstance(value, dict) or value.get("verified") is not True:
        return ""
    digest = value.get("digest")
    if not isinstance(digest, str) or not SHA256.match(digest.strip().lower()):
        return ""
    return digest.strip().lower()


def _number(value, what):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("{} لازم يبقى رقم صحيح.".format(what))
    return value


def assess(journal):
    """The state after an interruption, and the safe order of steps."""
    clean = _journal(journal)
    phase = clean["phase"]
    if phase == "done":
        return {"state": CLEAN, "kind": clean["kind"], "phase": phase,
                "reason": "العملية خلصت، مفيش حاجة معلّقة.", "steps": []}
    free = _number(clean["free_mb"], "المساحة")
    if free is not None and free < RESERVE_MB:
        return {"state": INTERRUPTED, "kind": clean["kind"], "phase": phase,
                "reason": "القرص قرب يمتلي، والاستعادة محتاجة مساحة الأول.",
                "steps": [
                    "فضّي مساحة لحد ما يبقى فيه {} ميجا حرة على الأقل".format(RESERVE_MB),
                    "متبدأش أي خطوة تانية قبل ما المساحة تكفي",
                    "بعد كده ابدأ من جديد من نفس المرحلة",
                ]}
    if phase in SAFE_PHASES:
        return {"state": INTERRUPTED, "kind": clean["kind"], "phase": phase,
                "reason": "الانقطاع حصل قبل التبديل، فالملفات القديمة زي ما هي.",
                "steps": [
                    "امسح مجلد staging {} وابدأ من الأول".format(clean["staging"] or "اللي اتعمل"),
                    "اتأكد إن اللقطة لسه موجودة ومتحققة قبل ما تعيد",
                    "عيد نفس المرحلة من غير ما تلمس ملفات النظام",
                ]}
    if phase == "swap":
        digest = _snapshot(clean["snapshot"])
        if not digest:
            return {"state": UNKNOWN, "kind": clean["kind"], "phase": phase,
                    "reason": NO_SNAPSHOT,
                    "steps": [
                        "متلمسش أي ملف دلوقتي ومتقفلش الجهاز",
                        "شوف اللقطة المتحققة اللي قبل التحديث وقوللي بصمتها",
                        "لو مفيش لقطة، ده محتاج قرار من صاحب الجهاز مش خطوة تلقائية",
                    ]}
        return {"state": INTERRUPTED, "kind": clean["kind"], "phase": phase,
                "reason": "التبديل اتقطع في نصه: فيه ملفات جديدة وفيه قديمة.",
                "steps": [
                    "اتأكد من بصمة كل ملف اتكتب قبل ما تكمل",
                    "لو البصمات مطابقة: كمّل من المرحلة اللي بعد التبديل",
                    "لو فيه ملف مش مطابق: ارجع للقطة {} على طول".format(digest[:8]),
                    "بعد الرجوع اتأكد إن النسخة القديمة شغالة قبل أي محاولة تانية",
                ]}
    if phase == "post_check":
        digest = _snapshot(clean["snapshot"])
        return {"state": INTERRUPTED, "kind": clean["kind"], "phase": phase,
                "reason": "التبديل خلص والفحص البعدي هو اللي اتقطع.",
                "steps": [
                    "شغّل الفحص البعدي تاني على النسخة الجديدة",
                    "لو الفحص فشل: ارجع للقطة {} لو موجودة".format(digest[:8] if digest else "قبل التحديث"),
                    "لو الفحص نجح: العملية خلصت",
                ]}
    return {"state": UNKNOWN, "kind": clean["kind"], "phase": phase,
            "reason": "المرحلة مش في القايمة، ومش هخمّن.", "steps": []}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in STATES:
        raise ValueError("الإجابة مش معروفة.")
    if answer["state"] == CLEAN:
        return answer["reason"]
    return "{} {}".format(answer["state"] + ":", answer["reason"])
