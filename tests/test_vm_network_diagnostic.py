import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from vm_network_diagnostic import diagnose_guest_network, serialize_network_diagnostic, redact_network_diagnostic, parse_network_diagnostic_json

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
        self.assertTrue(encoded.endswith("\n"))
        self.assertEqual(json.loads(encoded),report)
        self.assertIn("واجهة",encoded)

    def test_privacy_redaction_masks_nested_uuid_mac_ipv4_and_ipv6_without_mutating_source(self):
        source={
            "uuid":UUID,
            "reports":{
                "dhcp_leases":{"leases":[{"mac":"52:54:00:12:34:56","ip":"192.168.122.10"}]},
                "guest_agent":{"interfaces":[{"addresses":[{"ip":"2001:db8:abcd:12::7"}]}]},
            },
            "state":"snapshots-collected",
        }
        redacted=redact_network_diagnostic(source)
        self.assertEqual(redacted["uuid"],"[REDACTED UUID]")
        lease=redacted["reports"]["dhcp_leases"]["leases"][0]
        self.assertEqual(lease["mac"],"[REDACTED MAC]")
        self.assertEqual(lease["ip"],"192.168.122.0/24")
        self.assertEqual(redacted["reports"]["guest_agent"]["interfaces"][0]["addresses"][0]["ip"],"2001:db8:abcd:12::/64")
        self.assertEqual(source["uuid"],UUID)
        self.assertEqual(source["reports"]["dhcp_leases"]["leases"][0]["ip"],"192.168.122.10")
        self.assertEqual(redacted["state"],source["state"])

    def test_privacy_redaction_masks_unparseable_address_fields(self):
        report=redact_network_diagnostic({"address":"not-an-ip","mac_address":"invalid"})
        self.assertEqual(report["address"],"[REDACTED]")
        self.assertEqual(report["mac_address"],"[REDACTED MAC]")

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


    def test_offline_parser_accepts_redacted_report_without_live_guest_data(self):
        import json
        report={"state":"snapshots-collected","reports":{"dhcp_leases":{"leases":[]}},
                "errors":{},"evidence_boundary":"Read-only snapshots only.",
                "uuid":"[REDACTED UUID]","correlation":None}
        parsed=parse_network_diagnostic_json(json.dumps(report).encode("utf-8"))
        self.assertEqual(parsed,report)

    def test_offline_parser_rejects_duplicate_keys_and_non_finite_numbers(self):
        with self.assertRaisesRegex(ValueError,"Duplicate JSON object key"):
            parse_network_diagnostic_json(b'{"state":"partial","state":"ok"}')
        payload=b'{"state":"partial","reports":{},"errors":{},"evidence_boundary":"x","metric":NaN}'
        with self.assertRaisesRegex(ValueError,"Non-finite JSON number"):
            parse_network_diagnostic_json(payload)

    def test_offline_parser_enforces_size_and_utf8_limits(self):
        with self.assertRaisesRegex(ValueError,"2 MiB"):
            parse_network_diagnostic_json(b" " * (2 * 1024 * 1024 + 1))
        with self.assertRaisesRegex(ValueError,"UTF-8 JSON"):
            parse_network_diagnostic_json(b"\\xff")

    def test_offline_parser_requires_diagnostic_object_shape(self):
        with self.assertRaisesRegex(ValueError,"root must be an object"):
            parse_network_diagnostic_json(b"[]")
        with self.assertRaisesRegex(ValueError,"reports field"):
            parse_network_diagnostic_json(b'{"state":"partial","reports":[],"errors":{},"evidence_boundary":"x"}')

if __name__ == "__main__":
    unittest.main()
