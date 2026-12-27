# Integrated checkpoint 201 — installer, recovery and pre-install safety

This is the phase ledger for the patches between checkpoint 191 and the next
image build. It records what each patch is, the exact commit that was reviewed,
the CI run that reviewed it, and — separately — what is still unproven.

## Patches in this checkpoint

| Patch | What it adds | PR | Exact reviewed head | Triple review | Merged into main |
|---|---|---|---|---|---|
| 192 | Append-only audit trail with a SHA-256 chain (`audit_log.py`) | #50 | `2a11ec9` | run `52117258001` | `783ed64` |
| 193 | The trash records its own move and restore in that trail | #51 | `ae781f0` | run `52118370140` | `9de242f` |
| 194 | Four honest program states from dpkg and local APT metadata (`program_status.py`) | #52 | `f3678bf` | run `52119435365` | `51db655` |
| 195 | Read-only partition layout and a dual-boot preview that cannot execute (`partition_plan.py`) | #53 | `0456091` | run `52125933884` | `df0a027` |
| 196 | Verified file restore inside a caller-named root (`file_restore.py`) | #54 | `197e27f` | run `52133307350` | `6bfa963` |
| 197 | Pre-install power and firmware check (`install_environment.py`) | #55 | `c8a5f6c` | run `52140929623` | `14acca6` |
| 198 | Restore plan from a recorded recovery snapshot (`snapshot_restore.py`) | #56 | `6ed074b` | run `52142366966` | `560b6b9` |
| 199 | Per-file verification of an interrupted restore (`restore_verify.py`) | #57 | `9935072` | run `52148210887` | `c3ca8a0` |
| 200 | The documentation those patches owed | #58 | `c05ec1a` | run `52155497322` | `44197ae` |

Every row above passed the three independent review jobs at the exact head
commit: source and syntax, functional and negative tests, and the fresh
regression suite with the Qt fixtures.

## What this checkpoint proves

- New unit coverage: 12 + 3 + 9 + 14 + 15 + 17 + 11 + 10 tests, all green locally
  and inside review job 2.
- The project now has: a tamper-evident audit trail, four honest program states,
  a partition preview that cannot write, a file restore that verifies before it
  writes, a pre-install power and firmware verdict, a snapshot-to-restore join
  that refuses disagreeing records, and a post-interruption verification.
- Nothing in these patches partitions, formats, mounts, deletes a user file, or
  touches a block device.

## What this checkpoint does not prove

- **No image was rebuilt after these patches.** The most recent published ISO
  (v1.1) was built from `093b9be` and therefore does not contain patches 192–200.
  A new build is a separate step with its own boot evidence.
- No real hardware, no real disk install, no dual-boot write, no physical
  BIOS/UEFI switch, no battery or Secure Boot behaviour observed on a machine.
- No interface is wired to any of these modules yet: the audit trail, program
  states, partition preview, restore plan and environment verdict are units and
  tests, not screens.
- The Qt and desktop suites in review job 3 exercise the existing windows; they
  say nothing about a screen that does not exist yet.

## Blocked, and recorded as blocked

| Item | Waiting on |
|---|---|
| Dual-boot install on a real disk | the owner's machine, a backup, and an explicit approval |
| Reference hardware qualification (i7 11th gen, 16 GB, RTX 3050) | the owner's machine |
| Real BIOS/UEFI boot evidence | the owner's machine |
| A licensed Windows guest for the Bridge | the owner's Windows licence and media |
| Signed packages and releases | a signing certificate, a purchase decision |
| Game performance measurements | the owner's games, accounts and hardware |

## The next checkpoint must show

1. A new ISO built from a commit that contains this checkpoint, with its
   SHA256SUMS, manifest, QEMU desktop evidence and BIOS/UEFI gates.
2. The screens that put these units in front of the owner, with a visual review
   of each one.
3. One real restore rehearsal on a disposable root, recorded with the plan
   digest, the written files and the verification output.
