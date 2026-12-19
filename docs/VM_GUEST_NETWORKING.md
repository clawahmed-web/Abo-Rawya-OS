# VM guest networking

Patch 160 adds one virtual Ethernet interface to newly generated libvirt Windows guest XML:

- libvirt network: `default` (the standard NAT network)
- NIC model: `e1000e`, chosen for broad guest-driver availability
- link state: `up`
- no host bridge, physical interface passthrough, or direct LAN exposure is configured.

This is a definition-time change only. It does not create, start, enable, or repair the libvirt `default` network. The host must have libvirt's default NAT network installed and active; otherwise libvirt may reject guest startup or the guest may have no connectivity. Existing guests are not modified. Actual DHCP, DNS, internet access, firewall behavior, and Windows driver operation still require a disposable VM boot test. Do not report internet as working based on XML or unit tests.
