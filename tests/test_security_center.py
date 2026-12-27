"""The security screen must tell the truth and must never act on the machine.

Every test here works on files the test writes itself, so nothing reads the
real /var or the real systemd. The last test runs the collector over the units
that actually ship in `config/includes.chroot/etc/systemd/system`, so a future
patch that adds an unhardened root service turns the screen red here instead of
shipping.
"""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from security_center import (SIGNATURE_MAX_AGE_HOURS, collect, describe_report,
                             file_age_hours, parse_firewall, signature_state,
                             update_state)

UNITS = Path(__file__).resolve().parents[1] / "config/includes.chroot/etc/systemd/system"

HARDENED = """[Unit]
Description=probe
After=systemd-logind.service

[Service]
ExecStart=/usr/local/libexec/probe
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes

[Install]
WantedBy=graphical.target
"""

UNHARDENED = """[Service]
ExecStart=/usr/local/libexec/loose
"""

UFW_GOOD = """Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), disabled (routed)
New profiles: skip

To                         Action      From
--                         ------      ----
[ 1] 22/tcp                     ALLOW IN    Anywhere
[ 2] 5353/udp                   ALLOW IN    Anywhere
"""

UFW_OPEN = """Status: active
Default: allow (incoming), allow (outgoing), disabled (routed)
"""

UFW_OFF = """Status: inactive
"""


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def aged(path, hours, now):
    stamp = now - hours * 3600
    os.utime(path, (stamp, stamp))
    return path


class FileAgeTests(unittest.TestCase):
    def test_age_is_measured_in_hours(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "marker", "x"), 5, now)
            self.assertAlmostEqual(file_age_hours(path, now), 5.0, places=3)

    def test_missing_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                file_age_hours(Path(tmp) / "nope")

    def test_symbolic_link_is_refused(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            target = write(Path(tmp) / "real", "x")
            link = Path(tmp) / "link"
            link.symlink_to(target)
            with self.assertRaises(ValueError):
                file_age_hours(link, now)

    def test_future_timestamp_never_reports_negative_age(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "marker", "x"), -3, now)
            self.assertEqual(file_age_hours(path, now), 0.0)


class SignatureTests(unittest.TestCase):
    def test_fresh_rules_are_ok(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "daily.cvd", "rules"), 4, now)
            section = signature_state([path], now)
            self.assertEqual(section["state"], "ok")
            self.assertIn("4 hours", section["reasons"][0])

    def test_stale_rules_need_attention_and_say_the_age(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "daily.cvd", "rules"),
                        SIGNATURE_MAX_AGE_HOURS + 24, now)
            section = signature_state([path], now)
            self.assertEqual(section["state"], "attention")
            self.assertIn("hours old", section["reasons"][0])

    def test_newest_rule_file_wins(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            old = aged(write(Path(tmp) / "main.cvd", "rules"), 900, now)
            fresh = aged(write(Path(tmp) / "daily.cvd", "rules"), 2, now)
            section = signature_state([old, fresh], now)
            self.assertEqual(section["state"], "ok")

    def test_missing_rule_files_are_reported_not_hidden(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            section = signature_state([Path(tmp) / "gone.cvd"], now)
            self.assertEqual(section["state"], "attention")
            self.assertEqual(section["files"][0]["state"], "missing")

    def test_no_rule_file_configured_is_unknown(self):
        section = signature_state([], time.time())
        self.assertEqual(section["state"], "unknown")

    def test_too_many_rule_files_is_refused(self):
        with self.assertRaises(ValueError):
            signature_state(["a"] * 17, time.time())


class FirewallTests(unittest.TestCase):
    def test_active_deny_incoming_is_ok(self):
        section = parse_firewall(UFW_GOOD)
        self.assertEqual(section["state"], "ok")
        self.assertTrue(section["enabled"])
        self.assertEqual(section["rule_count"], 2)
        self.assertEqual(section["default_incoming"], "deny")

    def test_active_but_open_incoming_needs_attention(self):
        section = parse_firewall(UFW_OPEN)
        self.assertEqual(section["state"], "attention")
        self.assertTrue(any("incoming" in reason for reason in section["reasons"]))

    def test_inactive_firewall_needs_attention(self):
        section = parse_firewall(UFW_OFF)
        self.assertEqual(section["state"], "attention")
        self.assertFalse(section["enabled"])

    def test_empty_rule_set_is_unknown(self):
        self.assertEqual(parse_firewall("")["state"], "unknown")
        self.assertEqual(parse_firewall("   \n")["state"], "unknown")

    def test_text_without_status_line_is_unknown(self):
        self.assertEqual(parse_firewall("[ 1] 22/tcp ALLOW IN Anywhere")["state"], "unknown")

    def test_non_text_rule_set_is_refused(self):
        with self.assertRaises(ValueError):
            parse_firewall(["Status: active"])

    def test_oversized_rule_set_is_refused(self):
        with self.assertRaises(ValueError):
            parse_firewall("Status: active\n" + ("x" * (129 * 1024)))

    def test_too_many_rules_is_refused(self):
        text = "Status: active\nDefault: deny (incoming), allow (outgoing)\n"
        text += "\n".join("[ {}] 22/tcp ALLOW IN Anywhere".format(i) for i in range(2001))
        with self.assertRaises(ValueError):
            parse_firewall(text)


class UpdateTests(unittest.TestCase):
    def test_recent_update_is_ok(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "last-update", "ok"), 20, now)
            self.assertEqual(update_state(path, now)["state"], "ok")

    def test_old_update_needs_attention(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            path = aged(write(Path(tmp) / "last-update", "ok"), 24 * 30, now)
            section = update_state(path, now)
            self.assertEqual(section["state"], "attention")
            self.assertIn("hours ago", section["reasons"][0])

    def test_unreadable_update_time_is_unknown_with_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            section = update_state(Path(tmp) / "missing", time.time())
            self.assertEqual(section["state"], "unknown")
            self.assertTrue(section["reasons"][0])


class CollectTests(unittest.TestCase):
    def build(self, units_text=HARDENED, firewall=UFW_GOOD, signature_age=3, update_age=20):
        now = time.time()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        units = root / "units"
        units.mkdir()
        write(units / "probe.service", units_text)
        rules = aged(write(root / "daily.cvd", "rules"), signature_age, now)
        marker = aged(write(root / "last-update", "ok"), update_age, now)
        return collect(units_dir=units, signature_paths=[rules], firewall_text=firewall,
                       update_marker=marker, now=now)

    def test_everything_in_order_is_ok(self):
        report = self.build()
        self.assertEqual(report["state"], "ok")
        self.assertEqual(set(report["sections"]),
                         {"services", "antivirus", "firewall", "updates"})
        self.assertIn("in order", describe_report(report))

    def test_one_bad_section_names_that_section(self):
        report = self.build(firewall=UFW_OFF)
        self.assertEqual(report["state"], "attention")
        self.assertEqual(report["attention"], ["firewall"])
        self.assertIn("firewall", describe_report(report))

    def test_unhardened_root_service_needs_attention(self):
        report = self.build(units_text=UNHARDENED)
        self.assertEqual(report["sections"]["services"]["state"], "attention")
        self.assertTrue(any("root" in reason
                            for reason in report["sections"]["services"]["reasons"]))

    def test_missing_inputs_are_unknown_never_ok(self):
        report = collect()
        self.assertEqual(report["state"], "unknown")
        self.assertEqual(report["sections"]["services"]["state"], "unknown")
        self.assertEqual(report["sections"]["updates"]["state"], "unknown")
        self.assertIn("unknown", describe_report(report))

    def test_report_always_carries_a_reason_per_section(self):
        report = self.build()
        for name, section in report["sections"].items():
            self.assertTrue(section["reasons"], "{} has no reason".format(name))

    def test_shipped_units_pass_the_screen(self):
        if not UNITS.is_dir():
            self.skipTest("the shipped unit directory is not in this checkout")
        report = collect(units_dir=UNITS, firewall_text=UFW_GOOD)
        self.assertEqual(report["sections"]["services"]["state"], "ok",
                         report["sections"]["services"]["reasons"])

    def test_describe_refuses_a_foreign_object(self):
        with self.assertRaises(ValueError):
            describe_report({"state": "ok"})
        with self.assertRaises(ValueError):
            describe_report({"state": "weird", "sections": {
                "services": {"state": "ok"}, "antivirus": {"state": "ok"},
                "firewall": {"state": "ok"}, "updates": {"state": "ok"}}})


if __name__ == "__main__":
    unittest.main()
