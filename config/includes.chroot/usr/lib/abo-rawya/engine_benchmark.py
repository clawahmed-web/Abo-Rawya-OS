"""The hundred-task harness: how the engine's answers are scored.

The owner asked for a benchmark of a hundred tasks. This is the harness, not the
hundred: it takes a list of tasks, sends each one through the engine, checks the
answer against what the task asked for, and adds up what passed.

It sends nothing itself. The engine call is passed in, so the harness can be run
against a real engine, against the recorder in the tests, or against nothing at
all today, when there is no account yet and the engine cannot answer.

A task is a prompt and the checks its answer must pass:

    {"id": "q001", "prompt": "اكتب جملة واحدة عن القهوة",
     "checks": [{"kind": "contains", "value": "قهوة"}]}

The checks are deliberately small and readable: a phrase that must be there, a
phrase that must not, a longest length, and whether the answer is Arabic at all.
"""
EXPECTED_TASKS = 100
CHECK_KINDS = ("contains", "not_contains", "max_chars", "is_arabic")
MIN_CHECKS = 1
STOPPED = "not_run"

# Twenty worked tasks, one per kind of thing the owner asks for. The hundred is
# filled in with his own tasks; the harness refuses a list that is not a hundred.
SEED_TASKS = (
    {"id": "q001", "prompt": "اكتب جملة واحدة عن القهوة",
     "checks": [{"kind": "contains", "value": "قهوة"}]},
    {"id": "q002", "prompt": "قوللي اسم اليوم اللي بعده يوم الاتنين",
     "checks": [{"kind": "contains", "value": "الثلاث"}]},
    {"id": "q003", "prompt": "اكتب رقم ٧ بالأرقام",
     "checks": [{"kind": "contains", "value": "7"}]},
    {"id": "q004", "prompt": "اختصر الجملة دي في كلمتين: أنا رايح البيت دلوقتي",
     "checks": [{"kind": "max_chars", "value": 40}]},
    {"id": "q005", "prompt": "رد بالعربي: إزيك؟",
     "checks": [{"kind": "is_arabic", "value": True}]},
    {"id": "q006", "prompt": "اكتب جملة فيها كلمة «شمس»",
     "checks": [{"kind": "contains", "value": "شمس"}]},
    {"id": "q007", "prompt": "قوللي إيه عاصمة مصر",
     "checks": [{"kind": "contains", "value": "القاهرة"}]},
    {"id": "q008", "prompt": "اكتب تلات كلمات بس",
     "checks": [{"kind": "max_chars", "value": 60}]},
    {"id": "q009", "prompt": "اكتب جملة من غير كلمة «مش»",
     "checks": [{"kind": "not_contains", "value": "مش"}]},
    {"id": "q010", "prompt": "عرّف نفسك في سطر",
     "checks": [{"kind": "max_chars", "value": 200}]},
    {"id": "q011", "prompt": "اكتب إيه اللي بيعمله المترجم",
     "checks": [{"kind": "is_arabic", "value": True}]},
    {"id": "q012", "prompt": "اقترح فطار سريع",
     "checks": [{"kind": "is_arabic", "value": True}]},
    {"id": "q013", "prompt": "اكتب جملة فيها كلمة «كتاب»",
     "checks": [{"kind": "contains", "value": "كتاب"}]},
    {"id": "q014", "prompt": "قوللي إزاي أطفي الكمبيوتر بأمان",
     "checks": [{"kind": "is_arabic", "value": True}]},
    {"id": "q015", "prompt": "اكتب رقم ١٠+٥",
     "checks": [{"kind": "contains", "value": "15"}]},
    {"id": "q016", "prompt": "اكتب جملة واحدة عن البحر",
     "checks": [{"kind": "contains", "value": "بحر"}]},
    {"id": "q017", "prompt": "قوللي الفرق بين الملف والفولدر في جملة",
     "checks": [{"kind": "is_arabic", "value": True}]},
    {"id": "q018", "prompt": "اكتب تحية صباحية قصيرة",
     "checks": [{"kind": "max_chars", "value": 120}]},
    {"id": "q019", "prompt": "اكتب جملة من غير ما تقول «آسف»",
     "checks": [{"kind": "not_contains", "value": "آسف"}]},
    {"id": "q020", "prompt": "قوللي إيه أسرع طريقة أشوف بيها المساحة الفاضية",
     "checks": [{"kind": "is_arabic", "value": True}]},
)


def _text(value, what, limit=4000):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


def validate_task(task):
    """Check one task, and hand back the cleaned copy."""
    if not isinstance(task, dict):
        raise ValueError("a task is a mapping")
    checks = task.get("checks")
    if not isinstance(checks, list) or len(checks) < MIN_CHECKS:
        raise ValueError("a task carries at least one check")
    cleaned = []
    for check in checks:
        if not isinstance(check, dict):
            raise ValueError("a check is a mapping")
        kind = check.get("kind")
        if kind not in CHECK_KINDS:
            raise ValueError("a check kind is one of {}".format(", ".join(CHECK_KINDS)))
        value = check.get("value")
        if kind == "max_chars":
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError("a length is a whole number above nothing")
        elif kind == "is_arabic":
            if not isinstance(value, bool):
                raise ValueError("is_arabic is on, or it is off")
        else:
            value = _text(value, "a phrase", limit=200)
        cleaned.append({"kind": kind, "value": value})
    return {"id": _text(task.get("id"), "an id", limit=40),
            "prompt": _text(task.get("prompt"), "a prompt"), "checks": cleaned}


def validate_tasks(tasks, expected=EXPECTED_TASKS):
    """Check the whole list, including that it is the size it claims to be."""
    if not isinstance(tasks, list):
        raise ValueError("the tasks are a list")
    if isinstance(expected, bool) or not isinstance(expected, int) or expected < 1:
        raise ValueError("an expected count is a whole number above nothing")
    if len(tasks) != expected:
        raise ValueError("the harness runs {} tasks, and this list has {}".format(expected, len(tasks)))
    cleaned = [validate_task(task) for task in tasks]
    ids = [task["id"] for task in cleaned]
    if len(set(ids)) != len(ids):
        raise ValueError("every task has its own id")
    return cleaned


def is_arabic(text):
    """Whether the answer carries Arabic letters at all."""
    if not isinstance(text, str):
        return False
    for letter in text:
        if "\u0600" <= letter <= "\u06ff":
            return True
    return False


def check_one(check, answer):
    """Whether one check passed, and why not when it did not."""
    kind = check["kind"]
    value = check["value"]
    if kind == "contains":
        passed = value in answer
        reason = "" if passed else "the answer did not carry «{}»".format(value)
    elif kind == "not_contains":
        passed = value not in answer
        reason = "" if passed else "the answer carried «{}»".format(value)
    elif kind == "max_chars":
        passed = len(answer) <= value
        reason = "" if passed else "the answer ran to {} characters, and the limit is {}".format(
            len(answer), value)
    else:
        passed = is_arabic(answer) == value
        reason = "" if passed else "the answer was not what was asked about Arabic"
    return {"kind": kind, "passed": passed, "reason": reason}


def score(task, answer):
    """Every check of one task against one answer."""
    clean = validate_task(task)
    if not isinstance(answer, str):
        raise ValueError("an answer is text")
    results = [check_one(check, answer) for check in clean["checks"]]
    return {"id": clean["id"], "passed": all(item["passed"] for item in results),
            "checks": results}


def run(tasks, ask, budget=None, stop_after_failures=None):
    """Send each task through the engine and score what comes back.

    `ask` is the engine call: it takes a conversation and answers with a mapping
    that has `ok` and `text`, exactly as `engine_client.ask` does. When the
    engine stops, the rest of the tasks are marked as not run rather than failed:
    the harness reports what happened, it does not pretend.
    """
    if not callable(ask):
        raise ValueError("the engine call is a function")
    if stop_after_failures is not None:
        if isinstance(stop_after_failures, bool) or not isinstance(stop_after_failures, int) \
                or stop_after_failures < 1:
            raise ValueError("a failure limit is a whole number above nothing")
    clean = [validate_task(task) for task in tasks]
    results = []
    failures = 0
    stopped = ""
    for task in clean:
        if stopped:
            results.append({"id": task["id"], "status": STOPPED, "reason": stopped,
                            "passed": None, "spent": 0})
            continue
        answer = ask([{"role": "user", "content": task["prompt"]}])
        if not isinstance(answer, dict):
            raise ValueError("the engine call answers with a mapping")
        if not answer.get("ok"):
            stopped = str(answer.get("reason") or "engine_stopped")
            results.append({"id": task["id"], "status": STOPPED, "reason": stopped,
                            "passed": None, "spent": 0})
            continue
        scored = score(task, answer.get("text") or "")
        scored["status"] = "passed" if scored["passed"] else "failed"
        scored["spent"] = answer.get("spent") or 0
        results.append(scored)
        if not scored["passed"]:
            failures += 1
            if stop_after_failures is not None and failures >= stop_after_failures:
                stopped = "too_many_failures"
    return results


def summary(results):
    """What the run came to: passed, failed, not run, and what it cost."""
    if not isinstance(results, list):
        raise ValueError("the results are a list")
    passed = [item for item in results if item.get("status") == "passed"]
    failed = [item for item in results if item.get("status") == "failed"]
    skipped = [item for item in results if item.get("status") == STOPPED]
    spent = sum(item.get("spent") or 0 for item in results)
    ran = len(passed) + len(failed)
    return {"total": len(results), "passed": len(passed), "failed": len(failed),
            "not_run": len(skipped), "spent": spent,
            "pass_rate": (len(passed) / float(ran)) if ran else None,
            "stopped": str(skipped[0].get("reason") or "") if skipped else ""}


def readiness(tasks=SEED_TASKS):
    """How far the hundred is filled in, so nobody mistakes the seed for the whole."""
    if not isinstance(tasks, (list, tuple)):
        raise ValueError("the tasks are a list")
    written = len(tasks)
    return {"written": written, "expected": EXPECTED_TASKS,
            "missing": max(0, EXPECTED_TASKS - written),
            "ready": written == EXPECTED_TASKS}
