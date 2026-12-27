# Recovery snapshots — read-only inventory

Patch 187 adds the first recovery building block: a bounded, read-only list of the
recovery snapshots recorded on this machine. It never restores, deletes, mounts,
renames or writes anything, and it never selects a snapshot to act on.

## What it reads

One manifest, `manifest.json`, inside the snapshot root, plus the directories beside
it:

```json
[
  {"id": "2026-12-01-001", "created_at": 1764547200, "size_bytes": 2048, "label": "Before driver update"},
  {"id": "2026-12-02-001", "created_at": 1764633600, "size_bytes": 4096}
]
```

- `id` must be a safe identifier: letters, digits, dot, underscore and dash, at most
  64 characters, and it must start with a letter or digit. Path separators, leading
  dots and spaces are rejected.
- `created_at` is seconds since the epoch and must be a non-negative whole number.
- `size_bytes` is a non-negative whole number.
- `label` is optional text, at most 120 characters.

## What it reports

`collect_recovery_snapshots(root)` returns:

- `state`: `ok` or `unavailable`, with a plain `reason` when unavailable.
- `snapshots`: newest first, each with id, label, creation time, size, age in days,
  whether its directory is actually present, and a `future_timestamp` flag.
- `total_bytes` and `missing_directories`.

A missing root, a symlinked root or manifest, a missing manifest and a broken manifest
are all reported as `unavailable` with a reason. They are never reported as "no
snapshots", because an empty list would be a claim the module cannot support.

## Safety limits

- Manifest capped at 256 KB and 256 entries; both are configurable and validated.
- Duplicate JSON keys, duplicate ids, wrong types and out-of-range numbers are
  rejected instead of guessed at.
- Symbolic links are never followed: a symlinked snapshot directory counts as absent.
- Reading the directory is verified by test to leave every entry's name and mtime
  unchanged.

## Limits of this patch

- It is an inventory, not a backup system: nothing here creates a snapshot.
- It does not verify snapshot contents, compression, or whether a restore would work.
- No UI yet; a later patch adds the panel and, separately, the restore action with
  explicit consent.
- Absence of the manifest means this machine has no snapshots recorded *in this
  location*, not that it has no snapshots anywhere.
