# VM guest networking

Patch 160 adds one virtual Ethernet interface to newly generated libvirt Windows guest XML:
- libvirt network: `default` (the standard NAT network)
- NIC model: `e1000e`, chosen for broad guest-driver availability
- link state: `up`
- no host bridge, physical interface passthrough, or direct LAN exposure is configured.

This is a definition-time change only. It does not create, start, enable, or repair the libvirt `default` network. The host must have libvirt's default NAT network installed and active; otherwise libvirt may reject guest startup or the guest may have no connectivity. Existing guests are not modified. Actual DHCP, DNS, internet access, firewall behavior, and Windows driver operation still require a disposable VM boot test. Do not report internet as working based on XML or unit tests.

## Patch 162: host NAT readiness and explicit start

Windows Bridge now has separate **Check default NAT network** and **Start default NAT network** actions. The check reads `virsh net-info default` and `net-dumpxml default`; it makes no changes. Starting requires a separate confirmation and is allowed only for a local libvirt URI and a predefined network whose XML explicitly declares `forward mode='nat'` and a valid managed bridge. Bridge/routed networks and remote libvirt connections are rejected. An already-active network is left untouched.

The action starts the network for the current host session only; it does not enable autostart, create or rewrite network XML, modify firewall rules, or bridge the physical LAN. A successful `net-start` is not proof of guest DHCP, DNS or internet connectivity. Those still require a disposable guest test.

## Patch 163: read-only DHCP/DNS configuration details

The default NAT inspection now reports any DHCP address ranges and explicitly declared DNS forwarders from libvirt's network XML. Windows Bridge displays these separately from network active state. Missing DHCP/DNS declarations are shown as not declared rather than assumed. This is configuration inspection only: it does not prove dnsmasq is healthy, that a guest received a lease, that DNS resolves, or that internet packets flow. No XML, firewall, bridge or guest settings are modified.

## Patch 164: inspect selected guest NIC definitions

Windows Bridge can inspect the selected local guest's current libvirt XML and list each attached NIC's interface type, source, model, MAC address and link-state declaration. The operation uses a validated guest UUID and local libvirt URI, runs `virsh dumpxml` only, and makes no guest or host changes. A declared NIC does not prove that Windows has a driver, that DHCP issued a lease, that DNS resolves, or that internet traffic works. A guest with no declared interfaces is reported explicitly.

## Patch 165: inspect selected guest DHCP leases

Windows Bridge adds **Inspect selected guest DHCP leases**. It runs the read-only `virsh domifaddr <uuid> --source lease --full` query against a validated local libvirt URI and UUID, then parses valid IPv4/IPv6 lease rows. No guest, host network, firewall, bridge or physical LAN configuration is changed. An empty lease table is reported as no lease currently visible; it does not rule out a static address or prove the guest is offline. A lease is evidence of DHCP assignment only, not DNS resolution, outbound routing, TLS connectivity or internet access. Those require separate disposable-VM runtime tests.


# Patch 166 — in-guest network interface inspection

Windows Bridge can optionally query the selected local libvirt guest through the QEMU guest agent using the read-only `guest-network-get-interfaces` command. The feature validates the selected guest UUID and local libvirt URI, parses IPv4 and IPv6 addresses, validates prefixes and MAC addresses, and displays the guest-reported interface names and addresses.

The QEMU guest agent must already be installed and running inside the guest. If it is unavailable, the UI reports that limitation; this patch does not install software inside Windows, alter guest configuration, or start/stop services. The request is an observation only and does not change network configuration.

A guest-reported address is not proof of DHCP lease ownership, DNS resolution, gateway reachability, TLS connectivity, or internet access. Compare this output with the separate libvirt DHCP lease inspection; static addresses may legitimately appear only in the guest-agent report. Actual DNS and internet validation still require an explicitly authorized disposable VM runtime test.

## Safety and evidence boundaries

- Local libvirt URIs only; remote URIs are rejected.
- A valid selected guest UUID is required.
- No shell is used; arguments are passed as an argv list.
- Only `guest-network-get-interfaces` is sent; no guest-agent mutation command is exposed.
- Invalid JSON, QEMU-agent errors, malformed rows, and invalid addresses are handled.
- Tests use mocked libvirt responses and do not claim a live Windows guest was queried.


## Patch 167: correlate guest addresses with DHCP leases

Windows Bridge adds a comparison action that takes fresh read-only snapshots from the selected guest's libvirt DHCP lease table and QEMU guest agent, then correlates them by MAC address. It distinguishes a matching guest IP and DHCP lease, an address mismatch, a guest interface without a matching DHCP lease (which may be statically configured), an interface without a usable MAC, and DHCP lease MACs not observed by the guest agent.

The comparison requires both reports to identify the same valid guest UUID. It does not mutate either report or any guest/host setting. This is snapshot correlation only: timing differences, stale leases, multiple interfaces, static addresses and guest-agent visibility can explain discrepancies. A match does not prove DNS, gateway reachability, TLS or internet access; those remain separate runtime checks.


## Patch 168: QEMU guest-agent health and capabilities

A separate Windows Bridge action sends the read-only `guest-info` command to the selected local guest. It reports the agent version and enabled supported-command names, including whether `guest-network-get-interfaces` is advertised and enabled. It rejects remote libvirt URIs, invalid UUIDs, malformed JSON and unexpected response structures. It does not invoke guest-exec, install/update the agent, or change guest state.

A successful response proves only that the QEMU guest agent answered this capability query at that moment. It does not prove the guest's network is healthy, that a specific command will succeed, or that DNS/internet works. The separate interface query and DHCP comparison remain distinct evidence sources.
