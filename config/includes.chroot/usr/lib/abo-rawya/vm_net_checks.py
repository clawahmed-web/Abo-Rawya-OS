"""The active checks inside a Windows guest, and what each failure means.

Reading the guest's interfaces says what the machine thinks it has. It does not
say whether a name resolves, whether the gateway answers, or whether a TLS
handshake completes. Those are the three checks the owner's rule asks for, and
this module plans them and reads their results — it runs nothing itself.

Four rules hold:

* The checks are ordered from the nearest to the furthest: gateway, then name
  resolution, then TLS. A failure early makes the later answers meaningless, and
  the plan says so instead of pretending they passed.
* A check that was not run is not a pass. It comes back as unknown and the
  diagnosis says which check is missing.
* Each failure has its own meaning: the gateway not answering is a network
  problem, a name that does not resolve with a working gateway is a resolver
  problem, and a handshake that fails after both worked is usually a clock or a
  certificate problem.
* Nothing here opens a socket, runs a command or changes a setting.
"""
GATEWAY = "gateway"
DNS = "dns"
TLS = "tls"
CHECKS = (GATEWAY, DNS, TLS)

OK = "ok"
FAILED = "failed"
UNKNOWN = "unknown"
RESULTS = (OK, FAILED, UNKNOWN)

BAD_PLAN = "خطة الفحص محتاجة عنوان بوابة واسم للاختبار."
BAD_RESULTS = "نتايج الفحص لازم تكون mapping."
BAD_RESULT = "نتيجة كل فحص لازم تكون ok أو failed أو unknown."

NO_GATEWAY = "البوابة مش بترد، فالمشكلة في الشبكة نفسها."
NO_DNS = "البوابة بترد والاسم مش بيتحل، فالمشكلة في الـDNS."
NO_TLS = "الاسم بيتحل والـTLS بيفشل، فغالبًا الساعة أو الشهادة."
ALL_OK = "التلات فحوص عدّوا."
MISSING = "فيه فحص ماتعملش: {}."

TIMEOUT_S = 5


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def plan(gateway, name):
    """The three checks in order, with the command each one runs."""
    gateway = _text(gateway, BAD_PLAN)
    name = _text(name, BAD_PLAN)
    return {
        "checks": [
            {"check": GATEWAY, "command": ["ping", "-n", "2", gateway],
             "expect": "رد من البوابة", "timeout_s": TIMEOUT_S},
            {"check": DNS, "command": ["nslookup", name],
             "expect": "اسم بيتحل لعنوان", "timeout_s": TIMEOUT_S},
            {"check": TLS, "command": ["curl", "-sS", "-o", "NUL", "--max-time",
                                       str(TIMEOUT_S), "https://" + name],
             "expect": "اتصال TLS كامل", "timeout_s": TIMEOUT_S},
        ],
        "order": list(CHECKS),
        "line": "خطة الفحص: البوابة، وبعدين الاسم، وبعدين TLS.",
    }


def _results(values):
    if not isinstance(values, dict):
        raise ValueError(BAD_RESULTS)
    clean = {}
    for check in CHECKS:
        if check not in values:
            continue
        value = values[check]
        if value not in RESULTS:
            raise ValueError(BAD_RESULT)
        clean[check] = value
    return clean


def judge(values):
    """What the results mean, and which check decides the answer."""
    clean = _results(values)
    missing = [check for check in CHECKS if check not in clean]
    gateway = clean.get(GATEWAY, UNKNOWN)
    dns = clean.get(DNS, UNKNOWN)
    tls = clean.get(TLS, UNKNOWN)

    if gateway == FAILED:
        return _answer(FAILED, GATEWAY, NO_GATEWAY, missing)
    if gateway == UNKNOWN:
        return _answer(UNKNOWN, GATEWAY, MISSING.format(GATEWAY), missing)
    if dns == FAILED:
        return _answer(FAILED, DNS, NO_DNS, missing)
    if dns == UNKNOWN:
        return _answer(UNKNOWN, DNS, MISSING.format(DNS), missing)
    if tls == FAILED:
        return _answer(FAILED, TLS, NO_TLS, missing)
    if tls == UNKNOWN:
        return _answer(UNKNOWN, TLS, MISSING.format(TLS), missing)
    return _answer(OK, "", ALL_OK, missing)


def _answer(state, decided_by, reason, missing):
    return {"state": state, "decided_by": decided_by, "reason": reason,
            "missing": missing, "line": describe(state, reason)}


def describe(state, reason):
    """One Arabic line for the panel."""
    if state not in RESULTS:
        raise ValueError("الحالة مش معروفة.")
    return reason
