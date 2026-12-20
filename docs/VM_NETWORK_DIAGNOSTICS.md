# Consolidated Windows guest network evidence

Patch 169 adds one **Diagnose selected guest network (read-only)** action to Windows Bridge. It collects four separate observations for the selected guest over local libvirt only:

1. Attached NIC definitions from the guest's libvirt XML.
2. DHCP lease rows reported by libvirt.
3. IP addresses visible inside the guest through QEMU guest agent.
4. QEMU guest-agent version and advertised capabilities.

When both DHCP and guest-agent snapshots are available, the existing MAC-based correlation classifies matching addresses, mismatches, guest interfaces without a DHCP lease (which may be static), missing MACs and unmatched lease MACs. If one source is unavailable, the report retains successful observations and labels the overall result partial instead of discarding useful evidence.

The action does not start/stop the VM, install or execute anything inside it, alter host networking, or issue DNS, gateway, TLS or internet probes. A successful report is not proof of end-to-end connectivity. The four sources are sampled sequentially and can represent slightly different moments; transient changes may produce a mismatch. The existing individual diagnostic actions remain available.

The operation rejects remote libvirt URIs and requires a valid selected guest UUID. All underlying commands remain read-only. Tests use injected fixtures and do not claim a live Windows VM was inspected.
