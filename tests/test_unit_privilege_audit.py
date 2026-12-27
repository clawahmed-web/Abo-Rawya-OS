"""The project's own service units must never run as root without hardening.

The last test in this file runs the audit over the units that actually ship in
`config/includes.chroot/etc/systemd/system`, so a future patch that adds an
unhardened root service fails here instead of shipping.
"""
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from unit_privilege_audit import (REQUIRED_HARDENING, audit_directory, audit_unit,
                                  describe_unit_audit, parse_unit)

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


def variant(**changes):
    text = HARDENED
    for key, value in changes.items():
        if value is None:
            text = "\n".join(line for line in text.splitlines() if not line.startswith(key + "="))
        else:
            text = text.replace(key + "=yes", key + "=" + value).replace(
                key + "=strict", key + "=" + value)
        text = text if text.endswith("\n") else text + "\n"
    return text


class ParseTests(unittest.TestCase):
    def test_sections_and_known_keys_are_read(self):
        sections = parse_unit(HARDENED)
        self.assertIn("Service", sections)
        self.assertEqual(sections["Service"]["ExecStart"], "/usr/local/libexec/probe")
        self.assertEqual(sections["Service"]["ProtectSystem"], "strict")

    def test_a_unit_without_a_service_section_is_refused(self):
        with self.assertRaises(ValueError):
            parse_unit("[Unit]\nDescription=x\n")

    def test_empty_oversized_and_unsectioned_units_are_refused(self):
        for text in ("", "   ", "ExecStart=/bin/true\n", "[Service]\nnot a key value\n"):
            with self.assertRaises(ValueError):
                parse_unit(text)
        with self.assertRaises(ValueError):
            parse_unit("[Service]\nExecStart=/bin/true\n#" + "x" * (64 * 1024))

    def test_comments_and_blank_lines_are_ignored(self):
        sections = parse_unit("# a comment\n\n[Service]\nExecStart=/bin/true\n\n")
        self.assertEqual(sections["Service"]["ExecStart"], "/bin/true")


class AuditTests(unittest.TestCase):
    def test_a_hardened_root_unit_passes(self):
        result = audit_unit("probe.service", HARDENED)
        self.assertEqual(result["state"], "root-hardened")
        self.assertEqual(result["missing_hardening"], [])
        self.assertEqual(result["user"], "root")

    def test_a_root_unit_missing_hardening_is_flagged_with_what_is_missing(self):
        text = variant(NoNewPrivileges=None, PrivateTmp=None)
        result = audit_unit("loose.service", text)
        self.assertEqual(result["state"], "root-unhardened")
        self.assertEqual(sorted(result["missing_hardening"]), ["NoNewPrivileges", "PrivateTmp"])
        self.assertIn("root", " ".join(result["reasons"]))

    def test_a_weakened_protect_system_is_flagged(self):
        result = audit_unit("weak.service", variant(ProtectSystem="yes"))
        self.assertIn("ProtectSystem", result["missing_hardening"])

    def test_a_dedicated_user_is_reported_separately(self):
        text = HARDENED.replace("ExecStart=/usr/local/libexec/probe",
                                "ExecStart=/usr/local/libexec/probe\nUser=rawya")
        result = audit_unit("user.service", text)
        self.assertEqual(result["state"], "dedicated-user")
        self.assertEqual(result["user"], "rawya")

    def test_a_unit_without_execstart_is_invalid(self):
        text = "\n".join(line for line in HARDENED.splitlines()
                         if not line.startswith("ExecStart=")) + "\n"
        result = audit_unit("broken.service", text)
        self.assertEqual(result["state"], "invalid")
        self.assertIn("ExecStart", " ".join(result["reasons"]))

    def test_a_read_only_home_is_accepted_with_a_note(self):
        result = audit_unit("probe.service", variant(ProtectHome="read-only"))
        self.assertEqual(result["state"], "root-hardened")
        self.assertIn("read-only", " ".join(result["notes"]))

    def test_the_opt_in_condition_is_reported(self):
        text = HARDENED.replace("After=systemd-logind.service",
                                "After=systemd-logind.service\nConditionKernelCommandLine=rawya.probe=1")
        self.assertTrue(audit_unit("probe.service", text)["opt_in"])

    def test_a_bad_name_is_refused(self):
        for name in ("", "x" * 200, 7, None):
            with self.assertRaises(ValueError):
                audit_unit(name, HARDENED)


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name)

    def test_a_directory_is_summarised(self):
        (self.root / "good.service").write_text(HARDENED, encoding="utf-8")
        (self.root / "loose.service").write_text(variant(ProtectHome=None), encoding="utf-8")
        result = audit_directory(self.root)
        self.assertEqual(result["state"], "attention")
        self.assertEqual(result["counts"]["root-hardened"], 1)
        self.assertEqual(result["counts"]["root-unhardened"], 1)
        self.assertIn("need attention", describe_unit_audit(result))

    def test_an_unreadable_unit_is_reported_not_raised(self):
        (self.root / "bad.service").write_bytes(b"\xff\xfe\x00bad")
        result = audit_directory(self.root)
        self.assertEqual(result["units"][0]["state"], "unreadable")

    def test_a_symlinked_unit_is_skipped(self):
        real = self.root / "real.service"
        real.write_text(HARDENED, encoding="utf-8")
        (self.root / "link.service").symlink_to(real)
        result = audit_directory(self.root)
        self.assertEqual([unit["unit"] for unit in result["units"]], ["real.service"])

    def test_a_missing_directory_or_a_file_is_refused(self):
        with self.assertRaises(ValueError):
            audit_directory(self.root / "nope")
        (self.root / "file.service").write_text(HARDENED, encoding="utf-8")
        with self.assertRaises(ValueError):
            audit_directory(self.root / "file.service")

    def test_describe_refuses_a_foreign_result(self):
        with self.assertRaises(ValueError):
            describe_unit_audit({"counts": {}})
        self.assertIn("No service units", describe_unit_audit({"units": [], "counts": {}}))


class ShippedUnitsTests(unittest.TestCase):
    """The units this project actually ships must be hardened if they run as root."""

    def test_every_shipped_unit_is_hardened_or_runs_as_a_dedicated_user(self):
        root = Path(__file__).resolve().parents[1] / "config/includes.chroot/etc/systemd/system"
        result = audit_directory(root)
        offenders = [unit for unit in result["units"]
                     if unit["state"] in ("root-unhardened", "invalid", "unreadable")]
        self.assertEqual(offenders, [],
                         "these shipped units run as root without the required hardening: {}".format(
                             [(unit["unit"], unit["missing_hardening"]) for unit in offenders]))
        for unit in result["units"]:
            if unit["state"] == "root-hardened":
                self.assertEqual(sorted(unit["missing_hardening"]), [])


if __name__ == "__main__":
    unittest.main()
