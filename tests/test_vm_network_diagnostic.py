import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from vm_network_diagnostic import diagnose_guest_network, serialize_network_diagnostic

UUID = "12345678-1234-1234-1234-123456789abc"
LEASES = {"uuid": UUID, "leases": [{"mac":"52:54:00:12:34:56","ip":"192.168.122.10"}]}
AGENT = {"uuid": UUID, "interfaces": [{"name":"eth0","mac":"52:54:00:12:34:56","addresses":[{"ip":"192.168.122.10"}]}]}
NICS = {"uuid": UUID, "interfaces": [{"mac":"52:54:00:12:34:56"}]}
CAPS = {"uuid": UUID, "version":"9.2.0", "command_count":3, "network_interfaces_supported":True}

class GuestNetworkDiagnosticTests(unittest.TestCase):
    def test_collects_four_sources_and_correlates_matching_snapshots(self):
        calls=[]
        def wrap(name, value):
            def run(uuid, uri):
                calls.append((name, uuid, uri))
                return value
            return run
        result=diagnose_guest_network(
            UUID, nic_inspector=wrap("nic",NICS),
            lease_inspector=wrap("lease",LEASES),
            agent_inspector=wrap("agent",AGENT),
            capability_inspector=wrap("capabilities",CAPS))
        self.assertEqual(len(calls),4)
        self.assertEqual(result["state"],"snapshots-collected")
        self.assertEqual(result["correlation"]["counts"]["matched"],1)
        self.assertEqual(result["reports"]["guest_agent_capabilities"]["version"],"9.2.0")
        self.assertIn("No DNS lookup",result["evidence_boundary"])

    def test_agent_unavailable_preserves_host_and_lease_evidence(self):
        def unavailable(*_):
            raise RuntimeError("agent is not responding")
        result=diagnose_guest_network(
            UUID, nic_inspector=lambda *_:NICS,
            lease_inspector=lambda *_:LEASES,
            agent_inspector=unavailable,
            capability_inspector=unavailable)
        self.assertEqual(result["state"],"partial")
        self.assertIn("libvirt_nics",result["reports"])
        self.assertIn("dhcp_leases",result["reports"])
        self.assertIn("guest_agent",result["errors"])
        self.assertIsNone(result["correlation"])

    def test_empty_lease_and_static_guest_address_are_not_failure(self):
        leases={"uuid":UUID,"leases":[]}
        result=diagnose_guest_network(
            UUID, nic_inspector=lambda *_:NICS,
            lease_inspector=lambda *_:leases,
            agent_inspector=lambda *_:AGENT,
            capability_inspector=lambda *_:CAPS)
        self.assertEqual(result["state"],"snapshots-collected")
        self.assertEqual(result["correlation"]["comparisons"][0]["status"],"no-dhcp-lease-for-mac")

    def test_rejects_invalid_uuid_before_running_inspectors(self):
        calls=[]
        def inspector(*_):
            calls.append(True)
            return {}
        with self.assertRaisesRegex(ValueError,"valid guest UUID"):
            diagnose_guest_network("not-a-uuid",nic_inspector=inspector,lease_inspector=inspector,agent_inspector=inspector,capability_inspector=inspector)
        self.assertEqual(calls,[])

    def test_rejects_remote_uri_before_running_inspectors(self):
        calls=[]
        def inspector(*_):
            calls.append(True)
            return {}
        with self.assertRaisesRegex(ValueError,"local libvirt"):
            diagnose_guest_network(UUID,"qemu+ssh://host/system",inspector,inspector,inspector,inspector)
        self.assertEqual(calls,[])

    def test_different_guest_reports_keep_raw_data_and_flag_correlation(self):
        other={"uuid":"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa","interfaces":[]}
        result=diagnose_guest_network(
            UUID, nic_inspector=lambda *_:NICS,
            lease_inspector=lambda *_:LEASES,
            agent_inspector=lambda *_:other,
            capability_inspector=lambda *_:CAPS)
        self.assertEqual(result["state"],"partial")
        self.assertIn("correlation",result["errors"])
        self.assertIsNone(result["correlation"])

    def test_export_is_valid_stable_utf8_json(self):
        import json
        report={"uuid":UUID,"state":"snapshots-collected","labels":["واجهة","guest"]}
        encoded=serialize_network_diagnostic(report)
        self.assertTrue(encoded.endswith("\\n"))
        self.assertEqual(json.loads(encoded),report)
        self.assertIn("واجهة",encoded)

    def test_export_rejects_non_object_and_non_finite_values(self):
        with self.assertRaisesRegex(ValueError,"report object"):
            serialize_network_diagnostic([])
        with self.assertRaisesRegex(ValueError,"cannot be exported"):
            serialize_network_diagnostic({"metric":float("nan")})

    def test_does_not_claim_network_connectivity(self):
        result=diagnose_guest_network(
            UUID, nic_inspector=lambda *_:NICS,
            lease_inspector=lambda *_:LEASES,
            agent_inspector=lambda *_:AGENT,
            capability_inspector=lambda *_:CAPS)
        self.assertNotIn("internet",result["state"])
        self.assertIn("internet test",result["evidence_boundary"])

if __name__ == "__main__":
    unittest.main()
