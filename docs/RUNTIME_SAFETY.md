# Runtime safety — four guards around running a program

The owner's rule for the runtime layer is short: show me what it is, ask before
it runs, keep a record, and let me take it back. Patches 214 to 217 add one guard
for each part of that rule. All four are pure decisions: they read facts that
were already collected and say what should happen, and none of them opens,
launches, copies or deletes anything.

| Module | Question it answers |
|---|---|
| `usr/lib/abo-rawya/runtime_inspector.py` | What is this file, and how should it run? |
| `usr/lib/abo-rawya/launch_guard.py` | Is it still the same file that was checked? |
| `usr/lib/abo-rawya/run_ledger.py` | What ran, and how is it taken back? |
| `usr/lib/abo-rawya/wine_prefix_backup.py` | Does a copy of this prefix fit, and may it be restored? |

## The inspector

It shows the kind, the size, the digest, the architecture and the signature
state, and then proposes a route with its reason:

| File | Route | Why |
|---|---|---|
| Signed Windows program | `wine` | It carries a signature |
| Unsigned Windows program | `vm` | The virtual machine keeps it away from the desktop |
| AppImage | `native` | It runs on the desktop, with a note that no signature was verified |
| Debian package | `native` | The package manager installs it |
| Linux program | `native` | It runs on the desktop |
| Unidentified | `inspect` | Nothing runs before the type is known |

Every route carries `needs_confirmation: true`. There is no path in the module
that returns a route without it, signed or not.

## The launch guard

Before a program runs, the facts are read again and compared with the record from
the check: size, modification time and digest. A size change, a newer
modification time, a different digest, a missing file, an unreadable file, a
record with no digest, or a record with no approval all refuse the launch, and
each refusal names its reason. A digest that matches but a newer modification
time still refuses: the file was touched after it was checked.

## The ledger

Every run is recorded with its run id, application, path, digest, route, outcome
and start time. The list is bounded at 100 runs per application and 500 in total,
and a duplicate run id is refused rather than written twice.

Revoking an application removes its recorded runs, and deleting its data removes
the prefix folder it names. It refuses while the application is still running, it
refuses when the application has no recorded run, and it refuses to delete data
when no folder is named. When it does delete, the plan says plainly that files
the application wrote outside that folder are not touched.

## The prefix copy

A copy is allowed only when the free space covers the prefix plus a 2 GiB reserve
and fewer than three copies are kept. A restore is refused for an incomplete or
unverified copy, for a prefix that is still in use, and for replacing an existing
prefix without the owner's agreement. With the agreement, the plan keeps the
current prefix as a copy before the restore.

## Tests

- `tests/test_runtime_inspector.py`: 20 tests.
- `tests/test_launch_guard.py`: 21 tests.
- `tests/test_run_ledger.py`: 21 tests.
- `tests/test_wine_prefix_backup.py`: 19 tests.

## Limits

- The inspector reads facts, not the file: it cannot prove a signature is genuine
  beyond what the extractor reported.
- The launch guard closes the gap between the check and the launch, not the gap
  between the launch and the next write.
- The ledger is a local record. It is not a security log and it is not sent
  anywhere.
- The prefix copy budget is arithmetic; the copy itself is the caller's work.
