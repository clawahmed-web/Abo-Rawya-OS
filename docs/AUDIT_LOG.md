# Audit trail — append-only and checkable

Patch 192 adds the first piece of the owner's "سجل قابل للفحص" requirement: a
local trail for the actions that change a user's files or their consent, written
so a later review can tell whether the file was altered after the fact.

The module is `usr/lib/abo-rawya/audit_log.py`. It never reads, moves, uploads
or deletes a user file itself, and it never blocks the action it records.

## Where it lives

`$XDG_STATE_HOME/abo-rawya/audit.log`, falling back to
`~/.local/state/abo-rawya/audit.log`. When the file passes 512 KiB it rotates
once to `audit.log.old` and the new file continues the chain from the digest of
the entry that was last in the old one.

## What one entry holds

```json
{"action": "file moved to trash", "at": "2026-12-27T13:44:02Z", "details": {"path": "notes.txt"}, "digest": "9f1c…", "prev": "0000…", "seq": 1}
```

- `seq` counts entries; after a rotation the numbering continues instead of
  restarting, so an entry never shares a number with another one.
- `at` is UTC, seconds precision.
- `action` is 1 to 64 printable characters on one line.
- `details` holds plain JSON values, at most 2000 bytes.
- `prev` is the digest of the entry before it, or 64 zeroes for the first entry
  of a trail.
- `digest` is the SHA-256 of the entry's canonical JSON without `digest` itself.

## What it reports

`verify(path=None)` returns:

- `state`: `ok`, `broken` or `unknown`.
- `entries`: how many entries verified before the report.
- `broken_at`: the position of the first entry that does not verify.
- `carried`: `true` when the trail starts from the digest of a rotated file that
  sits beside it.
- `reason`: a plain sentence for a `broken` or `unknown` result.

A missing trail is `unknown`, never `ok`. An unreadable one is `unknown`. An
edited, reordered or inserted entry is `broken` at its position, and a line that
is not readable JSON is `broken` rather than skipped.

`read_entries(limit=None)` returns the entries oldest first, stops at the first
damaged line and never raises. `describe_audit_log(result)` turns a result into
one short English sentence for the interface.

## What is recorded today

Patch 193 wires the first two actions in: moving a file to the mascot trash and
restoring it. Each entry carries the original path and the trash token, so the
trail can be read beside the trash inventory.

- A refused restore (the original path exists again) records nothing extra.
- If the trail cannot be written, the move and the restore still happen. The
  trash is the user's safety net and never depends on the log.
- Consent screens, the defensive lab and the installer are **not** wired yet.
  They are the next patches, and until then this document does not claim they
  are.

## Recording never breaks the desktop

`record(action, **details)` returns `True` when the line was written and `False`
when the machine could not write it: a full disk, a read-only home or a damaged
tail all end in a missing line. A caller that must not proceed without a record
can read that `False` and stop; nothing here throws at the user's screen.

An invalid action or detail is a programming error and raises `ValueError`
before anything is written.

## Limits, stated plainly

- The chain proves the file was not changed **inside** itself. Removing entries
  from the end leaves a shorter chain that still verifies; a tail removal is only
  visible by comparing the count with what was recorded earlier. No claim is made
  beyond that.
- It is not a system-wide security log and does not replace journald or auditd.
  It records only what the project's own windows and actions hand to it.
- Writing and verifying happen on the same machine. A user who can rewrite the
  file can also rewrite the whole chain; the digest chain shows casual edits, not
  a determined attacker with the user's own permissions.
- The trash actions are wired (patch 193); the consent screens, the defensive
  lab and the installer are not.
