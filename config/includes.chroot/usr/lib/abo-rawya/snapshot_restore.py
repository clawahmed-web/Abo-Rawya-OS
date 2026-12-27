"""Turn one recorded recovery snapshot into a restore plan, with the facts checked.

The recovery inventory (`recovery_snapshots`) records that a snapshot exists and
how big it is. The file restore (`file_restore`) can plan and apply a verified
file set. This module joins them without adding a way to skip either check:

- the snapshot must be recorded in the inventory and its directory must be
  present and not a symbolic link;
- the size the inventory recorded must equal the size its own file manifest
  describes, because a snapshot whose two records disagree is not restorable;
- the plan comes from `file_restore`, so it still needs the same explicit
  confirmation digest before anything is written.

Nothing here writes, deletes, mounts or touches a block device.
"""
import re
from pathlib import Path

import file_restore
import recovery_snapshots

_SNAPSHOT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def select_snapshot(root, snapshot_id):
    """Return the recorded entry for one snapshot, or a plain refusal."""
    if not isinstance(root, str) or not root:
        raise ValueError("root must be a non-empty path")
    if not isinstance(snapshot_id, str) or not _SNAPSHOT_ID.match(snapshot_id):
        raise ValueError("snapshot id is not a safe identifier")
    summary = recovery_snapshots.collect_recovery_snapshots(root)
    if summary.get("state") != "ok":
        return {"state": "blocked", "snapshot": None,
                "reason": summary.get("reason") or "the snapshot inventory is unavailable"}
    entry = next((item for item in summary.get("snapshots") or []
                  if item.get("id") == snapshot_id), None)
    if entry is None:
        return {"state": "blocked", "snapshot": None,
                "reason": "the snapshot is not recorded in the inventory"}
    if not entry.get("directory_present"):
        return {"state": "blocked", "snapshot": entry,
                "reason": "the snapshot directory is missing"}
    return {"state": "ok", "snapshot": entry, "reason": ""}


def plan_snapshot_restore(root, snapshot_id, target_root):
    """Cross-check the inventory against the manifest and plan the restore."""
    selection = select_snapshot(root, snapshot_id)
    if selection["state"] != "ok":
        return {"state": "blocked", "snapshot": snapshot_id, "plan": None,
                "reasons": [selection["reason"]]}
    entry = selection["snapshot"]
    snapshot_dir = Path(root) / snapshot_id
    if snapshot_dir.is_symlink():
        return {"state": "blocked", "snapshot": snapshot_id, "plan": None,
                "reasons": ["the snapshot directory is a symbolic link"]}
    try:
        entries = file_restore.read_manifest(snapshot_dir)
    except file_restore.RestoreError as exc:
        return {"state": "blocked", "snapshot": snapshot_id, "plan": None,
                "reasons": [str(exc)]}
    recorded = entry.get("size_bytes")
    actual = sum(item["size"] for item in entries)
    if recorded != actual:
        return {"state": "blocked", "snapshot": snapshot_id, "plan": None,
                "reasons": ["the inventory and the file manifest disagree: {} byte(s) recorded, "
                            "{} described".format(recorded, actual)]}
    plan = file_restore.plan_restore(snapshot_dir, target_root)
    return {"state": plan["state"], "snapshot": snapshot_id, "plan": plan,
            "reasons": list(plan.get("reasons") or [])}


def describe_snapshot_restore(result):
    """Return one short English sentence describing the selection or the plan."""
    if not isinstance(result, dict) or "snapshot" not in result:
        raise ValueError("result must be a snapshot restore result")
    if result.get("state") == "blocked":
        reasons = result.get("reasons") or []
        return "Snapshot {} cannot be restored yet: {}.".format(
            result.get("snapshot"), "; ".join(reasons) or "it did not verify")
    plan = result.get("plan")
    if not isinstance(plan, dict) or plan.get("executes"):
        raise ValueError("an ok result must carry an unexecuted plan")
    count = len(plan.get("files") or [])
    return ("Snapshot {} is ready to plan {} file(s); nothing has been written and the plan "
            "needs an explicit confirmation.".format(result.get("snapshot"), count))
