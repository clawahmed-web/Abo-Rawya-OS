# Storage preflight UI

Patch 182 exposes the Patch 181 read-only inventory from the Settings application as **Storage preflight — read-only**.

The dialog displays device path, byte capacity, model/transport, mountpoints and a protected/advisory assessment. Rescan requests a fresh snapshot. The table is non-editable and has no disk-selection action. Errors clear the table and show an unavailable status rather than presenting stale rows as current.

This is preparation UI, not the installer itself. It does not choose an install target, validate stable hardware identity, partition, format, mount, unmount, install packages, or write to a disk. The inventory can change immediately after scanning. No physical-device validation is claimed.
