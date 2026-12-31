"""The active checks inside a Windows guest, and what each failure means."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import vm_net_checks as checks


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = checks.plan("192.168.122.1", "example.invalid")

    def test_the_three_checks_are_planned(self):
        self.assertEqual([item["check"] for item in self.plan["checks"]],
                         ["gateway", "dns", "tls"])

    def test_the_order_is_nearest_first(self):
        self.assertEqual(self.plan["order"], ["gateway", "dns", "tls"])

    def test_each_check_carries_a_command(self):
        self.assertTrue(all(item["command"] for item in self.plan["checks"]))

    def test_each_check_carries_an_expectation(self):
        self.assertTrue(all(item["expect"] for item in self.plan["checks"]))

    def test_each_check_carries_a_timeout(self):
        self.assertTrue(all(item["timeout_s"] > 0 for item in self.plan["checks"]))

    def test_the_gateway_command_uses_the_gateway(self):
        self.assertIn("192.168.122.1", self.plan["checks"][0]["command"])

    def test_the_dns_command_uses_the_name(self):
        self.assertIn("example.invalid", self.plan["checks"][1]["command"])

    def test_the_tls_command_uses_https(self):
        self.assertTrue(any("https://" in part for part in self.plan["checks"][2]["command"]))

    def test_a_missing_gateway_is_refused(self):
        with self.assertRaises(ValueError):
            checks.plan("", "example.invalid")

    def test_a_missing_name_is_refused(self):
        with self.assertRaises(ValueError):
            checks.plan("192.168.122.1", "  ")

    def test_the_plan_line_says_the_order(self):
        self.assertIn("البوابة", self.plan["line"])


class JudgeTests(unittest.TestCase):
    def test_all_three_ok_is_ok(self):
        answer = checks.judge({"gateway": "ok", "dns": "ok", "tls": "ok"})
        self.assertEqual(answer["state"], checks.OK)

    def test_all_three_ok_says_so(self):
        self.assertEqual(checks.judge({"gateway": "ok", "dns": "ok", "tls": "ok"})["line"],
                         checks.ALL_OK)

    def test_a_failed_gateway_blames_the_network(self):
        answer = checks.judge({"gateway": "failed", "dns": "ok", "tls": "ok"})
        self.assertEqual(answer["reason"], checks.NO_GATEWAY)

    def test_the_gateway_decides_first(self):
        answer = checks.judge({"gateway": "failed", "dns": "failed", "tls": "failed"})
        self.assertEqual(answer["decided_by"], checks.GATEWAY)

    def test_a_failed_dns_with_a_working_gateway_blames_the_resolver(self):
        answer = checks.judge({"gateway": "ok", "dns": "failed", "tls": "ok"})
        self.assertEqual(answer["reason"], checks.NO_DNS)

    def test_the_dns_decides_before_tls(self):
        answer = checks.judge({"gateway": "ok", "dns": "failed", "tls": "failed"})
        self.assertEqual(answer["decided_by"], checks.DNS)

    def test_a_failed_tls_after_both_work_blames_clock_or_certificate(self):
        answer = checks.judge({"gateway": "ok", "dns": "ok", "tls": "failed"})
        self.assertEqual(answer["reason"], checks.NO_TLS)

    def test_a_failed_check_makes_the_state_failed(self):
        self.assertEqual(checks.judge({"gateway": "ok", "dns": "ok", "tls": "failed"})["state"],
                         checks.FAILED)


class UnknownTests(unittest.TestCase):
    def test_a_check_that_did_not_run_is_unknown(self):
        answer = checks.judge({"gateway": "ok", "dns": "ok"})
        self.assertEqual(answer["state"], checks.UNKNOWN)

    def test_the_check_that_did_not_run_is_named(self):
        answer = checks.judge({"gateway": "ok", "dns": "ok"})
        self.assertIn("tls", answer["reason"])

    def test_nothing_run_is_unknown(self):
        self.assertEqual(checks.judge({})["state"], checks.UNKNOWN)

    def test_an_unrun_check_is_not_a_pass(self):
        self.assertNotEqual(checks.judge({"gateway": "ok", "dns": "ok"})["state"], checks.OK)

    def test_the_missing_checks_are_listed(self):
        self.assertEqual(checks.judge({"gateway": "ok"})["missing"], ["dns", "tls"])

    def test_an_unknown_gateway_stops_the_answer_there(self):
        answer = checks.judge({"gateway": "unknown", "dns": "ok", "tls": "ok"})
        self.assertEqual(answer["decided_by"], checks.GATEWAY)


class RefusalTests(unittest.TestCase):
    def test_results_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            checks.judge(["ok"])

    def test_a_result_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            checks.judge({"gateway": "maybe"})

    def test_an_extra_key_is_ignored(self):
        self.assertEqual(checks.judge({"gateway": "ok", "dns": "ok", "tls": "ok",
                                       "other": "ok"})["state"], checks.OK)

    def test_a_state_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            checks.describe("fine", "reason")


class SourceTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "vm_net_checks.py").read_text(encoding="utf-8")
        for name in ("import subprocess", "import socket", "os.system", "popen", "open("):
            self.assertNotIn(name, source)

    def test_the_checks_are_the_ones_named(self):
        self.assertEqual(checks.CHECKS, ("gateway", "dns", "tls"))


if __name__ == "__main__":
    unittest.main()
