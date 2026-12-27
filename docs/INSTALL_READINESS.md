# Installation readiness — one read-only verdict

Patch 190 joins three read-only facts into one answer: the profile document (188), the
recovery snapshot inventory (187) and the PCI/driver inventory (189). It performs no
I/O of its own and installs nothing.

## The three states

- **blocked** — an installation must not start. Today that means storage facts are
  unavailable, or the profile resolves to no packages at all.
- **attention** — it can start, but something real is being pointed out: devices with
  no kernel driver bound, external requirements that are separately licensed or
  verified, or no recovery snapshot recorded (so a rollback point is not proven).
- **ready** — nothing known is outstanding. That is not a promise the installation will
  succeed; it means no fact in hand contradicts it.

## What it returns

The state, the profile name and language, the selection, the package count, the
external requirements, the storage and driver facts it was given, and separate
`blockers` and `warnings` lists. Blockers and warnings are kept apart so a user can see
what stops an install and what merely deserves a look.

## What it refuses

A profile document that fails its own validation, a storage summary whose state is not
`ok` or `unavailable`, a driver summary with a negative count or with more unbound
devices than devices, and non-mapping inputs are all rejected instead of being
flattened into a cheerful "ready".

## Limits of this patch

- The verdict is only as good as the facts handed in; it reads nothing itself.
- It does not check free space against the package plan, package availability, firmware,
  or whether the machine can boot the result.
- No UI and no wiring into the ISO yet. A later patch shows this in the installer and
  keeps the final confirmation with the user.
