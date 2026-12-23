# Storage preflight UI

Patch 182 exposes the Patch 181 read-only inventory from Settings as **Storage preflight — read-only**. Patch 183 adds a configurable raw-capacity threshold and safety reserve (GiB) and labels each snapshot row as protected/ineligible, below threshold, or raw capacity meeting the threshold.

The estimate is deliberately limited to `lsblk` device capacity. It does **not** measure filesystem free space, account for partition layout, encryption, metadata, filesystem overhead, or installer-specific package requirements. A result that meets the threshold is not an install recommendation or target selection. The table remains non-editable and has no disk-selection action. Rescan obtains a new snapshot; changing either threshold recalculates against the current snapshot.

The dialog does not partition, format, mount, unmount, install packages, or write to a disk. Errors clear the table rather than presenting stale rows as current. No physical-device validation is claimed.
