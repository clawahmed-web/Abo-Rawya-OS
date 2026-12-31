"""What a repair may never touch, and what needs the owner's own word.

`repair_catalog` names the repairs and bounds their targets. This module is the
gate in front of them: it refuses the things that are never allowed, refuses a
repair whose target it cannot vouch for, and refuses anything that would cost
the owner money or turn off his security updates.

Five rules hold:

* The forbidden list wins over everything: the owner's data, his disks, boot,
  deleting files, turning off security updates, and any money.
* A setting under `/etc` needs a verified snapshot first, not a promise of one.
* A repair that the catalogue says needs the owner's word needs that word, and
  the word must name the action itself. Silence, a general "go ahead", or a word
  for a different action is not the word.
* A repair that needs a snapshot without one verified is refused, not queued.
* Nothing here runs a repair. It answers allowed or refused, with the reason.
"""
import repair_catalog

FORBIDDEN = "forbidden"
REFUSED = "refused"
ALLOWED = "allowed"

BAD_REQUEST = "الحارس محتاج طلب إصلاح."

USER_DATA_ROOTS = ("/home/", "/root/", "/media/", "/mnt/", "/boot/")
SECURITY_NAMES = ("unattended-upgrades", "apt-daily", "apt-daily-upgrade", "security")
MONEY_WORDS = ("price", "pay", "payment", "card", "invoice", "purchase", "buy", "subscribe")
DELETE_ACTIONS = ("delete", "delete_files", "remove", "rm", "wipe", "format", "mkfs")
SETTING_ACTION = "fix_setting"

FORBIDDEN_USER_DATA = "ممنوع: «{}» جوّه بيانات المستخدم أو قرصه."
FORBIDDEN_DELETE = "ممنوع: حذف ملفات مش من أفعال الإصلاح."
FORBIDDEN_SECURITY = "ممنوع: تعطيل تحديثات الأمان."
FORBIDDEN_MONEY = "ممنوع: أي حاجة بتدفع فلوس."
FORBIDDEN_UNKNOWN_ACTION = "ممنوع: الفعل «{}» مش في الكتالوج."
REFUSED_NO_SNAPSHOT = "مرفوض: «{}» بيغيّر إعداد ومحتاج لقطة متحققة قبله."
REFUSED_NO_WORD = "مرفوض: «{}» محتاج كلمة المالك على الفعل نفسه."
REFUSED_WRONG_WORD = "مرفوض: الكلمة «{}» مش بتسمّي الفعل «{}»."
REFUSED_BAD_PARAMS = "مرفوض: الفعل «{}» ناقص معامل أو هدفه مش مسموح."


def _text_of(request):
    parts = [str(request.get("action") or "")]
    for value in (request.get("params") or {}).values():
        parts.append(str(value))
    return " ".join(parts).lower()


def _targets(request):
    targets = list(request.get("targets") or [])
    for value in (request.get("params") or {}).values():
        if isinstance(value, str) and value.startswith("/"):
            targets.append(value)
    return targets


def forbidden(request):
    """Every hard refusal, in the order they are checked."""
    reasons = []
    action = str(request.get("action") or "")
    lowered = _text_of(request)
    if any(word in action.lower() for word in DELETE_ACTIONS):
        reasons.append(FORBIDDEN_DELETE)
    for target in _targets(request):
        if str(target).startswith(USER_DATA_ROOTS):
            reasons.append(FORBIDDEN_USER_DATA.format(target))
    if action == SETTING_ACTION and any(name in lowered for name in SECURITY_NAMES):
        reasons.append(FORBIDDEN_SECURITY)
    if any(word in lowered for word in MONEY_WORDS):
        reasons.append(FORBIDDEN_MONEY)
    return reasons


def _word_names_action(word, entry):
    if not isinstance(word, str):
        return False
    cleaned = word.strip()
    if not cleaned:
        return False
    return cleaned == entry["id"] or cleaned == entry["name"]


def check(request, catalog=None):
    """Allowed or refused, with every reason kept."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    if catalog is None:
        catalog = repair_catalog
    action = str(request.get("action") or "")
    reasons = []
    if not catalog.is_allowed(action):
        return {"action": action, "verdict": FORBIDDEN, "allowed": False,
                "reasons": [FORBIDDEN_UNKNOWN_ACTION.format(action)],
                "needs_owner_word": False, "owner_word_ok": False,
                "requires_snapshot": False}
    entry = catalog.get(action)
    reasons.extend(forbidden(request))
    validation = catalog.validate(action, request.get("params") or {})
    if not validation["ok"]:
        reasons.append(REFUSED_BAD_PARAMS.format(action))
    requires_snapshot = bool(entry["needs_snapshot"])
    if requires_snapshot and request.get("snapshot_verified") is not True:
        reasons.append(REFUSED_NO_SNAPSHOT.format(action))
    needs_word = bool(entry["needs_owner_word"])
    word = request.get("owner_word")
    word_ok = _word_names_action(word, entry) if needs_word else False
    if needs_word:
        if word in (None, ""):
            reasons.append(REFUSED_NO_WORD.format(action))
        elif not word_ok:
            reasons.append(REFUSED_WRONG_WORD.format(word, action))
    hard = [reason for reason in reasons if reason.startswith("ممنوع")]
    verdict = FORBIDDEN if hard else (REFUSED if reasons else ALLOWED)
    return {
        "action": action,
        "verdict": verdict,
        "allowed": verdict == ALLOWED,
        "reasons": reasons,
        "needs_owner_word": needs_word,
        "owner_word_ok": word_ok,
        "requires_snapshot": requires_snapshot,
        "risk": entry["risk"],
        "reversible": entry["reversible"],
    }


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict):
        raise ValueError(BAD_REQUEST)
    if answer["verdict"] == ALLOWED:
        return "«{}» مسموح، وباقي التنفيذ محتاج موافقة المالك.".format(answer["action"])
    return answer["reasons"][0] if answer["reasons"] else "مرفوض."


def is_allowed(answer):
    """True only for a repair that passed every rule."""
    return isinstance(answer, dict) and answer.get("verdict") == ALLOWED
