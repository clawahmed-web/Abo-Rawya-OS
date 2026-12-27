# Security Center — one read-only report, one reason per line

The owner's rule for this screen is simple: it says what the machine's security
state is, and it says why. Patch 204 adds the report and patch 205 adds the
window that shows it. Neither one can change the machine.

## The two files

| File | Job |
|---|---|
| `usr/lib/abo-rawya/security_center.py` | Collects four facts and returns one report with a state and reasons per section. |
| `usr/lib/abo-rawya/security_center_ui.py` | The window: shows the report, re-reads it on demand. |

## The four sections

| Section | What it reads | What "ok" means |
|---|---|---|
| `services` | The service units in `/etc/systemd/system`, through `unit_privilege_audit` | Every unit is hardened or runs as a dedicated user |
| `antivirus` | The age of the ClamAV rule files in `/var/lib/clamav` | The newest rule file is under 48 hours old |
| `firewall` | `/etc/ufw/ufw.conf`, translated into a status line | ufw is enabled and incoming traffic is denied by default |
| `updates` | The modification time of `/var/log/apt/history.log` | The last successful update is under 7 days old |

Each section returns `ok`, `attention` or `unknown`, plus a list of plain
sentences. **A missing input is `unknown`, never `ok`**: a section that could not
be read says so instead of implying the machine is fine.

## What it never does

- It never calls systemd: no start, stop, enable, disable or reload.
- It never loads, flushes or changes a firewall rule.
- It never downloads signatures and never installs anything.
- It never writes to the disk.

The window has two buttons, "Check again" and "Close". The tests check the
module's source for command execution and for write calls, so a future patch
that adds one fails the suite instead of shipping.

## The window

`SecurityCenterDialog` takes a collector; the desktop entry passes
`default_collector`, which reads the four sources above. The collector is
injected so the window can be tested without touching the real machine.

English and Arabic are both complete, and the window switches to right-to-left
when the language is Arabic. The reasons themselves are English today, because
the report is English; translating them is separate work.

## Reading the ufw configuration

`/etc/ufw/ufw.conf` writes its policies as `DROP` and `ACCEPT`, while the
firewall reader speaks `deny` and `allow`. `ufw_conf_to_status_text` does that
translation, and a configuration without an `ENABLED` line produces no status at
all, which the report shows as `unknown` rather than as a guess.

## Tests

- `tests/test_security_center.py`: 28 tests for the report - file age, symbolic
  links refused, stale rules, firewall states, update age, and a guard that runs
  the audit over the units that actually ship.
- `tests/test_security_center_ui.py`: 19 tests for the window - the ufw
  translation, every section shown with all of its reasons, `unknown` never shown
  as `ok`, right-to-left for Arabic, only two buttons, and the source guards.

## Limits

- The screen reports the state of the four sources it reads. It is not a
  security audit of the packages, and it does not prove a service is running
  correctly.
- The antivirus section reports rule-file age, not a scan result.
- The update section reads the apt history log; a machine updated by another
  tool shows `unknown` there.
