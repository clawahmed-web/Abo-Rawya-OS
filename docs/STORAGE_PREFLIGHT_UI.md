# Storage preflight UI

Patch 182 exposes the Patch 181 read-only inventory from Settings as **Storage preflight — read-only**. Patch 183 adds a configurable raw-capacity threshold and safety reserve (GiB) and labels each snapshot row as protected/ineligible, below threshold, or raw capacity meeting the threshold.

The estimate is deliberately limited to `lsblk` device capacity. It does **not** measure filesystem free space, account for partition layout, encryption, metadata, filesystem overhead, or installer-specific package requirements. A result that meets the threshold is not an install recommendation or target selection. The table remains non-editable and has no disk-selection action. Rescan obtains a new snapshot; changing either threshold recalculates against the current snapshot.

The dialog does not partition, format, mount, unmount, install packages, or write to a disk. Errors clear the table rather than presenting stale rows as current. No physical-device validation is claimed.

Patch 184 compares the latest successful inventory with the preceding successful snapshot when a refresh occurs. The status line reports added and removed device paths, changes in the limited available identity fields, and safety-state changes separately. It never displays serial numbers or unique hardware identifiers. A matching snapshot is not a stable hardware identity guarantee; identical attributes can belong to different physical devices, and device paths can be reused. This remains advisory and performs no target selection or disk operation.


Patch 185 adds a row-focused candidate preview. A user may highlight one inventory row to inspect its path, raw capacity, model/transport, mountpoints, protection assessment and capacity estimate. The panel explicitly labels this as PREVIEW ONLY: it is not an installation target, is not saved, and is cleared on every rescan or inventory error. There is no selected-target property, confirmation action, partitioning, formatting, mounting or disk write. This is a UI review aid only; a later installer must perform a fresh inventory and a separately designed explicit confirmation flow.
