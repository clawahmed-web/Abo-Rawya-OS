"""What it takes to run a plugin, worked out before anything runs.

The contract is written down in `docs/PLUGIN_API.md` and the permissions are
answered by `plugin_sandbox`. What was missing is the step between them: a
plugin that passes the contract, still has to be installed, switched on, and
hold every permission it declared before it starts. This module answers that in
order, and it answers it as a plan — it loads no code, starts nothing and opens
nothing.

Four rules hold:

* The manifest is checked against the contract first: a bad id, a permission
  that is not on the fixed list, or a state that is neither installed nor
  available means the plugin is refused by name.
* Being installed is not being on. A plugin that is switched off is refused
  with its own reason, and one that was never installed with another.
* Every declared permission must be granted. One missing permission keeps the
  plugin stopped and the answer names which one.
* Every step that touches anything carries the gate it must pass first, so the
  caller never runs a step on a guess.
"""
import re

PERMISSIONS = ("files.read", "files.write", "network", "clipboard",
               "camera", "microphone", "notifications")
STATES = ("installed", "available")

OK = "ok"
REFUSED = "refused"

BAD_MANIFEST = "الإضافة محتاجة مانيفست."
BAD_ID = "معرّف الإضافة لازم حروف صغيرة وأرقام وشرطات، من غير مسافات."
BAD_NAME = "الإضافة محتاجة اسم للعرض."
BAD_VERSION = "الإضافة محتاجة رقم إصدار كنص."
BAD_SOURCE = "الإضافة محتاجة مصدر https."
BAD_PERMISSIONS = "صلاحيات الإضافة لازم تكون قائمة من القائمة الثابتة."
BAD_STATE = "حالة الإضافة installed أو available."
BAD_GRANTED = "الصلاحيات الممنوحة لازم تكون قائمة من القائمة الثابتة."

NOT_INSTALLED = "الإضافة مش متثبتة، فمفيش تشغيل."
NOT_ENABLED = "الإضافة مقفولة، فمفيش تشغيل لحد ما تفتح."
MISSING = "الإضافة ناقصة صلاحية: {}."

_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def _permissions(value, what):
    if not isinstance(value, (list, tuple)):
        raise ValueError(what)
    cleaned = []
    for item in value:
        if item not in PERMISSIONS:
            raise ValueError(what)
        if item not in cleaned:
            cleaned.append(item)
    return cleaned


def validate(manifest):
    """The manifest against the contract, with the first thing wrong named."""
    if not isinstance(manifest, dict):
        raise ValueError(BAD_MANIFEST)
    plugin_id = _text(manifest.get("id"), BAD_ID)
    if not _ID.fullmatch(plugin_id):
        raise ValueError(BAD_ID)
    name = _text(manifest.get("name"), BAD_NAME)
    version = _text(manifest.get("version"), BAD_VERSION)
    source = _text(manifest.get("source"), BAD_SOURCE)
    if not source.startswith("https://"):
        raise ValueError(BAD_SOURCE)
    permissions = _permissions(manifest.get("permissions") or [], BAD_PERMISSIONS)
    state = manifest.get("state")
    if state not in STATES:
        raise ValueError(BAD_STATE)
    return {"id": plugin_id, "name": name, "version": version,
            "source": source, "permissions": permissions, "state": state}


def plan(manifest, granted=(), enabled=True):
    """Whether this plugin runs, and the steps in order if it does."""
    clean = validate(manifest)
    allowed = _permissions(list(granted), BAD_GRANTED)
    missing = [name for name in clean["permissions"] if name not in allowed]

    if clean["state"] != "installed":
        return _answer(clean, missing, NOT_INSTALLED)
    if not isinstance(enabled, bool):
        raise ValueError("الإضافة يا شغالة يا مقفولة.")
    if not enabled:
        return _answer(clean, missing, NOT_ENABLED)
    if missing:
        return _answer(clean, missing, MISSING.format("، ".join(missing)))
    return _answer(clean, [], "")


def _answer(clean, missing, reason):
    runs = not reason
    steps = []
    if runs:
        steps = [
            {"step": "load", "gate": "المانيفست لازم يعدّي العقد.", "needs": []},
            {"step": "start", "gate": "الصندوق لازم يوافق على كل صلاحية معلنة.",
             "needs": list(clean["permissions"])},
            {"step": "serve", "gate": "كل طلب وقت التشغيل بيروح للصندوق.",
             "needs": list(clean["permissions"])},
            {"step": "stop", "gate": "الوقفة مابتطلبش صلاحية.", "needs": []},
        ]
    return {
        "state": OK if runs else REFUSED,
        "run": runs,
        "id": clean["id"],
        "permissions": list(clean["permissions"]),
        "missing": missing,
        "steps": steps,
        "reason": reason,
        "line": describe(runs, missing, reason),
    }


def describe(runs, missing, reason):
    """One Arabic line for the panel."""
    if runs:
        return "الإضافة جاهزة للتشغيل."
    line = reason or "الإضافة مش هتشتغل."
    if missing and "ناقصة" not in line:
        line += " ناقص: {}.".format("، ".join(missing))
    return line
