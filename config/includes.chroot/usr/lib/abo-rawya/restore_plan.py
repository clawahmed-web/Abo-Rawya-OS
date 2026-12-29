"""What a restore would do, file by file, before anything is written.

A restore is the one operation that can put the machine back the way it was, so it
is planned first and shown to the owner. This module compares a checkpoint with what
is on the machine now and says, for every path, whether it would be written back,
left alone, or moved to the trash because it is not in the checkpoint.

Four rules:

* The checkpoint is checked before it is used. If its manifest does not match its
  own contents, nothing is planned at all.
* Nothing is deleted. A file that is not in the checkpoint is stashed in the
  caller's trash, so it can be brought back, and the plan says ``deletes: 0``.
* Nothing is written without an explicit yes. ``run`` refuses without it, and a
  truthy string is not a yes.
* The writing and the stashing are functions the caller passes in, so a plan can be
  run against a recorder in a test and never touches a disk here.
"""
import snapshot_verify

NO_CONSENT = "الاستعادة محتاجة موافقتك على الخطة دي الأول، ومفيش ملف بيتكتب ولا بيتنقل من غيرها."


def plan(checkpoint, current):
    """Every path with what the restore would do to it, or a refusal."""
    if not isinstance(checkpoint, dict):
        raise ValueError("a checkpoint is a mapping")
    entries = snapshot_verify._entries(checkpoint.get("entries") or {})
    if not entries:
        raise ValueError("a checkpoint with no entries cannot be restored")
    kept_manifest = checkpoint.get("manifest")
    if not isinstance(kept_manifest, str) or snapshot_verify.manifest_digest(checkpoint) != kept_manifest.strip().lower():
        raise ValueError("the checkpoint manifest does not match its contents")
    now = snapshot_verify._entries(current or {})
    steps = []
    for path in sorted(entries):
        if path not in now:
            steps.append({"step": "write", "path": path, "why": "it is missing"})
        elif now[path]["sha256"] != entries[path]["sha256"] or now[path]["size"] != entries[path]["size"]:
            steps.append({"step": "write", "path": path, "why": "it differs from the checkpoint"})
        else:
            steps.append({"step": "keep", "path": path, "why": "it already matches"})
    for path in sorted(now):
        if path not in entries:
            steps.append({"step": "stash", "path": path, "why": "it is not in the checkpoint"})
    return {
        "checkpoint": checkpoint.get("name"),
        "created": checkpoint.get("created"),
        "steps": steps,
        "writes": sum(1 for step in steps if step["step"] == "write"),
        "keeps": sum(1 for step in steps if step["step"] == "keep"),
        "stashes": sum(1 for step in steps if step["step"] == "stash"),
        "deletes": 0,
    }


def run(planned, consent, write, stash):
    """Carry out a plan: write the files, stash the strangers, delete nothing."""
    if consent is not True:
        raise PermissionError(NO_CONSENT)
    if not isinstance(planned, dict) or "steps" not in planned:
        raise ValueError("run takes a plan")
    if not callable(write) or not callable(stash):
        raise ValueError("a writer and a trash mover are needed")
    written = []
    stashed = []
    for step in planned["steps"]:
        action = step.get("step")
        if action == "write":
            write(step["path"])
            written.append(step["path"])
        elif action == "stash":
            stash(step["path"])
            stashed.append(step["path"])
        elif action != "keep":
            raise ValueError("this plan only writes, keeps and stashes")
    return {
        "checkpoint": planned.get("checkpoint"),
        "written": written,
        "stashed": stashed,
        "deletes": 0,
        "log": "restore from {}: {} written, {} kept, {} stashed, nothing deleted".format(
            planned.get("checkpoint"), len(written), planned.get("keeps", 0), len(stashed)
        ),
    }
