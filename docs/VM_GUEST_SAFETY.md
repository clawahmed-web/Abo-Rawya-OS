# Guest safety — three guards around the Windows guest

The owner's rule for the Windows guest is that it behaves like a machine he owns
and stays inside the room he gave it: it reaches the network the way the host
does, it closes in order, and it never fills the host disk. Patches 207, 208 and
209 add one guard for each of those, and every guard is a pure function that
decides and explains, never acts.

| Module | Question it answers |
|---|---|
| `usr/lib/abo-rawya/vm_network_policy.py` | Does this guest open anything to the outside? |
| `usr/lib/abo-rawya/vm_shutdown_plan.py` | What is the next step in closing this guest properly? |
| `usr/lib/abo-rawya/vm_snapshot_budget.py` | Does one more snapshot fit on this host? |

## The network guard

It reads a libvirt network definition and a domain definition as text, and it
reports `ok`, `attention` or `unknown` with a reason on every line.

Attention is raised by:

- a forward mode other than `nat` or `none` (`route`, `bridge`, `open`,
  `passthrough`);
- a network bound to a host interface, through `<interface dev=...>` or a `dev`
  attribute on `<forward>`;
- any `<port>` inside `<forward>`, which forwards a host port to the guest;
- a domain interface of type `bridge`, `direct`, `ethernet` or `hostdev`;
- any `<hostdev>`, which passes a real device through to the guest;
- a domain with no interface at all.

A `network` or `user` interface and a `nat` forward pass. DHCP reservations are
counted but not treated as access. Unreadable XML is `unknown`, never `ok`.

## The shutdown plan

`plan_shutdown(state, requested_seconds, consent_to_force)` returns one action:

| Action | When |
|---|---|
| `none` | The guest is already `shut off` or `crashed` |
| `request-acpi` | The guest is running and has not been asked yet |
| `wait` | The request is inside the 180 second grace period |
| `ask-owner` | The grace period passed and forcing is not agreed |
| `force-off` | The grace period passed and the owner agreed |
| `refuse` | The state is not one this plan handles |

Consent does not skip the grace period, and consent changes nothing for a guest
that is already off or in a state the plan does not handle.

## The snapshot budget

`snapshot_decision(disk_gib, used_gib, snapshots, free_gib)` estimates the growth
as the larger of the space the guest already uses and 10% of its virtual disk,
adds a 20 GiB reserve, and refuses when the free space does not cover both. It
also refuses once the guest has four snapshots. A refusal carries the numbers, so
the screen can say how much is missing instead of "not enough space".

## What none of them do

They call nothing: no libvirt, no `qemu-img`, no `virsh`. They read no disk and
write nothing. The caller passes text and numbers it already has, and only runs
the action a guard returns.

## Tests

- `tests/test_vm_network_policy.py`: 23 tests.
- `tests/test_vm_shutdown_plan.py`: 21 tests.
- `tests/test_vm_snapshot_budget.py`: 16 tests.

## Limits

- The network guard reads definitions, not live traffic. It cannot prove a guest
  is not reachable; it proves the definition opens nothing.
- The shutdown plan is a decision, not a timer. The caller keeps the elapsed time
  and asks again.
- The snapshot estimate is a budget, not a measurement: a guest that writes more
  than its estimate can still grow past it, which is why the reserve exists.
