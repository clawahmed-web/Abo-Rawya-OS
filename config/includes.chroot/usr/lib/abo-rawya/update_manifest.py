"""A signed list of what an update brings, and whether it is really signed for it.

An update that arrives as a pile of files cannot be checked after the fact. So the
package carries a manifest: the version, the channel, every file with its size and
its sha256, and a signature over the manifest itself. This module decides whether
that manifest may be trusted before a single file is written.

Five rules hold:

* The signed bytes are the canonical ones. The manifest is turned into one exact
  text — sorted keys, no spaces, UTF-8 — and the signature has to cover that exact
  digest, so reordering a key cannot slip past.
* A short key id is not a key. The signer has to be a full forty-character
  fingerprint that appears in the trusted list the caller supplied.
* The origin is a release host over https. A manifest fetched from anywhere else is
  refused, whatever it says about itself.
* Every file carries its size and digest. A file without them is not listed.
* Nothing here downloads, writes or verifies a signature cryptographically: the
  caller brings the verdict from gpg, and this module checks it covers this manifest.
"""
import hashlib
import json
import re

CHANNELS = ("stable", "beta", "experimental")
RELEASE_HOSTS = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")

SHA256 = re.compile(r"^[0-9a-f]{64}$")
FINGERPRINT = re.compile(r"^[0-9a-f]{40}$")
VERSION = re.compile(r"^[0-9]+(\.[0-9]+)*$")
URL = re.compile(r"^https://([^/\s:]+)(:\d+)?(/|$)", re.IGNORECASE)

OK = "ok"
REFUSED = "refused"

NO_ORIGIN = "مصدر المانيفست مش https على هوست إصدارات معروف."
NO_VERSION = "المانيفست من غير رقم نسخة صالح."
BAD_CHANNEL = "القناة مش stable ولا beta ولا experimental."
NO_FILES = "المانيفست من غير ملفات."
BAD_FILE = "كل ملف محتاج مسار وحجم وبصمة sha256."
NO_SIGNATURE = "المانيفست مش موقّع."
SHORT_KEY = "البصمة لازم تكون ٤٠ حرف كاملة، مش معرّف قصير."
UNKNOWN_KEY = "المفتاح مش من المفاتيح الموثوقة."
BAD_STATE = "حالة التوقيع لازم تكون good أو bad."
NOT_THIS_MANIFEST = "التوقيع مش على المانيفست ده."
BAD_ACTUAL = "البصمات المحسوبة لازم تكون خريطة مسار لبصمة."


def _origin(value):
    if not isinstance(value, str):
        raise ValueError(NO_ORIGIN)
    found = URL.match(value.strip())
    if not found:
        raise ValueError(NO_ORIGIN)
    host = found.group(1).lower()
    if not any(host == allowed or host.endswith("." + allowed) for allowed in RELEASE_HOSTS):
        raise ValueError(NO_ORIGIN)
    return value.strip()


def _version(value):
    if not isinstance(value, str) or not VERSION.match(value.strip()):
        raise ValueError(NO_VERSION)
    return value.strip()


def _channel(value):
    if value not in CHANNELS:
        raise ValueError(BAD_CHANNEL)
    return value


def _files(value):
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError(NO_FILES)
    clean = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError(BAD_FILE)
        path = item.get("path")
        digest = item.get("sha256")
        size = item.get("bytes")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(BAD_FILE)
        if not isinstance(digest, str) or not SHA256.match(digest.strip().lower()):
            raise ValueError(BAD_FILE)
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            raise ValueError(BAD_FILE)
        clean.append({"path": path.strip(), "sha256": digest.strip().lower(), "bytes": size})
    return clean


def _signature(value):
    if not isinstance(value, dict):
        raise ValueError(NO_SIGNATURE)
    fingerprint = value.get("fingerprint")
    if not isinstance(fingerprint, str) or not fingerprint.strip():
        raise ValueError(NO_SIGNATURE)
    key = fingerprint.strip().lower().replace(" ", "")
    if len(key) < 40:
        raise ValueError(SHORT_KEY)
    if not FINGERPRINT.match(key):
        raise ValueError(SHORT_KEY)
    state = value.get("state")
    if state not in ("good", "bad"):
        raise ValueError(BAD_STATE)
    return {"fingerprint": key, "state": state, "over": value.get("over")}


def canonical(manifest):
    """The exact text a signature covers: sorted keys, no spaces, UTF-8."""
    if not isinstance(manifest, dict):
        raise ValueError("المانيفست لازم يبقى تفاصيل.")
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(manifest):
    """The sha256 of the canonical text."""
    return hashlib.sha256(canonical(manifest).encode("utf-8")).hexdigest()


def checksum_lines(manifest):
    """The manifest as SHA256SUMS-style lines, one per file."""
    files = _files(manifest.get("files") if isinstance(manifest, dict) else None)
    return ["{}  {}".format(item["sha256"], item["path"]) for item in files]


def verify(manifest, origin, signature, trusted, actual=None):
    """Whether this manifest may be trusted, and why not when it may not."""
    if not isinstance(manifest, dict):
        raise ValueError("المانيفست لازم يبقى تفاصيل.")
    where = _origin(origin)
    version = _version(manifest.get("version"))
    channel = _channel(manifest.get("channel"))
    files = _files(manifest.get("files"))
    sign = _signature(signature)
    if not isinstance(trusted, (list, tuple)) or not trusted:
        raise ValueError(UNKNOWN_KEY)
    pins = [str(item).strip().lower().replace(" ", "") for item in trusted]
    if sign["fingerprint"] not in pins:
        return {"ok": False, "state": REFUSED, "reason": UNKNOWN_KEY}
    if sign["state"] != "good":
        return {"ok": False, "state": REFUSED, "reason": BAD_STATE}
    here = digest(manifest)
    if sign["over"] != here:
        return {"ok": False, "state": REFUSED, "reason": NOT_THIS_MANIFEST}
    if actual is not None:
        if not isinstance(actual, dict):
            raise ValueError(BAD_ACTUAL)
        for item in files:
            got = actual.get(item["path"])
            if not isinstance(got, str) or got.strip().lower() != item["sha256"]:
                return {"ok": False, "state": REFUSED, "reason": "الملف {} مش مطابق لبصمته.".format(item["path"])}
    return {"ok": True, "state": OK, "reason": "المانيفست متحقق.", "version": version,
            "channel": channel, "files": len(files), "digest": here,
            "signer": sign["fingerprint"], "origin": where}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in (OK, REFUSED):
        raise ValueError("الإجابة مش معروفة.")
    return answer["reason"]
