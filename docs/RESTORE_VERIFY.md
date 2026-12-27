# Verifying an interrupted restore

A restore can stop half way: the power goes, an update fails, the process is
killed. Afterwards the owner needs one plain answer before trusting anything or
retrying — which files are complete, which never arrived, which arrived wrong.

Patch 199 adds `usr/lib/abo-rawya/restore_verify.py`. It reads the snapshot's own
manifest and the target directory, writes nothing, deletes nothing and never
follows a symbolic link.

## What one file reports

| State | Meaning |
|---|---|
| `complete` | the file exists and its SHA-256 matches the manifest. |
| `missing` | the file is not there. |
| `mismatched` | the file is there but the hash differs, it is not a regular file, or it is a symlink (which is never opened). |

Each entry carries `expected_sha256` and, when it was readable, `actual_sha256`.

## What the whole restore reports

- `state`: `complete`, `partial`, `empty` (nothing restored yet) or `blocked`
  (the snapshot itself does not verify).
- `counts`: how many files sit in each state.
- `pending`: the paths that are not complete, in manifest order. Retrying is the
  same verified plan from `file_restore`, which is idempotent — nothing here
  writes or retries by itself.

Files in the target that are not part of the snapshot are left alone and are not
reported as problems.

`describe_restore_verification(result)` turns the result into one short English
sentence.

## Limits, stated plainly

- A hash match proves the bytes are the ones the snapshot recorded. It does not
  prove the file is safe to use, or that the rest of the system is consistent.
- A file can change again right after it is verified; this is a report at one
  moment, not a lock.
- It does not decide whether a restore should be retried. That stays the owner's
  decision, with the plan and its confirmation digest in front of them.
- No interface is wired yet.
