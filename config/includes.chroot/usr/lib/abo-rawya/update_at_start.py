"""An update that may not have finished, checked before the start asks anything.

A machine can lose power in the middle of an update, or the update can fail after the
files were swapped. The next start has to notice that before it asks the owner
anything else, because the answer changes what the rest of the start means.

`interrupted_update` owns the verdict: did the update finish, and which plan answers
it. `update_decision` holds the answer the owner already gave. This module is the one
place the login reads both, and it holds four rules:

* The check runs before any setup question, and a marker that needs the owner stops
  the questions until he answers. Nothing is asked on top of an unfinished update.
* A finished update is not a fault. The marker is stale, it is cleared, and the start
  goes on exactly as it would have gone. The same holds for an update the owner
  already said to continue on: his answer is acted on, not asked again.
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
import update_decision

VERSION_ENV = "ABO_RAWYA_VERSION"

CONTINUE = "continue"
ASK = "ask"

NEEDS_OWNER = "محتاج قرار المالك"
NO_VERSION = "نسخة البرنامج الشغالة مش مكتوبة، فمش هخمّن إن التحديث خلص."
CHECK_FAILED = "التحقق من التحديث اللي كان شغال ماقدرش يتم؛ محتاج قرار المالك."
MARKER_STUCK = "التحديث خلص والسجل فضل، والسجل مابقاش يتشال؛ الدخول بيكمل."
DECIDED_CONTINUE = "قرارك كان الإكمال بالنسخة اللي على الجهاز، فالسجل اتشال والدخول بيكمل."

MEANING_CONTINUE = "الإكمال بالنسخة اللي على الجهاز: السجل بيتشال، والدخول بيكمل على النسخة دي."
MEANING_ROLLBACK = ("الرجوع للنسخة القديمة: مش من هنا — محتاج مسار التحديث، "
                    "والمسار ده لسه مش مربوط.")
INTERRUPTED_MEANINGS = (MEANING_CONTINUE, MEANING_ROLLBACK)
UNKNOWN_MEANINGS = ("مراجعة التحديث: مفيش قرار بيتاخد من هنا لحد ما مسار التحديث يتوصّل.",)


def running_version(environ=None):
    """The version running now, as the login session wrote it down, or None."""
    env = os.environ if environ is None else environ
    value = env.get(VERSION_ENV)
    text = value.strip() if isinstance(value, str) else ""
    return text or None


def _result(action, state, line, answer=None, cleared=False, meanings=(), marker=None):
    return {"action": action,
            "state": state,
            "line": line,
            "meanings": tuple(meanings),
            "cleared": bool(cleared),
            "answer": answer,
            "marker": marker}


def _ask(state, line, answer=None, meanings=UNKNOWN_MEANINGS, marker=None):
    return _result(ASK, state, line, answer=answer, meanings=meanings, marker=marker)


def _check(running=None, config_home=None, actual_snapshot=None, environ=None):
    """What the start should do about an update that may not have finished.

    `running` is the version on the machine now; when it is not given it is read from
    the login session. `actual_snapshot` is the snapshot's contents as they really
    are, for `snapshot_verify`, so a rollback is only offered on a snapshot that
    matches. The answer is data: `action` is "continue" (the start may go on) or
    "ask" (the owner decides first), and `marker` is what his answer would be about.
    """
    if running is None:
        running = running_version(environ)
    try:
        marker = interrupted_update.read(config_home)
        if marker is not None:
            decided = update_decision.read(config_home)
            if update_decision.matches(decided, marker):
                # The owner already answered this exact update: act on it instead of
                # asking him the same question at every login.
                interrupted_update.clear(config_home)
                update_decision.clear(config_home)
                return _result(CONTINUE, interrupted_update.FINISHED, DECIDED_CONTINUE,
                               cleared=True, marker=marker)
        if marker is not None and not running:
            # A marker with no version to compare against is not "finished" and not
            # "interrupted": it is a question nobody can answer for the owner.
            return _ask(interrupted_update.UNKNOWN, NO_VERSION, marker=marker)
        answer = interrupted_update.verdict(marker, running, actual_snapshot)
    except Exception as error:
        # A broken check must not cost the owner his login.
        failed = _ask(interrupted_update.UNKNOWN, CHECK_FAILED)
        failed["reason"] = str(error)
        return failed

    state = answer.get("state")
    if state == interrupted_update.QUIET:
        return _result(CONTINUE, state, answer.get("line") or "", answer=answer, marker=marker)
    if state == interrupted_update.FINISHED:
        # The update did finish; only the marker is stale. Clearing it is the whole
        # answer, and a marker that will not clear is not worth a login.
        try:
            cleared = interrupted_update.clear(config_home)
        except OSError:
            return _result(CONTINUE, state, MARKER_STUCK, answer=answer, marker=marker)
        return _result(CONTINUE, state, answer.get("line") or "", answer=answer,
                       cleared=cleared, marker=marker)
    # Interrupted and unknown both end with the owner. A snapshot that does not match
    # is asked about, never undone.
    meanings = INTERRUPTED_MEANINGS if state == interrupted_update.INTERRUPTED else UNKNOWN_MEANINGS
    return _ask(state or interrupted_update.UNKNOWN, answer.get("line") or NEEDS_OWNER,
                answer=answer, meanings=meanings, marker=marker)


def check(running=None, config_home=None, actual_snapshot=None, environ=None):
    """`_check`, with the file the owner's answer is written to named in the answer."""
    result = _check(running=running, config_home=config_home,
                    actual_snapshot=actual_snapshot, environ=environ)
    result["record_path"] = str(update_decision.path(config_home))
    return result


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or result.get("action") not in (CONTINUE, ASK):
        raise ValueError("نتيجة التحقق من التحديث مش معروفة.")
    return result.get("line") or ""
