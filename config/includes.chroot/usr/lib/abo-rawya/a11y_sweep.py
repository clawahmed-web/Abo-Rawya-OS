"""The eight-hour accessibility sweep, planned before it is run.

The owner asked for accessibility testing that runs for eight hours. That is not one
test; it is a night of them, and a night needs a plan so that no check is skipped and
none runs twice. This module writes that plan: the phases, how long each takes, when
each one starts, and what is left when part of it is done.

The rules, and they are the whole design:

* The phases add up to the budget the owner asked for, and the plan says so in
  minutes rather than assuming it.
* A budget too small for the phases is refused with the shortfall named. Phases are
  not quietly shortened to fit.
* Every phase says what it checks, so a finished night can be read as coverage rather
  than as a number.
* Nothing here runs a test or opens a window. It writes the plan and reads back what
  was finished.
"""
BUDGET_MINUTES = 8 * 60

PHASES = (
    ("keyboard", 90, "كل حاجة بتوصل بالكيبورد لوحدها، والتركيز بيبان فين."),
    ("names", 75, "كل زرار وحقل له اسم مقروء، مش أيقونة ساكتة."),
    ("contrast", 60, "النص على الخلفية مقروء في الوضعين الفاتح والغامق."),
    ("rtl", 75, "الاتجاه والترتيب والنصوص اللي تفضل LTR."),
    ("scale", 60, "١٠٠ و١٥٠ و٢٠٠٪ من غير قص ولا سكرول مخفي."),
    ("dialogs", 60, "الحوارات بتمسك التركيز وبترجّعه لمكانه."),
    ("forms", 60, "الأخطاء مكتوبة ومرتبطة بالحقل، ومفيش حقل بلا تسمية."),
)

BAD_BUDGET = "الميزانية لازم تكون دقايق صحيحة موجبة."
BAD_START = "وقت البداية لازم يكون بالساعة والدقيقة HH:MM."
SHORT = "الميزانية أقل من الخطة بـ{} دقيقة."
UNKNOWN_PHASE = "المرحلة «{}» مش في الخطة."


def _budget(value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(BAD_BUDGET)
    return value


def total_minutes():
    """How long the whole sweep takes, in minutes."""
    return sum(minutes for _, minutes, _ in PHASES)


def _clock(value):
    if not isinstance(value, str) or len(value) != 5 or value[2] != ":":
        raise ValueError(BAD_START)
    hours, minutes = value[:2], value[3:]
    if not hours.isdigit() or not minutes.isdigit():
        raise ValueError(BAD_START)
    hours, minutes = int(hours), int(minutes)
    if hours > 23 or minutes > 59:
        raise ValueError(BAD_START)
    return hours * 60 + minutes


def _text(minutes):
    minutes = minutes % (24 * 60)
    return "{:02d}:{:02d}".format(minutes // 60, minutes % 60)


def plan(start="22:00", budget=BUDGET_MINUTES):
    """The night's phases, in order, with when each one starts and ends."""
    counted = _budget(budget)
    clock = _clock(start)
    phases = []
    for name, minutes, checks in PHASES:
        phases.append({"name": name, "minutes": minutes, "checks": checks,
                       "start": _text(clock), "end": _text(clock + minutes)})
        clock += minutes
    fits = counted >= total_minutes()
    return {"budget": counted, "total": total_minutes(), "fits": fits,
            "shortfall": 0 if fits else total_minutes() - counted, "phases": phases}


def require_plan(start="22:00", budget=BUDGET_MINUTES):
    """The plan, or a refusal naming how short the budget is."""
    answer = plan(start, budget)
    if not answer["fits"]:
        raise ValueError(SHORT.format(answer["shortfall"]))
    return answer


def coverage(done):
    """What a finished night covered, and what it did not."""
    if not isinstance(done, (list, tuple)):
        raise ValueError("المنجز لازم يكون قائمة أسماء مراحل.")
    names = [name for name, _, _ in PHASES]
    for name in done:
        if name not in names:
            raise ValueError(UNKNOWN_PHASE.format(name))
    finished = [name for name in names if name in done]
    remaining = [name for name in names if name not in done]
    minutes = sum(minutes for name, minutes, _ in PHASES if name in done)
    return {"done": finished, "remaining": remaining, "minutes": minutes,
            "percent": round(100.0 * minutes / total_minutes(), 1)}
