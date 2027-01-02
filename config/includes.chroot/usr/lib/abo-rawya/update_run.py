"""Carrying out a planned update: the marker first, the files after, the way back kept.

`update_transaction` orders a safe update and refuses one that is not safe;
`self_update_plan` adds the owner's word; `interrupted_update` remembers an update that
stopped. This module is the one that actually moves files, and it holds five rules:

* Nothing moves without an allowed plan and a verified snapshot. A refusal here writes
  nothing at all - not a marker, not a file.
* Every staged file is checked against its manifest digest before the first file is
  replaced, so a package that is half right never touches the system.
* The marker is written before the first file moves, which is what lets the next start
  know an update was in progress. It is cleared only after the update is done.
* Nothing is deleted. The file being replaced is kept under `old/<stamp>/` before the new
  one takes its place, and that copy is also the way back.
* A post-check that fails puts the kept files back, and the marker stays: the next start
  reports the update and the owner decides. Nothing here decides for him.

Nothing in this module is called by a window yet: the entry point is
`scripts/apply_update.py`, which the owner runs on the machine, and it refuses to run
without a root, a plan and his word.
"""
import hashlib
import os
import time
from pathlib import Path

import interrupted_update
import update_transaction

DONE = "done"
STOPPED = "stopped"
REFUSED = "refused"

NO_PLAN = "التنفيذ محتاج خطة تحديث مسموحة."
NO_SNAPSHOT = "التنفيذ محتاج لقطة متحققة."
BAD_FILES = "الملفات لازم تكون خريطة مسار → محتوى."
BAD_MANIFEST = "المانيفست لازم يكون قايمة ملفات ببصماتها."
NO_ROOT = "التنفيذ محتاج مسار تركيب."
MISSING = "ملف في المانيفست مش موجود في الحزمة: {}"
EXTRA = "ملف في الحزمة مش في المانيفست: {}"
WRONG_DIGEST = "بصمة الملف مختلفة عن المانيفست: {}"
UNSAFE_PATH = "مسار الملف لازم يبقى جوه التركيب: {}"


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _relative(path):
    """A path that stays inside the root: no absolute paths, no `..`."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError(UNSAFE_PATH.format(path))
    text = path.strip().replace("\\", "/")
    parts = [part for part in text.split("/") if part not in ("", ".")]
    if text.startswith("/") or not parts or any(part == ".." for part in parts):
        raise ValueError(UNSAFE_PATH.format(path))
    return "/".join(parts)


def _manifest_files(manifest):
    if not isinstance(manifest, (list, tuple)) or not manifest:
        raise ValueError(BAD_MANIFEST)
    files = {}
    for item in manifest:
        if not isinstance(item, dict):
            raise ValueError(BAD_MANIFEST)
        files[_relative(item.get("path"))] = str(item.get("sha256") or "").strip().lower()
    return files


def check_files(manifest, files):
    """Every staged file matches its manifest digest, and the package holds nothing else."""
    wanted = _manifest_files(manifest)
    if not isinstance(files, dict):
        raise ValueError(BAD_FILES)
    staged = {_relative(path): data for path, data in files.items()}
    for path in sorted(wanted):
        if path not in staged:
            raise ValueError(MISSING.format(path))
    for path in sorted(staged):
        if path not in wanted:
            raise ValueError(EXTRA.format(path))
    for path in sorted(staged):
        if _digest(staged[path]) != wanted[path]:
            raise ValueError(WRONG_DIGEST.format(path))
    return {"files": len(staged), "paths": sorted(staged)}


def _write(path, data):
    """Write one file so a power cut leaves the old one or the new one, never half."""
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix(path.suffix + ".new")
    scratch.write_bytes(data)
    os.replace(scratch, path)
    return str(path)


def _stamp(now):
    return time.strftime("%Y%m%d-%H%M%S", time.localtime(now))


def _step(on_step, phase, state, note=""):
    """Tell the screen where the update stands, when a screen is listening."""
    if on_step is not None:
        on_step({"phase": phase, "state": state, "note": note})


def run(planned, files, root, snapshot, manifest, post_check=None, config_home=None,
        now=None, on_step=None):
    """Carry out a planned update. The marker goes down before the first file moves."""
    if not isinstance(planned, dict) or planned.get("allowed") is not True:
        return _refused(NO_PLAN)
    before = planned.get("from")
    after = planned.get("version")
    if not isinstance(before, str) or not isinstance(after, str):
        return _refused(NO_PLAN)
    if not isinstance(snapshot, dict) or not snapshot.get("manifest"):
        return _refused(NO_SNAPSHOT)
    if root is None:
        return _refused(NO_ROOT)
    _step(on_step, "snapshot", "done", "اللقطة متحققة.")
    _step(on_step, "staging", "done", "الحزمة في staging، والنظام ما اتلمسش.")
    _step(on_step, "digests", "running")
    try:
        checked = check_files(manifest, files)
    except ValueError as error:
        _step(on_step, "digests", "failed", str(error))
        return _refused(str(error))
    _step(on_step, "digests", "done", "كل بصمة مطابقة.")

    base = Path(root)
    moment = time.time() if now is None else now
    keep = base / "old" / _stamp(moment)
    staged = {_relative(path): data for path, data in files.items()}

    # The marker goes down before anything is replaced: from here on, a power cut is
    # something the next start can see.
    record = interrupted_update.begin(before, after, snapshot, config_home, now=moment)

    _step(on_step, "swap", "running")
    written = []
    for path in checked["paths"]:
        target = base / path
        try:
            if target.exists():
                # Nothing is deleted: the file being replaced is kept, and it is the
                # way back if the post-check fails.
                _write(keep / path, target.read_bytes())
            written.append(_write(target, staged[path]))
        except OSError as error:
            # Half way: the marker stays, so the next start asks the owner.
            _step(on_step, "swap", "failed", str(error))
            return _stopped(record, written, keep, "الكتابة وقفت في نص التحديث: {}".format(error),
                            after=after, before=before)

    _step(on_step, "swap", "done", "{} ملف اتبدّل.".format(len(written)))
    _step(on_step, "post_check", "running")
    answer = {"ok": True}
    if post_check is not None:
        answer = post_check() or {"ok": True}
    if not isinstance(answer, dict) or answer.get("ok") is False:
        _step(on_step, "post_check", "failed", "الفحص بعد التحديث رجّع فشل.")
        _step(on_step, "rollback", "running")
        restored = _restore(base, keep, checked["paths"])
        _step(on_step, "rollback", "done", "{} ملف رجع من المحفوظ.".format(len(restored)))
        return _stopped(record, restored, keep, "الفحص بعد التحديث فشل، والملفات رجعت من النسخة اللي كانت محفوظة.",
                        after=after, before=before, answer=answer)

    _step(on_step, "post_check", "done", "الفحص بعد التحديث نجح.")
    interrupted_update.clear(config_home)
    _step(on_step, "done", "done", "السجل اتشال.")
    return {"state": DONE,
            "written": written,
            "kept": str(keep),
            "files": checked["files"],
            "from": before,
            "to": after,
            "line": "التحديث من {} لـ{} خلص، والسجل اتشال.".format(before, after)}


def _restore(base, keep, paths):
    """Put the kept files back. Nothing else is touched."""
    restored = []
    for path in paths:
        kept = keep / path
        if kept.exists():
            restored.append(_write(base / path, kept.read_bytes()))
    return restored


def _stopped(record, written, keep, line, after=None, before=None, answer=None):
    plan = None
    try:
        plan = update_transaction.rollback({"from": before, "to": after,
                                            "snapshot": record.get("snapshot")})
    except ValueError:
        plan = None
    return {"state": STOPPED,
            "written": written,
            "kept": str(keep),
            "rollback": plan,
            "post_check": answer,
            "line": line}


def _refused(reason):
    return {"state": REFUSED, "written": [], "kept": None, "rollback": None, "line": reason}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in (DONE, STOPPED, REFUSED):
        raise ValueError("نتيجة التنفيذ مش معروفة.")
    return answer.get("line") or ""
