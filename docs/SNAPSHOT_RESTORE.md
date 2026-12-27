# Restore from a recorded snapshot

The recovery inventory (`recovery_snapshots.py`) says a snapshot exists and how
big it is. The file restore (`file_restore.py`) can plan and apply a verified
file set. Patch 198 joins them without opening a way around either check.

The module is `usr/lib/abo-rawya/snapshot_restore.py`. It writes nothing,
deletes nothing, mounts nothing and never touches a block device.

## Selecting a snapshot

`select_snapshot(root, snapshot_id)` returns the inventory entry only when:

- the id is a safe identifier (letters, digits, dot, underscore, dash, at most
  64 characters, starting with a letter or digit),
- the inventory itself reads (`state = ok`) — a missing or unreadable inventory
  is `blocked`, never an empty list,
- the id is recorded in it,
- the snapshot directory is present and is not a symbolic link.

## Planning a restore

`plan_snapshot_restore(root, snapshot_id, target_root)` adds one more rule that
matters: **the size the inventory recorded must equal the total size the
snapshot's own `files.json` describes.** A snapshot whose two records disagree is
not restorable, so it is `blocked` with the two numbers in the reason instead of
restoring part of a set.

When both records agree, the plan comes from `file_restore.plan_restore`, which
means the same guarantees apply unchanged: every source hashed, nothing written
while planning, a plan digest that must be passed back as an explicit
confirmation, atomic writes inside the target root, symlinks refused, and no
deletion.

`describe_snapshot_restore(result)` turns the selection or the plan into one
short English sentence, and refuses any plan that claims to have executed.

## Limits, stated plainly

- The inventory's `size_bytes` is a record, not a measurement: this module trusts
  it only as a cross-check against the manifest. If both records were written
  wrongly the restore will still verify each file by its own SHA-256.
- A snapshot is restored as files inside a caller-named root. This is not a
  system restore, does not roll back a root filesystem and does not claim to
  recover a machine that will not boot.
- No interface is wired yet.
