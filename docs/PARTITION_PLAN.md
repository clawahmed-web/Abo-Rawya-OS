# Partition layout and dual-boot preview — read-only

The owner's safety rule is that the installer never touches a disk by itself:
show the disks and partitions, show the change plan, and write nothing until
there is an explicit confirmation. Patch 195 adds the first half of the dual-boot
case: a partition-level snapshot and a preview that says what an install would
need — and never executes anything.

The module is `usr/lib/abo-rawya/partition_plan.py`. It runs one fixed, read-only
`lsblk` command. It never partitions, formats, mounts, unmounts, opens a LUKS
container, activates an LVM group, or writes to a device. Serial numbers and
UUIDs are not collected.

## What it reads

`lsblk --json --bytes --output NAME,PATH,TYPE,SIZE,FSTYPE,MOUNTPOINTS,RM,RO,MODEL`,
bounded to 1 MiB, 512 nodes and 8 levels of nesting. Anything larger, malformed
or out of range is refused instead of being partially trusted.

## What one disk reports

- `partitions`: path, size, filesystem type and mountpoints for each partition.
- `allocated_bytes`: the sum of the partition sizes.
- `unallocated_bytes` and `free_space_state`: the device size minus the
  partitions, or `unknown` with a reason.
- `containers`: `crypt` or `lvm` when the disk holds one.
- `efi_system_partition`: whether a vfat/fat32 partition is present.
- `mounted`: whether anything on the disk is mounted right now.

## The preview

`plan_dual_boot(layout, target, required_bytes, uefi=True)` returns
`state` = `ok-to-plan`, `blocked` or `unknown`, always with `executes: false` and
a list of plain reasons.

- `blocked` when the target is removable, read-only, or holds a mounted
  filesystem, when the unallocated space is smaller than the requested size, or
  when a UEFI install has no EFI system partition in the snapshot.
- `unknown` when the space cannot be measured (a LUKS or LVM container hides it,
  or the partition sizes exceed the device size) or the target is absent.
- `ok-to-plan` only when every fact above is measured and satisfied. It is still
  a preview: the owner confirms, and a real installer does the work.

`describe_dual_boot_plan(plan)` turns that into one short English sentence, and
refuses any result that claims to have executed.

## Limits, stated plainly

- Unallocated space is arithmetic on the snapshot. It is **not** filesystem free
  space and it ignores alignment, the GPT backup area and reserved blocks.
- Space inside a LUKS or LVM container is invisible here, so the disk is reported
  `unknown` rather than guessed.
- A vfat data partition and an EFI system partition look the same without the GPT
  partition-type flag, which this snapshot does not request. A reported ESP is
  therefore "a vfat/fat32 partition exists", not a verified boot partition.
- No partition is created, resized or deleted, no bootloader is installed, and no
  real disk is touched. Installing on the owner's disk stays a separate,
  explicitly approved step with a backup.
