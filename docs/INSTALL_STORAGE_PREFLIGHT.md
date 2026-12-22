# Read-only installer storage preflight

Patch 181 introduces a bounded parser and optional local inventory reader. Patch 183 adds a pure arithmetic estimate comparing each device's reported raw capacity against a configurable required-capacity threshold plus reserve.

- Reads block-device metadata through one fixed `lsblk --json --bytes` command.
- Uses no shell, has a five-second timeout, and rejects malformed, oversized, duplicate-key, deeply nested, or excessive device trees.
- Summarizes disk path, capacity, model, transport, removable/read-only flags and mountpoints. Serial numbers and unrelated fields are never returned.
- Marks a disk protected when it or any child partition has a mounted filesystem, or when the disk is read-only. Root, boot and EFI mountpoints are called out explicitly.
- An unmounted removable disk may be listed as manually selectable; this is not a recommendation and is not a stable identity guarantee.
- The capacity estimate uses only the `lsblk` disk-size field. It does not measure filesystem free space or account for partitions, encryption, filesystem overhead, metadata, or installer package/dependency requirements. Meeting the threshold is not install approval.\n- No partitioning, formatting, mounting, unmounting, filesystem probing, package install, or disk write occurs.

The output is advisory preflight data only. Device paths can change between scans, a mounted-state snapshot can become stale, and unusual storage layouts may not be represented. A future installer must rescan immediately before any destructive operation, identify the target using multiple independent attributes, show the exact target and consequences, require explicit owner confirmation, and retain a recovery/backup path. This patch does not implement those operations or certify installation safety.

Tests use synthetic lsblk fixtures. They do not inspect the developer's or owner's physical disks and do not establish hardware compatibility.
