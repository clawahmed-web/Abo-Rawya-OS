"""Updating the system's own components: a signed manifest, and the owner's word.

Two modules already exist for pieces of this: `update_manifest` verifies that a
manifest is signed by a trusted key and that every file matches its digest, and
`update_transaction` orders a safe swap with a verified snapshot first. This
module puts them in one place for the system updating itself, and adds the cap
that the owner set: a self-update does not start on its own word, it starts on
his, and his word has to name the version.

Four rules hold:

* No manifest without a signature from a trusted key, checked against the files
  actually on disk. A refused manifest means no plan.
* No transaction without a verified snapshot and enough room, on the order
  `update_transaction` already defines.
* No self-update on the system's own initiative: the owner's word must name the
  target version exactly. A general approval is not the word.
* Nothing here downloads, swaps or installs anything. It answers whether a
  self-update may be planned, and hands back the order.
"""
import update_manifest
import update_transaction

BAD_REQUEST = "خطة التحديث الذاتي محتاجة طلب."
NO_MANIFEST = "مفيش مانيفست موقّع، فمفيش تحديث للنفس."
MANIFEST_REFUSED = "المانيفست مرفوض: {}"
TRANSACTION_REFUSED = "الخطة مرفوضة: {}"
NO_OWNER_WORD = "التحديث الذاتي محتاج كلمة المالك، ومش من قرار النظام."
WRONG_OWNER_WORD = "كلمة المالك «{}» مش بتسمّي النسخة «{}»."
READY = "خطة تحديث ذاتي جاهزة من {} لـ{}: {} خطوة، وأولها لقطة متحققة."


def _word_names_version(word, target):
    if not isinstance(word, str):
        return False
    return word.strip() == str(target).strip()


def plan(request):
    """Whether a self-update may be planned, and the order if it may."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    manifest = request.get("manifest")
    if not isinstance(manifest, dict):
        return _refused(NO_MANIFEST)
    try:
        checked = update_manifest.verify(manifest, request.get("origin"),
                                         request.get("signature"), request.get("trusted"),
                                         request.get("actual"))
    except ValueError as error:
        return _refused(MANIFEST_REFUSED.format(error))
    if not checked.get("ok"):
        return _refused(MANIFEST_REFUSED.format(checked.get("reason", "")))
    target = request.get("target") or manifest.get("version")
    current = request.get("current")
    try:
        move = update_transaction.plan(current, target, manifest.get("files"),
                                       request.get("snapshot"), request.get("free_mb"),
                                       request.get("needed_mb"), bool(request.get("running")))
    except ValueError as error:
        return _refused(TRANSACTION_REFUSED.format(error))
    if not move.get("allowed"):
        return _refused(TRANSACTION_REFUSED.format(move.get("reason", "")))
    word = request.get("owner_word")
    if word in (None, ""):
        return _refused(NO_OWNER_WORD, version=target)
    if not _word_names_version(word, target):
        return _refused(WRONG_OWNER_WORD.format(word, target), version=target)
    return {
        "allowed": True,
        "version": target,
        "from": current,
        "steps": list(move.get("steps") or []),
        "reasons": [],
        "owner_word_ok": True,
        "signer": checked.get("signer"),
        "manifest_digest": checked.get("digest"),
        "snapshot": move.get("snapshot"),
        "line": READY.format(current, target, len(move.get("steps") or [])),
    }


def _refused(reason, version=None):
    return {"allowed": False, "version": version, "from": None, "steps": [],
            "reasons": [reason], "owner_word_ok": False, "line": reason}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict):
        raise ValueError(BAD_REQUEST)
    return answer.get("line") or NO_MANIFEST


def is_allowed(answer):
    """True only for a self-update that passed every rule."""
    return isinstance(answer, dict) and answer.get("allowed") is True


def needs_owner_word():
    """The cap itself, as one line, for any caller that asks."""
    return NO_OWNER_WORD
