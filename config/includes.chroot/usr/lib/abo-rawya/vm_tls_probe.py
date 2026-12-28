"""Judge a TLS handshake that a probe recorded inside the guest.

The owner's rule is that the guest's internet works the way a real machine's
does, and that the answer is written down instead of remembered. A probe inside
the guest records what happened: the host it reached, the protocol it agreed on,
and the certificate it was given. This module turns that record into a verdict
with reasons, and into a line that can be written to a report without leaking
addresses.

It never opens a connection: it reads the record it is given and says what it
means.
"""
import datetime

OK = "ok"
ATTENTION = "attention"
UNKNOWN = "unknown"
STATES = (OK, ATTENTION, UNKNOWN)
OBSOLETE_PROTOCOLS = ("SSLv2", "SSLv3", "TLSv1", "TLSv1.0", "TLSv1.1")
EXPIRY_WARNING_DAYS = 14
MAX_TEXT = 300


def _verdict(state, reasons, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    verdict = {"state": state, "reasons": list(reasons)}
    verdict.update(extra)
    return verdict


def _date(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be an ISO date".format(what))
    try:
        return datetime.date.fromisoformat(value.strip()[:10])
    except ValueError as exc:
        raise ValueError("{} is not an ISO date".format(what)) from exc


def judge_handshake(record, today=None):
    """Return a verdict for one recorded TLS handshake."""
    if not isinstance(record, dict):
        raise ValueError("the record must be a mapping")
    host = record.get("host")
    if not isinstance(host, str) or not host.strip() or len(host) > 253:
        return _verdict(UNKNOWN, ["the record has no host name"])
    moment = today or datetime.date.today()
    if not isinstance(moment, datetime.date):
        raise ValueError("today must be a date")
    error = record.get("error")
    if error:
        text = str(error)[:MAX_TEXT]
        return _verdict(ATTENTION, ["the handshake failed: {}".format(text)], host=host.strip())
    certificate = record.get("certificate")
    if not isinstance(certificate, dict):
        return _verdict(UNKNOWN, ["the record carries no certificate"], host=host.strip())
    reasons = []
    state = OK
    protocol = record.get("protocol")
    if not isinstance(protocol, str) or not protocol.strip():
        return _verdict(UNKNOWN, ["the record names no protocol"], host=host.strip())
    if protocol.strip() in OBSOLETE_PROTOCOLS:
        state = ATTENTION
        reasons.append("the handshake used {}, which is obsolete".format(protocol.strip()))
    if record.get("hostname_matches") is False:
        state = ATTENTION
        reasons.append("the certificate does not match {}".format(host.strip()))
    if record.get("hostname_matches") is None:
        return _verdict(UNKNOWN, ["the record does not say whether the name matched"],
                        host=host.strip())
    try:
        not_after = _date(certificate.get("not_after"), "the certificate expiry")
    except ValueError as exc:
        return _verdict(UNKNOWN, [str(exc)], host=host.strip())
    days_left = (not_after - moment).days
    if days_left < 0:
        state = ATTENTION
        reasons.append("the certificate expired {} day(s) ago".format(-days_left))
    elif days_left <= EXPIRY_WARNING_DAYS:
        state = ATTENTION
        reasons.append("the certificate expires in {} day(s)".format(days_left))
    if state == OK:
        reasons.append("{} on {}, certificate valid for {} more day(s)".format(
            host.strip(), protocol.strip(), days_left))
    return _verdict(state, reasons, host=host.strip(), protocol=protocol.strip(),
                    days_left=days_left)


def judge_probes(records, today=None):
    """Judge a set of recorded probes (gateway, name lookup, TLS) as one answer."""
    if not isinstance(records, (list, tuple)) or not records:
        return _verdict(UNKNOWN, ["no probe was recorded"], probes=[])
    verdicts = []
    for record in records:
        kind = record.get("kind") if isinstance(record, dict) else None
        if kind == "tls":
            verdict = judge_handshake(record, today)
        elif kind in ("gateway", "dns"):
            verdict = _judge_reachability(kind, record)
        else:
            verdict = _verdict(UNKNOWN, ["the probe kind is not recognised"])
        verdict["kind"] = kind
        verdicts.append(verdict)
    states = [item["state"] for item in verdicts]
    if ATTENTION in states:
        overall = ATTENTION
    elif UNKNOWN in states:
        overall = UNKNOWN
    else:
        overall = OK
    return _verdict(overall, ["{} probe(s) recorded".format(len(verdicts))], probes=verdicts)


def _judge_reachability(kind, record):
    if not isinstance(record, dict):
        return _verdict(UNKNOWN, ["the {} probe is not a record".format(kind)])
    ok = record.get("ok")
    if ok is True:
        return _verdict(OK, ["the {} check answered".format(kind)])
    if ok is False:
        detail = str(record.get("error") or "no answer")[:MAX_TEXT]
        return _verdict(ATTENTION, ["the {} check failed: {}".format(kind, detail)])
    return _verdict(UNKNOWN, ["the {} probe did not say whether it answered".format(kind)])


def report_lines(verdict):
    """Turn a verdict into lines that can be written down, with no addresses in them."""
    if not isinstance(verdict, dict) or verdict.get("state") not in STATES:
        raise ValueError("verdict must be a returned verdict")
    lines = ["state: {}".format(verdict["state"])]
    if verdict.get("host"):
        lines.append("host: {}".format(verdict["host"]))
    if verdict.get("protocol"):
        lines.append("protocol: {}".format(verdict["protocol"]))
    if isinstance(verdict.get("days_left"), int):
        lines.append("certificate days left: {}".format(verdict["days_left"]))
    for probe in verdict.get("probes") or ():
        lines.append("{}: {}".format(probe.get("kind"), probe.get("state")))
    for reason in verdict.get("reasons") or ():
        lines.append("reason: {}".format(reason))
    return lines
