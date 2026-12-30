"""The one call the chat panel makes: compose, then ask the gateway.

`chat_message` already decides what goes and what does not. `engine_gateway`
already decides whether a call may go and what it cost. This module is the line
between them, so the panel has one function to call and one answer to show.

Three rules hold:

* What was refused never reaches the gateway. It comes back in the answer so
  the owner is told, but it is not in the message that is sent.
* A gateway that says no is passed on as it said it. The reason is not
  rewritten and the call is not retried.
* When nothing is left to send, the gateway is not called at all.
"""
import chat_message

NOTHING = "مفيش حاجة تتبعت، فالجيت واي ماتنداش."
BAD_GATEWAY = "الجيت واي محتاج آبجيكت فيه ask."


def _gateway(value):
    if value is None or not callable(getattr(value, "ask", None)):
        raise ValueError(BAD_GATEWAY)
    return value


def send(gateway, model, text=None, kind="chat", **parts):
    """Compose one message, send it if there is one, and report both halves."""
    engine = _gateway(gateway)
    built = chat_message.build(text, **parts)
    if not built["send"]:
        return {"ok": False, "sent": False, "reason": built["reason"],
                "refused": built["refused"], "line": NOTHING}
    answer = engine.ask(model, [built["message"]], kind=kind)
    if not isinstance(answer, dict):
        raise ValueError("الجيت واي بيرد بخريطة.")
    if not answer.get("ok"):
        return {"ok": False, "sent": False, "reason": answer.get("reason") or "",
                "refused": built["refused"], "neurons": 0,
                "line": describe(False, built["refused"], answer.get("reason"))}
    return {
        "ok": True,
        "sent": True,
        "text": answer.get("response"),
        "model": answer.get("model"),
        "neurons": answer.get("neurons", 0),
        "remaining": answer.get("remaining"),
        "refused": built["refused"],
        "line": describe(True, built["refused"], ""),
    }


def describe(sent, refused, reason=""):
    """One Arabic line for the panel."""
    if not sent:
        line = "الرسالة ماتبعتتش."
        if reason:
            line += " " + reason
        if refused:
            line += " و{} مرفوض.".format(len(refused))
        return line
    line = "الرسالة اتبعتت."
    if refused:
        line += " و{} حاجة مرفوضة ومش اتبعتت.".format(len(refused))
    return line
