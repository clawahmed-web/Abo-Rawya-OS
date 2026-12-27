# Driver inventory — read-only

Patch 189 reads what the kernel already reports about PCI devices and the driver bound
to each. It never loads, unloads, installs or removes a driver, and it never changes a
kernel module parameter.

## What it reads

The text of `lspci -nnk`, parsed into records:

- `slot` — the PCI address, lower-cased (`00:02.0`).
- `class_name` — the human class name, with the numeric class id stripped.
- `vendor_id` and `device_id` — the four-hex-digit ids when present, lower-cased.
- `driver` — the kernel driver in use, or an empty string when none is bound.
- `modules` — the alternative kernel modules the tool lists for the device.

Lines that do not match the expected shape are skipped. A `Kernel modules:` line that
appears before the first device is ignored rather than attached to nothing.

## What it reports

`summarise_devices(devices)` returns the device count, a count per class, and the list
of devices with no bound driver — each with its slot, class, ids and candidate modules,
sorted by slot. `describe(summary)` turns that into one short English sentence.

## Safety limits

- Input capped at 512 KB and 512 devices; both are checked, not assumed.
- Input must be valid UTF-8; bytes that are not are rejected.
- Non-text input, empty input and malformed records are rejected rather than guessed at.

## Limits of this patch

- A missing driver is not proof that the hardware is unsupported: some devices need
  firmware, some are handled by a generic driver, and some simply do not need one.
- It does not test whether a device actually works, and it says nothing about
  performance, power or suspend behaviour.
- No UI yet; a later patch adds the panel, and any driver installation stays a separate,
  explicitly confirmed action.
