"""Why it broke, with a confidence, and never a guess dressed as an answer.

`fault_locator` says where the fault is. This module says why, and it is built
so that "I don't know" is a real answer: a cause is only stated when a named
rule matches the evidence it was handed, and the confidence is the rule's own,
not the module's mood. When two rules of the same strength both fit, the
confidence drops and both explanations are listed, because choosing one of them
would be a guess.

Four rules hold:

* A cause needs a match: no matching rule means "مش عارف السبب بالظبط" plus the
  closest hint and a safe next step that would settle it.
* Confidence belongs to the rule: space, a busy port, a broken dependency and a
  failed dependency unit are high; a refused permission or a recent config
  change are medium.
* Two equally good explanations is a lower confidence and both causes, never a
  silent pick.
* Nothing here reads the machine, repairs anything or retries anything.
"""
HIGH = "high"
MEDIUM = "medium"
LOW = "low"
UNKNOWN = "unknown"
CONFIDENCES = (HIGH, MEDIUM, LOW, UNKNOWN)

HIGH_AR = "عالي"
MEDIUM_AR = "متوسط"
LOW_AR = "ضعيف"
UNKNOWN_AR = "مش عارف"
LABELS = {HIGH: HIGH_AR, MEDIUM: MEDIUM_AR, LOW: LOW_AR, UNKNOWN: UNKNOWN_AR}

BAD_PLACE = "السبب محتاج مكان من fault_locator."
BAD_EVIDENCE = "الدليل لازم يكون قاموس."

NO_SPACE = "no space left on device"
ADDRESS_IN_USE = "address already in use"
PERMISSION_DENIED = "permission denied"

CAUSE_NO_SPACE = "المساحة خلصت على {}."
CAUSE_PORT = "البورت محجوز بالفعل، فالخدمة {} ماقدرتش تبدأ."
CAUSE_DEPENDENCY = "الحزمة {} واقفة على الاعتمادية «{}» اللي حالتها مكسورة."
CAUSE_UNIT_DEPENDENCY = "الوحدة {} واقفة على «{}» وهي فاشلة."
CAUSE_PERMISSION = "صلاحية مرفوضة في {}."
CAUSE_CONFIG = "الإعداد اتغيّر قبل الفشل في {}."
CAUSE_UNKNOWN = "مش عارف السبب بالظبط."
HINT_UNREAD = "فيه سطور في السجل مافيهاش نمط معروف."
HINT_NO_EVIDENCE = "مفيش سجل ولا اعتماديات أوصلتلي عن {}."
HINT_TWO = "أكتر من سبب محتمل بنفس القوة: {}."

STEP_SEND_JOURNAL = "ابعتلي آخر ٥٠ سطر من سجل {} وأنا أقولك السبب."
STEP_CHECK_DEPENDENCY = "اقرا حالة الاعتمادية «{}» للقراءة بس قبل أي تصرف."
STEP_FREE_SPACE = "شوف أكبر مستهلك للمساحة في {} للقراءة بس، قبل أي حذف."
STEP_READ_CONFIG = "اقرا آخر تعديل على إعداد {} قبل الفشل."


def _journal_text(evidence):
    lines = evidence.get("journal") or []
    if not isinstance(lines, (list, tuple)):
        return ""
    return "\n".join(str(line) for line in lines).lower()


def _rules(place, evidence):
    """Every rule that matches, strongest first, each with its own confidence."""
    component = (place.get("component") or "") if isinstance(place, dict) else ""
    kind = (place.get("kind") or "") if isinstance(place, dict) else ""
    journal = _journal_text(evidence)
    found = []

    if NO_SPACE in journal:
        found.append({
            "confidence": HIGH,
            "cause": CAUSE_NO_SPACE.format(component),
            "next_step": STEP_FREE_SPACE.format(component),
            "rule": "no_space",
        })

    if kind == "service" and ADDRESS_IN_USE in journal:
        found.append({
            "confidence": HIGH,
            "cause": CAUSE_PORT.format(component),
            "next_step": STEP_SEND_JOURNAL.format(component),
            "rule": "address_in_use",
        })

    broken = evidence.get("broken_dependency") or ""
    if kind == "package" and broken:
        found.append({
            "confidence": HIGH,
            "cause": CAUSE_DEPENDENCY.format(component, broken),
            "next_step": STEP_CHECK_DEPENDENCY.format(broken),
            "rule": "broken_dependency",
        })

    failed_on = evidence.get("failed_dependency") or ""
    if kind == "service" and failed_on:
        found.append({
            "confidence": HIGH,
            "cause": CAUSE_UNIT_DEPENDENCY.format(component, failed_on),
            "next_step": STEP_SEND_JOURNAL.format(failed_on),
            "rule": "failed_dependency",
        })

    if PERMISSION_DENIED in journal:
        found.append({
            "confidence": MEDIUM,
            "cause": CAUSE_PERMISSION.format(component),
            "next_step": STEP_SEND_JOURNAL.format(component),
            "rule": "permission_denied",
        })

    if evidence.get("config_changed") is True:
        found.append({
            "confidence": MEDIUM,
            "cause": CAUSE_CONFIG.format(component),
            "next_step": STEP_READ_CONFIG.format(component),
            "rule": "config_changed",
        })

    return found


def _unknown(place, evidence, hint=None):
    component = (place.get("component") or "") if isinstance(place, dict) else ""
    return {
        "confidence": UNKNOWN,
        "label": UNKNOWN_AR,
        "cause": CAUSE_UNKNOWN,
        "hint": hint or (HINT_UNREAD if (evidence or {}).get("journal") else HINT_NO_EVIDENCE.format(component)),
        "next_step": STEP_SEND_JOURNAL.format(component or "المكوّن"),
        "rules": [],
    }


def explain(place, evidence=None):
    """One place in, one cause with a confidence out."""
    if not isinstance(place, dict):
        raise ValueError(BAD_PLACE)
    if evidence is not None and not isinstance(evidence, dict):
        raise ValueError(BAD_EVIDENCE)
    data = dict(evidence or {})
    matches = _rules(place, data)
    if not matches:
        return _unknown(place, data)
    best = matches[0]["confidence"]
    tied = [item for item in matches if item["confidence"] == best]
    if len(tied) > 1:
        causes = [item["cause"] for item in tied]
        return {
            "confidence": LOW,
            "label": LOW_AR,
            "cause": HINT_TWO.format(" / ".join(causes)),
            "hint": HINT_TWO.format(" / ".join(causes)),
            "next_step": STEP_SEND_JOURNAL.format(place.get("component") or "المكوّن"),
            "rules": [item["rule"] for item in tied],
            "causes": causes,
        }
    winner = matches[0]
    return {
        "confidence": winner["confidence"],
        "label": LABELS[winner["confidence"]],
        "cause": winner["cause"],
        "hint": "",
        "next_step": winner["next_step"],
        "rules": [winner["rule"]],
        "causes": [winner["cause"]],
    }


def explain_all(places, evidence=None, by_component=None):
    """Every place, and the causes that could not be named."""
    if not isinstance(places, (list, tuple)):
        raise ValueError(BAD_PLACE)
    shared = dict(evidence or {})
    per = dict(by_component or {})
    causes = []
    for place in places:
        component = place.get("component") or ""
        item = explain(place, per.get(component, shared))
        item["component"] = component
        causes.append(item)
    named = [item for item in causes if item["confidence"] != UNKNOWN]
    return {"causes": causes, "named": named,
            "unnamed": [item for item in causes if item["confidence"] == UNKNOWN],
            "line": describe(causes)}


def describe(causes):
    """One Arabic line for the panel."""
    if not causes:
        return "مفيش حاجة أشرح سببها."
    named = [item for item in causes if item["confidence"] != UNKNOWN]
    if not named:
        return "فيه {} عطل، وسببهم مش معروف من غير تخمين.".format(len(causes))
    if len(named) == len(causes):
        return "السبب اتحدد لـ{} عطل بثقة {}.".format(len(named), causes[0]["label"])
    return "السبب اتحدد لـ{} من {}، والباقي مش معروف.".format(len(named), len(causes))


def is_certain(cause):
    """True only for a high-confidence cause."""
    return isinstance(cause, dict) and cause.get("confidence") == HIGH
