"""Talking to the AI gateway that runs on the owner's own Cloudflare account.

The gateway is one small Worker with an AI binding. This module is the client: it
sends one question, reads one answer, and counts what it spent against the free
daily allowance so the engine stops politely instead of running up a bill.

Four rules:

* No key, no request. The key goes in a header, is never put in a message or a
  report, and a refusal is reported as a refusal, not retried in a loop.
* The free allowance is a hard stop. The engine stops when the day's neurons are
  gone and says so; it does not try again and it does not spend anything.
* A model that has been withdrawn is reported as withdrawn. Cloudflare retires
  models, so "deprecated" is a fact to pass on, not a reason to guess another one.
* Nothing here opens a connection. The caller passes the one function that does, so
  the tests answer with canned responses and no network is touched.
* Pacing is somebody else's answer. The caller may hand in a gate that says whether
  a call may go now and a recorder that writes down what a call cost; this module
  asks the gate before it sends and tells the recorder after, and it owns neither.
"""
DAILY_NEURONS = 10000
NO_KEY = "الجيت واي رفض المفتاح، فمفيش طلب اتبعت."
NO_BUDGET = "خلصت حصة الـneurons المجانية بتاعت النهاردة، فمفيش طلب جديد النهاردة."
DEPRECATED = "الموديل ده اتشال من كلاودفلير، ومحتاج موديل تاني من الكتالوج."
UNREACHABLE = "مش قادر أوصل للجيت واي، فمفيش حاجة اتبعتت."
TOO_FAST = "الجيت واي قال استنى شوية: في طلبات كتير في الدقيقة، ومفيش طلب اتبعت."


def _messages(value):
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError("messages are a non-empty list")
    cleaned = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("a message is a mapping")
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant", "system"):
            raise ValueError("a message role is user, assistant or system")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("a message has text")
        cleaned.append({"role": role, "content": content})
    return cleaned


class Gateway(object):
    """One gateway, one day's allowance, one question at a time."""

    def __init__(self, url, key, post, limit=DAILY_NEURONS, gate=None, record=None):
        if not isinstance(url, str) or not url.strip().startswith("https://"):
            raise ValueError("the gateway is an https address")
        if not isinstance(key, str) or not key.strip():
            raise ValueError("the gateway needs its key")
        if not callable(post):
            raise ValueError("post is the function that makes the request")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            raise ValueError("the daily allowance is a whole number")
        if gate is not None and not callable(gate):
            raise ValueError("the gate is a function that answers whether a call may go")
        if record is not None and not callable(record):
            raise ValueError("the recorder is a function that keeps what a call cost")
        self.url = url.strip().rstrip("/")
        self.limit = limit
        self.used = 0.0
        self._key = key.strip()
        self._post = post
        self._gate = gate
        self._record = record

    def remaining(self):
        return max(0.0, self.limit - self.used)

    def spent(self, neurons):
        if isinstance(neurons, bool) or not isinstance(neurons, (int, float)) or neurons < 0:
            raise ValueError("a neuron count is a number from zero")
        self.used += float(neurons)
        return self.used

    def __repr__(self):
        return "Gateway(url={!r}, used={:.2f}, limit={})".format(self.url, self.used, self.limit)

    def ask(self, model, messages, kind="chat"):
        """One question, one answer, and what it cost."""
        if not isinstance(model, str) or not model.strip():
            raise ValueError("a model is text")
        clean = _messages(messages)
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("a call is chat or a benchmark")
        kind = kind.strip()
        if self.remaining() <= 0:
            return {"ok": False, "reason": NO_BUDGET, "spent": self.used}
        if self._gate is not None:
            verdict = self._gate(kind)
            if not isinstance(verdict, dict):
                raise ValueError("the gate answers with a mapping")
            if not verdict.get("allowed"):
                return {"ok": False, "gated": True,
                        "reason": verdict.get("reason") or NO_BUDGET,
                        "wait_s": verdict.get("wait_s", 0),
                        "spent": self.used, "remaining": self.remaining()}
        headers = {"content-type": "application/json", "X-Gateway-Key": self._key}
        body = {"model": model.strip(), "messages": clean}
        try:
            status, answer = self._post(self.url + "/v1/chat", headers, body)
        except Exception:
            return {"ok": False, "reason": UNREACHABLE, "spent": self.used}
        if not isinstance(status, int):
            return {"ok": False, "reason": UNREACHABLE, "spent": self.used}
        if status == 401:
            return {"ok": False, "reason": NO_KEY, "spent": self.used}
        if status == 429:
            wait = answer.get("retry_after_s") if isinstance(answer, dict) else None
            return {"ok": False, "reason": TOO_FAST, "spent": self.used, "retry_after_s": wait}
        if not isinstance(answer, dict):
            answer = {}
        if status >= 400:
            problem = str(answer.get("error") or "")
            reason = DEPRECATED if "deprecated" in problem else "الجيت واي رد بخطأ {}.".format(status)
            return {"ok": False, "reason": reason, "spent": self.used, "detail": problem[:200]}
        usage = answer.get("usage") or {}
        neurons = usage.get("neurons", 0)
        if isinstance(neurons, bool) or not isinstance(neurons, (int, float)):
            neurons = 0
        self.spent(neurons)
        if self._record is not None:
            self._record(float(neurons), kind)
        return {
            "ok": True,
            "response": answer.get("response"),
            "model": answer.get("model") or model.strip(),
            "ms": answer.get("ms"),
            "neurons": float(neurons),
            "spent": self.used,
            "remaining": self.remaining(),
        }
