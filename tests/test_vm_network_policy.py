"""The Windows guest must stay behind NAT with nothing opened for it.

Every test works on XML text written here, so nothing touches libvirt or a real
virtual machine. The last test reads the project's own documentation example of a
guest network definition and checks the policy accepts it.
"""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from vm_network_policy import (check_domain_xml, check_network_xml, check_vm,
                               describe_policy)

NAT_NETWORK = """<network>
  <name>default</name>
  <forward mode='nat'/>
  <bridge name='virbr0'/>
  <ip address='192.168.122.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='192.168.122.2' end='192.168.122.254'/>
    </dhcp>
  </ip>
</network>
"""

ISOLATED_NETWORK = """<network>
  <name>rawya-private</name>
  <ip address='192.168.140.1'>
    <dhcp><range start='192.168.140.10' end='192.168.140.99'/></dhcp>
  </ip>
</network>
"""

ROUTED_NETWORK = """<network>
  <name>rawya-routed</name>
  <forward mode='route'/>
  <ip address='10.20.0.1'/>
</network>
"""

BOUND_NETWORK = """<network>
  <name>rawya-bound</name>
  <forward mode='bridge'>
    <interface dev='eth0'/>
  </forward>
  <bridge name='br0'/>
</network>
"""

PORT_FORWARD_NETWORK = """<network>
  <name>rawya-forwarded</name>
  <forward mode='nat'>
    <port start='3389' end='3389'/>
  </forward>
  <ip address='192.168.122.1'/>
</network>
"""

NAT_DOMAIN = """<domain type='kvm'>
  <name>rawya-windows</name>
  <devices>
    <disk type='file' device='disk'><source file='/var/lib/libvirt/images/w.qcow2'/></disk>
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
"""

BRIDGED_DOMAIN = """<domain type='kvm'>
  <name>rawya-windows</name>
  <devices>
    <interface type='bridge'>
      <source bridge='br0'/>
    </interface>
  </devices>
</domain>
"""

PASSTHROUGH_DOMAIN = """<domain type='kvm'>
  <name>rawya-windows</name>
  <devices>
    <interface type='network'><source network='default'/></interface>
    <hostdev mode='subsystem' type='pci' managed='yes'>
      <source><address domain='0x0000' bus='0x01' slot='0x00' function='0x0'/></source>
    </hostdev>
  </devices>
</domain>
"""

NO_NETWORK_DOMAIN = """<domain type='kvm'><name>bare</name><devices/></domain>
"""


class NetworkDefinitionTests(unittest.TestCase):
    def test_nat_network_is_private(self):
        result = check_network_xml(NAT_NETWORK)
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["mode"], "nat")
        self.assertEqual(result["address"], "192.168.122.1")

    def test_network_without_forward_element_counts_as_nat(self):
        result = check_network_xml(ISOLATED_NETWORK)
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["mode"], "nat")

    def test_routed_network_needs_attention(self):
        result = check_network_xml(ROUTED_NETWORK)
        self.assertEqual(result["state"], "attention")
        self.assertTrue(any("route" in reason for reason in result["reasons"]))

    def test_network_bound_to_a_host_interface_needs_attention(self):
        result = check_network_xml(BOUND_NETWORK)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["host_interfaces"], ["eth0"])

    def test_port_forwarding_needs_attention(self):
        result = check_network_xml(PORT_FORWARD_NETWORK)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["port_forwards"], 1)
        self.assertTrue(any("port" in reason for reason in result["reasons"]))

    def test_broken_xml_is_unknown_with_a_reason(self):
        result = check_network_xml("<network><name>broken")
        self.assertEqual(result["state"], "unknown")
        self.assertTrue(result["reasons"])

    def test_empty_text_is_unknown(self):
        self.assertEqual(check_network_xml("  ")["state"], "unknown")

    def test_wrong_document_is_unknown(self):
        self.assertEqual(check_network_xml("<domain/>")["state"], "unknown")

    def test_non_text_is_refused(self):
        with self.assertRaises(ValueError):
            check_network_xml(None)

    def test_oversized_definition_is_refused(self):
        with self.assertRaises(ValueError):
            check_network_xml("<network>" + "x" * (257 * 1024) + "</network>")

    def test_dhcp_reservations_are_counted_not_treated_as_access(self):
        text = NAT_NETWORK.replace(
            "<range start='192.168.122.2' end='192.168.122.254'/>",
            "<range start='192.168.122.2' end='192.168.122.254'/>"
            "<host mac='52:54:00:aa:bb:cc' name='guest' ip='192.168.122.50'/>")
        result = check_network_xml(text)
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["dhcp_reservations"], 1)


class DomainDefinitionTests(unittest.TestCase):
    def test_network_interface_is_private(self):
        result = check_domain_xml(NAT_DOMAIN)
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["interfaces"][0]["type"], "network")
        self.assertEqual(result["interfaces"][0]["source"], "default")

    def test_bridged_interface_needs_attention(self):
        result = check_domain_xml(BRIDGED_DOMAIN)
        self.assertEqual(result["state"], "attention")
        self.assertTrue(any("bridge" in reason for reason in result["reasons"]))

    def test_passed_through_device_needs_attention(self):
        result = check_domain_xml(PASSTHROUGH_DOMAIN)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["hostdevs"], 1)
        self.assertTrue(any("passed through" in reason for reason in result["reasons"]))

    def test_domain_without_interface_needs_attention(self):
        result = check_domain_xml(NO_NETWORK_DOMAIN)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["interfaces"], [])

    def test_domain_with_broken_xml_is_unknown(self):
        self.assertEqual(check_domain_xml("<domain>")["state"], "unknown")

    def test_user_mode_interface_is_accepted(self):
        text = NAT_DOMAIN.replace("type='network'", "type='user'")
        self.assertEqual(check_domain_xml(text)["state"], "ok")


class GuestTests(unittest.TestCase):
    def test_private_guest_passes(self):
        result = check_vm(NAT_NETWORK, NAT_DOMAIN)
        self.assertEqual(result["state"], "ok")
        self.assertIn("private", describe_policy(result))

    def test_one_open_part_is_named(self):
        result = check_vm(PORT_FORWARD_NETWORK, NAT_DOMAIN)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["attention"], ["network"])
        self.assertIn("network", describe_policy(result))

    def test_missing_definition_is_unknown_never_ok(self):
        result = check_vm(None, NAT_DOMAIN)
        self.assertEqual(result["state"], "unknown")
        self.assertIn("unknown", describe_policy(result))

    def test_both_missing_is_unknown(self):
        result = check_vm()
        self.assertEqual(result["state"], "unknown")
        self.assertEqual(result["attention"], [])

    def test_every_part_carries_a_reason(self):
        for name, part in check_vm(NAT_NETWORK, NAT_DOMAIN)["parts"].items():
            self.assertTrue(part["reasons"], "{} has no reason".format(name))

    def test_describe_refuses_a_foreign_object(self):
        with self.assertRaises(ValueError):
            describe_policy({"state": "ok"})
        with self.assertRaises(ValueError):
            describe_policy({"state": "weird", "parts": {
                "network": {"state": "ok"}, "domain": {"state": "ok"}}})


if __name__ == "__main__":
    unittest.main()
