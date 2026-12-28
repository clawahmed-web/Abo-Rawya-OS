"""A recorded TLS handshake must be judged honestly and written down without addresses."""
import datetime
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from vm_tls_probe import (ATTENTION, EXPIRY_WARNING_DAYS, OK, UNKNOWN, judge_handshake,
                          judge_probes, report_lines)

TODAY = datetime.date(2026, 12, 28)


def record(**changes):
    base = {"kind": "tls", "host": "example.org", "protocol": "TLSv1.3",
            "hostname_matches": True,
            "certificate": {"subject": "CN=example.org", "issuer": "CN=Test CA",
                            "not_before": "2026-01-01", "not_after": "2027-06-01"},
            "error": None}
    base.update(changes)
    return base


class HandshakeTests(unittest.TestCase):
    def test_a_healthy_handshake_passes(self):
        verdict = judge_handshake(record(), TODAY)
        self.assertEqual(verdict["state"], OK)
        self.assertEqual(verdict["days_left"], (datetime.date(2027, 6, 1) - TODAY).days)

    def test_obsolete_protocol_needs_attention(self):
        verdict = judge_handshake(record(protocol="TLSv1"), TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertTrue(any("obsolete" in reason for reason in verdict["reasons"]))

    def test_hostname_mismatch_needs_attention(self):
        verdict = judge_handshake(record(hostname_matches=False), TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertTrue(any("does not match" in reason for reason in verdict["reasons"]))

    def test_unknown_hostname_match_is_unknown_not_ok(self):
        self.assertEqual(judge_handshake(record(hostname_matches=None), TODAY)["state"], UNKNOWN)

    def test_expired_certificate_needs_attention(self):
        verdict = judge_handshake(record(certificate={"not_after": "2026-12-01"}), TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertTrue(any("expired" in reason for reason in verdict["reasons"]))
        self.assertLess(verdict["days_left"], 0)

    def test_certificate_expiring_soon_needs_attention(self):
        soon = (TODAY + datetime.timedelta(days=EXPIRY_WARNING_DAYS)).isoformat()
        verdict = judge_handshake(record(certificate={"not_after": soon}), TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertEqual(verdict["days_left"], EXPIRY_WARNING_DAYS)

    def test_one_day_past_the_warning_is_ok(self):
        later = (TODAY + datetime.timedelta(days=EXPIRY_WARNING_DAYS + 1)).isoformat()
        self.assertEqual(judge_handshake(record(certificate={"not_after": later}), TODAY)["state"],
                         OK)

    def test_failed_handshake_keeps_the_error(self):
        verdict = judge_handshake(record(error="connection refused"), TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertIn("connection refused", verdict["reasons"][0])

    def test_missing_certificate_is_unknown(self):
        self.assertEqual(judge_handshake(record(certificate=None), TODAY)["state"], UNKNOWN)

    def test_missing_protocol_is_unknown(self):
        self.assertEqual(judge_handshake(record(protocol=""), TODAY)["state"], UNKNOWN)

    def test_bad_expiry_date_is_unknown(self):
        self.assertEqual(judge_handshake(record(certificate={"not_after": "soon"}), TODAY)["state"],
                         UNKNOWN)

    def test_missing_host_is_unknown(self):
        self.assertEqual(judge_handshake(record(host=""), TODAY)["state"], UNKNOWN)

    def test_non_mapping_record_is_refused(self):
        with self.assertRaises(ValueError):
            judge_handshake(["host"], TODAY)

    def test_long_error_is_truncated(self):
        verdict = judge_handshake(record(error="x" * 900), TODAY)
        self.assertLessEqual(len(verdict["reasons"][0]), 300 + 40)


class ProbeSetTests(unittest.TestCase):
    def test_gateway_dns_and_tls_together(self):
        verdict = judge_probes([{"kind": "gateway", "ok": True},
                                {"kind": "dns", "ok": True},
                                record()], TODAY)
        self.assertEqual(verdict["state"], OK)
        self.assertEqual([item["kind"] for item in verdict["probes"]],
                         ["gateway", "dns", "tls"])

    def test_one_failure_marks_the_set(self):
        verdict = judge_probes([{"kind": "gateway", "ok": True},
                                {"kind": "dns", "ok": False, "error": "SERVFAIL"}], TODAY)
        self.assertEqual(verdict["state"], ATTENTION)
        self.assertIn("SERVFAIL", verdict["probes"][1]["reasons"][0])

    def test_silent_probe_is_unknown(self):
        self.assertEqual(judge_probes([{"kind": "gateway"}], TODAY)["state"], UNKNOWN)

    def test_unrecognised_kind_is_unknown(self):
        self.assertEqual(judge_probes([{"kind": "ping"}], TODAY)["state"], UNKNOWN)

    def test_empty_set_is_unknown(self):
        self.assertEqual(judge_probes([], TODAY)["state"], UNKNOWN)

    def test_non_sequence_is_unknown(self):
        self.assertEqual(judge_probes({"kind": "tls"}, TODAY)["state"], UNKNOWN)


class ReportTests(unittest.TestCase):
    def test_report_has_no_addresses(self):
        verdict = judge_handshake(record(), TODAY)
        lines = report_lines(verdict)
        text = "\n".join(lines)
        self.assertIn("host: example.org", text)
        self.assertIn("protocol: TLSv1.3", text)
        self.assertNotIn("192.168", text)
        self.assertNotIn("52:54", text)

    def test_probe_lines_are_listed(self):
        verdict = judge_probes([{"kind": "gateway", "ok": True}], TODAY)
        self.assertIn("gateway: ok", report_lines(verdict))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            report_lines({"state": "fine"})


if __name__ == "__main__":
    unittest.main()
