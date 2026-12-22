import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from vm_network_diagnostic import diagnose_guest_network, serialize_network_diagnostic, redact_network_diagnostic, parse_network_diagnostic_json, compare_saved_network_diagnostics, serialize_saved_network_comparison, parse_saved_network_comparison_json, audit_network_diagnostic_privacy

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
            parse_network_diagnostic_json(b"\xff")

    def test_offline_parser_requires_diagnostic_object_shape(self):
        with self.assertRaisesRegex(ValueError,"root must be an object"):
            parse_network_diagnostic_json(b"[]")
        with self.assertRaisesRegex(ValueError,"reports field"):
            parse_network_diagnostic_json(b'{"state":"partial","reports":[],"errors":{},"evidence_boundary":"x"}')


    def test_offline_comparison_reports_source_and_error_category_changes(self):
        before={"uuid":UUID,"state":"partial","reports":{"libvirt_nics":{},"dhcp_leases":{}},
                "errors":{"guest_agent":"offline"},"correlation":{"counts":{"matched":1,"unmatched":0}}}
        after={"uuid":UUID,"state":"snapshots-collected","reports":{"libvirt_nics":{},"dhcp_leases":{},"guest_agent":{}},
               "errors":{},"correlation":{"counts":{"matched":2,"unmatched":0}}}
        result=compare_saved_network_diagnostics(before,after)
        self.assertEqual(result["identity"],"same-guest")
        self.assertEqual(result["sources_added"],["guest_agent"])
        self.assertEqual(result["sources_removed"],[])
        self.assertEqual(result["error_categories_removed"],["guest_agent"])
        self.assertEqual(result["correlation_counts_before"]["matched"],1)
        self.assertEqual(result["correlation_counts_after"]["matched"],2)
        self.assertIn("no live VM",result["comparison_boundary"])

    def test_offline_comparison_does_not_assume_redacted_reports_are_same_guest(self):
        before={"uuid":"[REDACTED UUID]","state":"partial","reports":{},"errors":{}}
        after={"uuid":"[REDACTED UUID]","state":"partial","reports":{},"errors":{}}
        result=compare_saved_network_diagnostics(before,after)
        self.assertEqual(result["identity"],"unknown-or-redacted")

    def test_offline_comparison_flags_different_guest_uuids(self):
        before={"uuid":UUID,"state":"partial","reports":{},"errors":{}}
        after={"uuid":"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa","state":"partial","reports":{},"errors":{}}
        self.assertEqual(compare_saved_network_diagnostics(before,after)["identity"],"different-guests")

    def test_offline_comparison_rejects_invalid_report_envelopes(self):
        with self.assertRaisesRegex(ValueError,"invalid envelope"):
            compare_saved_network_diagnostics({"state":"partial","reports":[],"errors":{}},
                                              {"state":"partial","reports":{},"errors":{}})

    def test_offline_comparison_export_is_stable_and_contains_only_summary_metadata(self):
        import json
        result=compare_saved_network_diagnostics(
            {"uuid":UUID,"state":"partial","reports":{"libvirt_nics":{}},"errors":{}},
            {"uuid":UUID,"state":"snapshots-collected","reports":{"libvirt_nics":{},"dhcp_leases":{}},"errors":{}},
        )
        encoded=serialize_saved_network_comparison(result)
        parsed=json.loads(encoded)
        self.assertTrue(encoded.endswith("\n"))
        self.assertEqual(parsed["schema"],"abo-rawya.network-comparison.v1")
        self.assertEqual(parsed["identity"],"same-guest")
        self.assertNotIn("uuid",parsed)
        self.assertNotIn("192.168",encoded)
        self.assertEqual(encoded,serialize_saved_network_comparison(result))

    def test_offline_comparison_export_rejects_invalid_counts_and_identity(self):
        base={"identity":"same-guest","before_state":"partial","after_state":"partial",
              "sources_added":[],"sources_removed":[],"error_categories_added":[],
              "error_categories_removed":[],"correlation_counts_before":{"matched":1},
              "correlation_counts_after":{"matched":0},"comparison_boundary":"offline"}
        invalid=dict(base);invalid["correlation_counts_before"]={"matched":True}
        with self.assertRaisesRegex(ValueError,"non-negative integers"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["identity"]="maybe-same"
        with self.assertRaisesRegex(ValueError,"identity"):
            serialize_saved_network_comparison(invalid)



    def test_saved_comparison_parser_round_trips_exported_summary(self):
        result=compare_saved_network_diagnostics(
            {"uuid":UUID,"state":"partial","reports":{"libvirt_nics":{}},"errors":{"agent":"offline"}},
            {"uuid":UUID,"state":"snapshots-collected","reports":{"libvirt_nics":{},"dhcp_leases":{}},"errors":{}},
        )
        encoded=serialize_saved_network_comparison(result)
        parsed=parse_saved_network_comparison_json(encoded.encode("utf-8"))
        self.assertEqual(parsed["schema"],"abo-rawya.network-comparison.v1")
        self.assertEqual(parsed["identity"],"same-guest")
        self.assertEqual(parsed["sources_added"],["dhcp_leases"])
        self.assertEqual(parsed["error_categories_removed"],["agent"])
        self.assertNotIn("uuid",parsed)

    def test_saved_comparison_parser_rejects_duplicate_keys_and_nonfinite_values(self):
        import json
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            parse_saved_network_comparison_json(b'{"schema":"x","schema":"y"}')
        result=compare_saved_network_diagnostics(
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
        )
        invalid=json.loads(serialize_saved_network_comparison(result))
        invalid["correlation_counts_before"]={"matched":float("nan")}
        payload=json.dumps(invalid).encode("utf-8")
        with self.assertRaisesRegex(ValueError,"Non-finite"):
            parse_saved_network_comparison_json(payload)

    def test_saved_comparison_parser_rejects_wrong_schema_extra_fields_and_limits(self):
        import json
        valid=json.loads(serialize_saved_network_comparison(compare_saved_network_diagnostics(
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
        )))
        invalid=dict(valid);invalid["schema"]="abo-rawya.network-comparison.v2"
        with self.assertRaisesRegex(ValueError,"Unsupported"):
            parse_saved_network_comparison_json(json.dumps(invalid))
        invalid=dict(valid);invalid["guest_uuid"]="secret"
        with self.assertRaisesRegex(ValueError,"fields"):
            parse_saved_network_comparison_json(json.dumps(invalid))
        with self.assertRaisesRegex(ValueError,"2 MiB"):
            parse_saved_network_comparison_json(b"{}",max_bytes=1)
        invalid=dict(valid);invalid["correlation_counts_before"]={"matched":float("nan")}
        with self.assertRaisesRegex(ValueError,"Non-finite"):
            parse_saved_network_comparison_json(json.dumps(invalid))
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            parse_saved_network_comparison_json(b'{"schema":"x","schema":"y"}')
        with self.assertRaisesRegex(ValueError,"UTF-8"):
            parse_saved_network_comparison_json(bytes([255]))

    def test_saved_comparison_parser_rejects_unencodable_and_escaped_surrogates(self):
        import json
        with self.assertRaisesRegex(ValueError,"UTF-8 JSON"):
            parse_saved_network_comparison_json('{"schema":"bad"}'+chr(0xD800))
        result=compare_saved_network_diagnostics(
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
            {"uuid":UUID,"state":"partial","reports":{},"errors":{}},
        )
        invalid=json.loads(serialize_saved_network_comparison(result))
        invalid["sources_added"]=[chr(0xD800)]
        with self.assertRaisesRegex(ValueError,"UTF-8 string|invalid category"):
            parse_saved_network_comparison_json(json.dumps(invalid))

    def test_saved_comparison_parser_requires_positive_integer_byte_limit(self):
        for limit in (0,-1,True,1.5,"1024"):
            with self.subTest(limit=limit):
                with self.assertRaisesRegex(ValueError,"positive integer"):
                    parse_saved_network_comparison_json(b"{}",max_bytes=limit)


    def test_offline_comparison_rejects_untrusted_metadata_keys_and_unicode(self):
        base={"uuid":UUID,"state":"partial","reports":{},"errors":{}}
        invalid=dict(base);invalid["reports"]={1:"unexpected"}
        with self.assertRaisesRegex(ValueError,"keys are invalid"):
            compare_saved_network_diagnostics(invalid,base)
        invalid=dict(base);invalid["errors"]={chr(0xD800):"bad"}
        with self.assertRaisesRegex(ValueError,"keys are invalid"):
            compare_saved_network_diagnostics(invalid,base)
        invalid=dict(base);invalid["state"]=chr(0xD800)
        with self.assertRaisesRegex(ValueError,"bounded UTF-8"):
            compare_saved_network_diagnostics(invalid,base)
        invalid=dict(base);invalid["correlation"]={"counts":{"matched":-1}}
        with self.assertRaisesRegex(ValueError,"correlation counts"):
            compare_saved_network_diagnostics(invalid,base)
        invalid=dict(base);invalid["correlation"]={"counts":{"matched":True}}
        with self.assertRaisesRegex(ValueError,"correlation counts"):
            compare_saved_network_diagnostics(invalid,base)

    def test_offline_comparison_rejects_unbounded_metadata(self):
        base={"uuid":UUID,"state":"partial","reports":{},"errors":{}}
        invalid=dict(base);invalid["state"]="x"*513
        with self.assertRaisesRegex(ValueError,"bounded UTF-8"):
            compare_saved_network_diagnostics(invalid,base)
        invalid=dict(base);invalid["reports"]={"source_{}".format(i):{} for i in range(257)}
        with self.assertRaisesRegex(ValueError,"keys are invalid"):
            compare_saved_network_diagnostics(invalid,base)

    def test_offline_comparison_serializer_enforces_parser_limits(self):
        base={"identity":"same-guest","before_state":"partial","after_state":"partial",
              "sources_added":["guest_agent"],"sources_removed":[],
              "error_categories_added":[],"error_categories_removed":[],
              "correlation_counts_before":{"matched":1},"correlation_counts_after":{"matched":2},
              "comparison_boundary":"offline"}
        invalid=dict(base);invalid["before_state"]="x"*513
        with self.assertRaisesRegex(ValueError,"bounded UTF-8"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["sources_added"]=["x"*129]
        with self.assertRaisesRegex(ValueError,"invalid category"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["sources_added"]=[chr(0xD800)]
        with self.assertRaisesRegex(ValueError,"invalid category"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["sources_added"]=["duplicate","duplicate"]
        with self.assertRaisesRegex(ValueError,"duplicate categories"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["sources_added"]=["source_{}".format(i) for i in range(257)]
        with self.assertRaisesRegex(ValueError,"bounded list"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["correlation_counts_before"]={"count_{}".format(i):i for i in range(129)}
        with self.assertRaisesRegex(ValueError,"bounded object"):
            serialize_saved_network_comparison(invalid)
        invalid=dict(base);invalid["correlation_counts_before"]={chr(0xD800):1}
        with self.assertRaisesRegex(ValueError,"invalid counts"):
            serialize_saved_network_comparison(invalid)

    def test_offline_comparison_serializer_output_is_accepted_by_strict_parser(self):
        base={"identity":"same-guest","before_state":"partial","after_state":"complete",
              "sources_added":["guest_agent","dhcp_leases"],"sources_removed":[],
              "error_categories_added":[],"error_categories_removed":["guest_agent"],
              "correlation_counts_before":{"matched":1},"correlation_counts_after":{"matched":2},
              "comparison_boundary":"Offline only"}
        encoded=serialize_saved_network_comparison(base)
        self.assertEqual(parse_saved_network_comparison_json(encoded),parse_saved_network_comparison_json(encoded.encode("utf-8")))


    def test_privacy_audit_finds_identifiers_in_free_text_without_returning_values(self):
        report = {
            "uuid": UUID,
            "errors": {
                "guest_agent": "failed for 52:54:00:12:34:56 at 192.168.122.10",
                "details": "peer 2001:db8::1 could not be reached",
            },
            "version": "9.2.0",
        }
        result = audit_network_diagnostic_privacy(report)
        kinds = {item["type"] for item in result["findings"]}
        self.assertEqual(kinds, {"uuid", "mac", "ipv4", "ipv6"})
        rendered = repr(result)
        for secret in (UUID, "52:54:00:12:34:56", "192.168.122.10", "2001:db8::1"):
            self.assertNotIn(secret, rendered)
        self.assertFalse(result["truncated"])
        self.assertIn("no values are returned", result["boundary"])

    def test_privacy_audit_ignores_invalid_ip_and_reports_bounded_traversal(self):
        report = {"message": "not an address 999.999.999.999", "nested": [{"ok": True}]}
        result = audit_network_diagnostic_privacy(report, max_nodes=2)
        self.assertEqual(result["finding_count"], 0)
        self.assertTrue(result["truncated"])
        for limits in ((0, 32), (10, 0), (True, 32), (10, False)):
            with self.subTest(limits=limits):
                with self.assertRaisesRegex(ValueError, "positive integers"):
                    audit_network_diagnostic_privacy(report, *limits)


if __name__ == "__main__":
    unittest.main()
