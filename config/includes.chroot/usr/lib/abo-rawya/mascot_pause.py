"""What the mascot is doing right now, said in Arabic for the panel.

`pause_rules` owns the decision: it is the one place that answers whether the mascot
is paused, why, and what is open to it. This module is the panel's side of that same
answer — the Arabic line the owner reads — and it decides nothing itself.

The rules, and they are the whole design:

* One owner. Every answer here is `pause_rules.state` read back, so the two can never
  disagree and no result depends on which module was asked first.
* The owner's own pause is named as his, because a companion that went quiet on its
  own and a companion he switched off are different things to a person.
* The security side is reported as still running, so "paused" never reads as
  "unprotected".
* Nothing here reads a process list or a window. The caller hands in the facts.
"""
import pause_rules as rules

MANUAL = rules.MANUAL
GAME = rules.GAME
FULLSCREEN = rules.FULLSCREEN
INCOGNITO = rules.INCOGNITO_FACT
FOCUS = rules.FOCUS
SIGNALS = rules.FACTS
ALWAYS_ON = rules.ALWAYS_ON

BAD_SIGNALS = "الإشارات لازم تكون قاموس."
UNKNOWN_SIGNAL = "الإشارة «{}» مش معروفة."
BAD_VALUE = "الإشارة «{}» لازم تكون أيوه أو لأ."

PAUSED = "الماسك واقف: {}."
RUNNING = "الماسك شغال."
MANUAL_LINE = "الوقفة دي وقفتك إنت، ومحدش بيرفعها غيرك."

_WORDS = {
    MANUAL: "وقفتك إنت",
    GAME: "لعبة شغالة",
    FULLSCREEN: "نافذة ملء الشاشة",
    INCOGNITO: "وضع incognito",
    FOCUS: "جلسة تركيز",
}


def reasons(signals=None):
    """Why the mascot is paused, the owner's own pause first."""
    return rules.reasons(signals or {})


def state(signals=None):
    """The panel's answer, read back from the one owner of the decision."""
    answer = rules.state(signals or {})
    found = answer["reasons"]
    return {"paused": answer["paused"], "reasons": list(found),
            "observations": answer["observe"],
            "still_running": list(answer["still_running"]),
            "reason": PAUSED.format("، ".join(_WORDS[name] for name in found))
                      if found else RUNNING}


def observations_allowed(signals=None):
    """Whether the mascot may notice the desktop right now."""
    return rules.state(signals or {})["observe"]


def resume_when(signals=None):
    """What has to clear before the mascot comes back by itself."""
    return reasons(signals)


def describe(answer):
    """One Arabic line for the mascot's panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    if answer.get("reasons") == [MANUAL]:
        return answer["reason"] + " " + MANUAL_LINE
    return answer["reason"]
