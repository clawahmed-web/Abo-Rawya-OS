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
\n\n## Patch 164: inspect selected guest NIC definitions\n\nWindows Bridge can now inspect the selected local guest's current libvirt XML and list each attached NIC's interface type, source, model, MAC address and link-state declaration. The operation uses a validated guest UUID and local libvirt URI, runs `virsh dumpxml` only, and makes no guest or host changes. A declared NIC does not prove that Windows has a driver, that DHCP issued a lease, that DNS resolves, or that internet traffic works. A guest with no declared interfaces is reported explicitly.\n