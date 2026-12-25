# Patch 158 — integrated checkpoint acceptance record

Status: candidate only. This document is a gate ledger, not a release certification.

## Candidate chain

| Patch | Branch | Exact candidate SHA | Evidence | Status |
|---|---|---|---|---|
| 156 — offline package size estimates | qa/patch-156 | 3e47719269f7c1d6b74a28c7484f540bae473383 | Triple review run 50494691686: all three jobs SUCCESS | Automated gates passed; visual/VM review pending |
| 157 — installed-VM lifecycle tests | qa/patch-157 | 49e8bef8930e288bba13f988d47d612464da7da0 | Triple review run 50497712798: all three jobs SUCCESS | Automated gates passed; mocked tests only |
| 158 — integrated checkpoint | qa/patch-158 | pending | Fresh exact-SHA triple review required | Candidate |

Patch 157 is a child of Patch 156. Patch 158 is a child of Patch 157. Preserve this ancestry; do not cherry-pick around failed gates or silently promote a child without its parents.

## Integrated automated coverage

The repository tests/qa-functional.sh runs Python unittest discovery across tests/test_*.py, then cleanup, GUI-probe and build-scaffold checks. The regression workflow repeats this suite and runs native Qt, package inventory, live payload, libvirt/QEMU, disk, desktop capture and Dolphin/Nemo checks.

Patch 156's package estimator is informational and local-cache-only. It does not refresh APT indexes, resolve full dependency closure, download, install or remove packages. Unknown sizes remain explicit.

Patch 157's lifecycle tests use a fake virsh runner. They verify state guards, selected guest targeting, console preconditions and failure handling. They do not provision, install, or boot a real guest.

## Mandatory acceptance gates before calling this checkpoint verified

- [ ] Exact current Patch 158 SHA has all three CI review jobs green; no required step skipped.
- [ ] Review actual CI artifacts and UI screenshots; offscreen capture alone is not visual approval.
- [ ] In a disposable local VM only, test the selected existing guest lifecycle with a licensed guest image: start, confirm running state, open console, graceful shutdown, restart. Do not touch host physical disks.
- [ ] Validate the package estimate UI with a populated local APT cache and with unknown package metadata; compare displayed values to local package records.
- [ ] Confirm no network refresh/download/install/removal is triggered by estimate action.
- [ ] Re-run the previously passing desktop/file-manager regression checks.
- [ ] Record results and exact artifact hashes in the acceptance issue before promotion.

## Known acceptance blockers retained from Issue #6

- Guest network interface absent in tested VM (only loopback observed); network/internet not verified.
- Arabic language and keyboard support not present in tested build; RTL and Arabic filenames remain unverified.
- Top Bubble renders as a full-width date bar rather than the approved compact floating design.
- Navigation felt slow/stuttered in manual acceptance.
- Firefox opened but had no internet in the tested guest.

Do not mark these resolved based on static checks or mocked fixtures. Keep the candidate unmerged and do not claim a stable release, real Windows guest certification, or physical-hardware installation.
