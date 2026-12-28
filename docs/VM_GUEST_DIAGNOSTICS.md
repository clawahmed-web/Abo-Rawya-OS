# Guest diagnostics — what the guest reported, and whether its share still fits

Two questions come up after the Windows guest has been running for a while: did
its network really work, and is it still the right size? Patches 211 and 212 add
one module for each, and both judge a record instead of opening a connection or
touching the machine.

| Module | Question it answers |
|---|---|
| `usr/lib/abo-rawya/vm_tls_probe.py` | What did the TLS handshake inside the guest prove? |
| `usr/lib/abo-rawya/vm_resource_fit.py` | Is the guest's share still right for what it uses? |

## Judging a handshake

A probe inside the guest records the host it reached, the protocol it agreed on,
whether the certificate name matched, and the certificate's dates.
`judge_handshake` turns that record into `ok`, `attention` or `unknown`:

- an obsolete protocol (`SSLv2`, `SSLv3`, `TLSv1`, `TLSv1.1`) raises attention;
- a certificate that does not match the host name raises attention;
- a certificate that has expired, or expires within 14 days, raises attention;
- a failed handshake keeps the error text, cut at 300 characters;
- a record that does not say whether the name matched, or carries no
  certificate, is `unknown`, never `ok`.

`judge_probes` judges gateway, name lookup and TLS together, and `report_lines`
writes the result down with the host name, the protocol and the reasons — and
with no IP address, MAC address or UUID in it, so the record can be shared
without leaking the machine.

## Judging the share

`judge_sample` reads one usage record — the memory the guest was given, the peak
it used, and the percentage of time the host held it back:

| What the record says | What it means |
|---|---|
| Used 90% or more of its memory | Give it more |
| Used more than its share | Report it plainly |
| Used 40% or less | It could give some back |
| Held back more than 5% of the time | The host is oversubscribed |

`plan_change` decides whether a new share is allowed. It refuses when the change
would leave the host under 4 GiB, when it would take the host's last CPU, and
when the guest would drop below 4 GiB or 2 vCPUs. Everything else is allowed,
with the room left over reported.

## What neither does

Neither opens a connection, allocates anything, edits a domain or calls libvirt.
They read numbers and text that a probe or a measurement already produced.

## Tests

- `tests/test_vm_tls_probe.py`: 23 tests.
- `tests/test_vm_resource_fit.py`: 22 tests.

## Limits

- The TLS verdict is only as good as the record: it proves what the guest saw,
  not what the host could reach.
- The resource verdict is a judgement about a sample, not a measurement of the
  next hour. One quiet sample is not proof the share is right.
