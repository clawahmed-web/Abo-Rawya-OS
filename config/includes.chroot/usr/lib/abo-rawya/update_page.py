"""The update page: the six steps, where each one stands, and why it stopped.

`update_transaction` decides whether an update may start, `self_update_gate` whether the
owner's word names the version, and `update_run` carries it out. This module is the page's
answer as data - the steps with their state, the verdict, and the reason in the words of
the module that said no - so the drawing has nothing to decide and a test can compare the
two.

Three rules:

* One decision, one owner. Nothing here re-decides anything: the plan, the word and the
  run all come from the modules that own them, and a refusal keeps the module's own
  sentence instead of becoming "failed".
* A step that has not run yet says so. The page never shows a step as done because the
  next one is running.
* The run reports itself through `update_run`'s own step callback, so the page shows what
  the executor did, not what the page expected.
"""
import self_update_gate
import update_run
import update_transaction

WAITING = "waiting"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
REFUSED = "refused"
SKIPPED = "skipped"

STEP_PHASES = ("snapshot", "staging", "digests", "swap", "post_check", "rollback")

BAD_REQUEST = "صفحة التحديث محتاجة طلب."
NO_PLAN = "مفيش خطة تحديث، فمفيش حاجة تتعرض."
NO_WORD = "من غير كلمة بتسمّي النسخة مفيش تنفيذ."
REFUSED_BY = "مرفوض من {}: {}"
READY = "التحديث من {} لـ{} جاهز، ومستني كلمتك اللي بتسمّي النسخة."
STOPPED_HERE = "الخطة اتوقفت عند الخطوة دي."
NEEDS_WORD = "الخطة جاهزة، وناقص كلمة المالك اللي بتسمّي النسخة {}."


def _steps(target):
    texts = update_transaction.steps(target)
    return [{"index": index + 1, "phase": phase, "text": texts[index],
             "state": WAITING, "note": ""}
            for index, phase in enumerate(STEP_PHASES)]


def screen(request):
    """The page as data: the steps waiting, and the verdict with the module's own reason."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    target = str(request.get("target") or "").strip()
    current = str(request.get("current") or "").strip()
    planned = update_transaction.plan(current, target, request.get("manifest"),
                                      request.get("snapshot"), request.get("free_mb"),
                                      request.get("needed_mb"), bool(request.get("running")))
    steps = _steps(target or current)
    if not planned.get("allowed"):
        # The reason is in the line above the steps; the step says where it stopped,
        # because the same sentence twice on one short screen reads as a stutter.
        steps[0]["state"] = REFUSED
        steps[0]["note"] = STOPPED_HERE
        return {"may_run": False,
                "blocked_by": "update_transaction",
                "line": REFUSED_BY.format("update_transaction", planned.get("reason") or ""),
                "verdict": planned,
                "word": None,
                "steps": steps,
                "from": current,
                "to": target}

    word = self_update_gate.gate({"version": target,
                                  "owner_word": request.get("owner_word"),
                                  "current": current})
    steps[0]["state"] = DONE
    steps[0]["note"] = "اللقطة متحققة."
    if not word.get("allowed"):
        return {"may_run": False,
                "blocked_by": "self_update_gate",
                "line": REFUSED_BY.format("self_update_gate", word.get("line") or ""),
                "verdict": planned,
                "word": word,
                "steps": steps,
                "from": current,
                "to": target}
    return {"may_run": True,
            "blocked_by": None,
            "line": READY.format(current, target),
            "verdict": planned,
            "word": word,
            "steps": steps,
            "from": current,
            "to": target}


def run(request, on_step=None):
    """Carry the update out through `update_run`, with the page's steps following it."""
    page = screen(request)
    if not page["may_run"]:
        # Nothing runs without the plan and the word: the refusal keeps its own reason.
        return dict(page, state=REFUSED, run=None, line=page["line"])

    seen = []

    def watch(step):
        seen.append(step)
        for entry in page["steps"]:
            if entry["phase"] == step["phase"]:
                entry["state"] = step["state"]
                entry["note"] = step.get("note") or ""
        if on_step is not None:
            on_step(step, page["steps"])

    answer = update_run.run({"allowed": True, "from": page["from"], "version": page["to"]},
                            request.get("package") or {}, request.get("root"),
                            request.get("snapshot"), request.get("manifest"),
                            post_check=request.get("post_check"),
                            config_home=request.get("config_home"),
                            now=request.get("now"), on_step=watch)
    if answer["state"] == update_run.DONE:
        # Nothing had to go back, and the page says that instead of leaving the step
        # looking like it is still coming.
        for entry in page["steps"]:
            if entry["phase"] == "rollback":
                entry["state"] = SKIPPED
                entry["note"] = "مش محتاج — التحديث خلص."
    return dict(page, state=answer["state"], run=answer, steps=page["steps"],
                line=answer.get("line") or page["line"], seen=seen)


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or not answer.get("line"):
        raise ValueError("نتيجة صفحة التحديث مش معروفة.")
    return answer["line"]
