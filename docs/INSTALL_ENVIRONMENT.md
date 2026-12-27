# Pre-install environment check — power and firmware, read-only

The owner's installer rule asks for the power, space, backup and UEFI checks to
happen **before** anything is installed. Patch 197 supplies the power and
firmware halves from the kernel's own files and turns them into one verdict the
interface can show.

The module is `usr/lib/abo-rawya/install_environment.py`. It reads `/sys` only:
it never installs, mounts, writes, or changes firmware settings.

## Power

`read_power()` reads `/sys/class/power_supply/*`:

| State | Meaning |
|---|---|
| `ac` | a mains, USB or USB-C supply reports `online = 1`. |
| `battery` | no supply is online and at least one battery reports a charge; the average percentage comes with it. |
| `unreported` | this machine exposes no power information, or no supply is online and no battery reports a charge. |

A battery with `present = 0`, a missing `capacity`, or a value outside 0–100 is
skipped rather than guessed.

## Firmware

`read_firmware()` reports the boot mode from the presence of `/sys/firmware/efi`
(`uefi` or `bios`), and the Secure Boot state from the first byte of the
`SecureBoot-*` EFI variable when it can be read. When the variable is missing or
unreadable, `secure_boot` is `null` with a reason — never assumed off.

## The verdict

`assess_install_environment(power, firmware)` returns `ready`, `attention` or
`blocked` with plain reasons:

- **blocked** — running on a battery below 40%. This is the only hard stop.
- **attention** — on battery at all, a machine that reports no power
  information, Secure Boot enabled (unsigned drivers will not load), or a
  firmware mode that could not be read.
- **ready** — mains power and a readable firmware mode with no raised reason.

`describe_install_environment(verdict)` turns that into one short English
sentence.

## Limits, stated plainly

- A desktop with no power-supply nodes is reported `unreported`, not `ac`. The
  check cannot tell a machine with no battery from one whose battery is hidden,
  so it asks the owner to look instead of declaring the machine ready.
- The Secure Boot byte is read from efivars. On a machine where efivars is not
  mounted, the state is `null` and the verdict is `attention`, not `ready`.
- This is not the storage, backup or package check. Those stay in
  `install_storage_preflight`, `recovery_snapshots` and `install_readiness`; a
  later patch can fold all of them into one pre-install screen.
- No interface is wired yet, and nothing here starts or authorises an install.
