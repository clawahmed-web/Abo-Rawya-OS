"""Accounts the system knows about, and the password it never holds.

The system remembers that an account exists: which service, what label, and the
user name. It does not remember the password, and there is nowhere here to put
one — a password offered to this module is refused with a message saying where a
password belongs.

What it records instead is that the owner signed in himself. That fact is enough
to show the account as connected, and it is the only thing the system can honestly
claim without holding a credential.
"""
SECRET_KEYS = ("password", "passphrase", "pin", "secret", "token", "cvv")
MAX_ACCOUNTS = 50
REFUSAL = "البرنامج مابيخزّنش كلمات مرور. كلمة السر بتتكتب في مكانها، وإحنا بنسجّل إنك دخلت بنفسك."


def _text(value, what, limit=120):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


def _no_secrets(record):
    if not isinstance(record, dict):
        raise ValueError("an account is a mapping")
    for key in record:
        if str(key).lower() in SECRET_KEYS:
            raise ValueError(REFUSAL)
    return record


def _now():
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Accounts(object):
    """The accounts that exist, who they belong to, and whether he signed in."""

    def __init__(self, records=None):
        self.records = []
        for record in records or []:
            self.add(record.get("service"), record.get("label"), record.get("username"),
                     signed_in=record.get("signed_in", False),
                     last_sign_in=record.get("last_sign_in", ""))

    def add(self, service, label, username, signed_in=False, last_sign_in="", **extra):
        """Keep one account, without any credential in it."""
        if extra:
            for key in extra:
                if str(key).lower() in SECRET_KEYS:
                    raise ValueError(REFUSAL)
            raise ValueError("an account carries a service, a label and a user name only")
        if not isinstance(signed_in, bool):
            raise ValueError("signed in is on, or it is off")
        record = {"service": _text(service, "a service", 60),
                  "label": _text(label, "a label", 60),
                  "username": _text(username, "a user name", 120),
                  "signed_in": signed_in,
                  "last_sign_in": _text(last_sign_in, "a date", 30) if last_sign_in else "",
                  "password_stored": False}
        _no_secrets(record)
        if len(self.records) >= MAX_ACCOUNTS:
            raise ValueError("the list is full at {} accounts".format(MAX_ACCOUNTS))
        for kept in self.records:
            if kept["service"] == record["service"] and kept["username"] == record["username"]:
                raise ValueError("الحساب ده متسجّل خلاص للخدمة دي.")
        self.records.append(record)
        return dict(record)

    def find(self, service, username):
        for record in self.records:
            if record["service"] == service and record["username"] == username:
                return dict(record)
        raise KeyError(username)

    def signed_in(self, service, username, when=None):
        """Record that the owner signed in himself, and when."""
        for record in self.records:
            if record["service"] == service and record["username"] == username:
                record["signed_in"] = True
                record["last_sign_in"] = when or _now()
                return dict(record)
        raise KeyError(username)

    def signed_out(self, service, username):
        """Record that the account is no longer signed in."""
        for record in self.records:
            if record["service"] == service and record["username"] == username:
                record["signed_in"] = False
                return True
        return False

    def remove(self, service, username):
        before = len(self.records)
        self.records = [record for record in self.records
                        if not (record["service"] == service and record["username"] == username)]
        return len(self.records) < before

    def for_service(self, service):
        """Every account kept for one service."""
        wanted = _text(service, "a service", 60)
        return [dict(record) for record in self.records if record["service"] == wanted]

    def report(self):
        """What the panel shows: how many, for which services, and no password anywhere."""
        services = {}
        for record in self.records:
            services[record["service"]] = services.get(record["service"], 0) + 1
        return {"total": len(self.records), "services": services,
                "signed_in": len([record for record in self.records if record["signed_in"]]),
                "password_stored": False, "limit": MAX_ACCOUNTS}
