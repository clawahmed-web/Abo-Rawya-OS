# File restore — plan, verify, confirm, then write

The owner's recovery rule is: check first, confirm explicitly, then write, and
never touch anything outside the place the caller named. Patch 196 implements
that for a **file set** described by its own manifest.

The module is `usr/lib/abo-rawya/file_restore.py`. It never touches a block
device, never restores a root filesystem, and never deletes anything.

## The snapshot it restores from

A directory with `files.json`:

```json
[{"path": "cfg/app.ini", "sha256": "9f1c…", "size": 120}]
```

- `path` is relative: no leading `/`, no `~`, no empty, `.` or `..` segment, no
  hidden first segment, at most 512 characters.
- `sha256` is 64 lowercase hex characters and `size` is a whole number.
- The manifest is a non-empty list of at most 512 entries, at most 1 MiB of JSON,
  and at most 512 MiB in total file size. A repeated path is refused.

## The two steps

`plan_restore(snapshot_dir, target_root)` hashes every source file and returns
`state` = `ok` or `blocked` with plain reasons. **Nothing is written**, and the
target root is not even created. A blocked plan means a source is missing, is not
a regular file, does not match the manifest hash, or has a different size.

`apply_restore(plan, snapshot_dir, target_root, confirm_digest)` runs only when:

- the plan is `ok` and not marked as executed,
- `confirm_digest` equals the plan's own digest,
- the plan's file list still hashes to that digest (a plan edited afterwards is
  refused),
- **every** source still matches its hash — checked in a pass before the target
  root is created, and again per file before it is written.

Writes are atomic: a temporary file in the destination directory, `fsync`, then
`os.replace`. The destination must stay inside the target root, and a symlinked
destination or a symlinked parent is refused instead of followed.

## What a restore reports

- `state`, `written` (path and hash per file), `count`, and `deleted` — always
  empty, because this module never deletes.
- Files in the target root that are not part of the snapshot are left alone.
- Applying the same plan twice is idempotent.

`describe_restore(result)` turns a plan or a finished restore into one short
English sentence, and refuses any result that claims to have executed when it is
a plan.

## Limits, stated plainly

- This restores files inside a caller-named root. It is **not** a system restore,
  does not roll back a root filesystem, does not touch partitions, and does not
  claim to recover a machine that will not boot.
- It does not read the recovery snapshot inventory (`recovery_snapshots.py`) yet;
  connecting the two, and a real system-level rollback, are later patches.
- It cannot stop a source file changing *during* the write loop; the per-file
  re-check narrows that window and a later patch can add a full re-verify pass.
- No interface is wired yet: the restore screen is a later patch, and until then
  this document does not claim one exists.
