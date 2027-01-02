"""An update that may not have finished, checked before the start asks anything.

A machine can lose power in the middle of an update, or the update can fail after the
files were swapped. The next start has to notice that before it asks the owner
anything else, because the answer changes what the rest of the start means.

`interrupted_update` owns the verdict: did the update finish, and which plan answers
it. This module is the one place the login reads that verdict, and it holds four
rules:

* The check runs before any setup question, and a marker that needs the owner stops
  the questions until he answers. Nothing is asked on top of an unfinished update.
* A finished update is not a fault. The marker is stale, it is cleared, and the start
  goes on exactly as it would have gone.
* Nothing is guessed. An unreadable marker, a version that matches neither side of
  the marker, a snapshot that does not match, and a running version nobody wrote
  down all come back as "needs the owner".
* Nothing here kills the login. A check that raises comes back as that same "needs
  the owner" answer, because a start that cannot check is not a start that may
  refuse to log in.

The running version is read from `ABO_RAWYA_VERSION`, which the image sets for the
login session. When it is not set the version is unknown, and unknown is answered by
asking, never by assuming the update finished.
"""
import os

import interrupted_update

VERSION_ENV = "ABO_RAWYA_VERSION"

CONTINUE = "continue"
ASK = "ask"

NEEDS_OWNER = "محتاج قرار المالك"
NO_VERSION = "نسخة البرنامج الشغالة مش مكتوبة، فمش هخمّن إن التحديث خلص."
CHECK_FAILED = "التحقق من التحديث اللي كان شغال ماقدرش يتم؛ محتاج قرار المالك."
MARKER_STUCK = "التحديث خلص والسجل فضل، والسجل مابقاش يتشال؛ الدخول بيكمل."

ROLLBACK_OR_CONTINUE = ("الرجوع للنسخة القديمة من اللقطة",
                        "الإكمال بالنسخة اللي على الجهاز")
REVIEW_THEN_CHOOSE = ("مراجعة التحديث واختيار: رجوع للقطة أو إكمال",)


def running_version(environ=None):
    """The version running now, as the login session wrote it down, or None."""
    env = os.environ if environ is None else environ
    value = env.get(VERSION_ENV)
    text = value.strip() if isinstance(value, str) else ""
    return text or None


def _result(action, state, line, answer=None, cleared=False, options=()):
    return {"action": action,
            "state": state,
            "line": line,
            "options": tuple(options),
            "cleared": bool(cleared),
            "answer": answer}


def _ask(state, line, answer=None, options=REVIEW_THEN_CHOOSE):
    return _result(ASK, state, line, answer=answer, options=options)


def check(running=None, config_home=None, actual_snapshot=None, environ=None):
    """What the start should do about an update that may not have finished.

    `running` is the version on the machine now; when it is not given it is read from
    the login session. `actual_snapshot` is the snapshot's contents as they really
    are, for `snapshot_verify`, so a rollback is only offered on a snapshot that
    matches. The answer is data: `action` is "continue" (the start may go on) or
    "ask" (the owner decides first).
    """
    if running is None:
        running = running_version(environ)
    try:
        marker = interrupted_update.read(config_home)
        if marker is not None and not running:
            # A marker with no version to compare against is not "finished" and not
            # "interrupted": it is a question nobody can answer for the owner.
            return _ask(interrupted_update.UNKNOWN, NO_VERSION, options=REVIEW_THEN_CHOOSE)
        answer = interrupted_update.verdict(marker, running, actual_snapshot)
    except Exception as error:
        # A broken check must not cost the owner his login.
        failed = _ask(interrupted_update.UNKNOWN, CHECK_FAILED)
        failed["reason"] = str(error)
        return failed

    state = answer.get("state")
    if state == interrupted_update.QUIET:
        return _result(CONTINUE, state, answer.get("line") or "", answer=answer)
    if state == interrupted_update.FINISHED:
        # The update did finish; only the marker is stale. Clearing it is the whole
        # answer, and a marker that will not clear is not worth a login.
        try:
            cleared = interrupted_update.clear(config_home)
        except OSError:
            return _result(CONTINUE, state, MARKER_STUCK, answer=answer)
        return _result(CONTINUE, state, answer.get("line") or "", answer=answer,
                       cleared=cleared)
    # Interrupted and unknown both end with the owner: the rollback is a write, and a
    # write is his word. A snapshot that does not match is asked about, never undone.
    options = ROLLBACK_OR_CONTINUE if state == interrupted_update.INTERRUPTED else REVIEW_THEN_CHOOSE
    return _ask(state or interrupted_update.UNKNOWN, answer.get("line") or NEEDS_OWNER,
                answer=answer, options=options)


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or result.get("action") not in (CONTINUE, ASK):
        raise ValueError("نتيجة التحقق من التحديث مش معروفة.")
    return result.get("line") or ""
