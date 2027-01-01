"""What the source says about one program, read from `apt-cache policy` text."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import package_source
import package_states

POLICY_INSTALLED = """bash:
  Installed: 5.2.15-2
  Candidate: 5.2.15-2
  Version table:
 *** 5.2.15-2 500
        500 http://deb.debian.org/debian bookworm/main amd64 Packages
        100 /var/lib/dpkg/status
"""

POLICY_AVAILABLE = """htop:
  Installed: (none)
  Candidate: 3.2.1-1
  Version table:
     3.2.1-1 500
        500 http://deb.debian.org/debian bookworm/main amd64 Packages
"""

POLICY_NO_CANDIDATE = """somepkg:
  Installed: (none)
  Candidate: (none)
  Version table:
"""


class CommandTests(unittest.TestCase):
    def test_the_command_asks_the_policy_question(self):
        self.assertEqual(package_source.policy_command("htop"), ["apt-cache", "policy", "htop"])

    def test_the_name_is_trimmed(self):
        self.assertEqual(package_source.policy_command("  htop ")[-1], "htop")

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            package_source.policy_command("   ")


class ParseTests(unittest.TestCase):
    def test_an_installed_package_is_installed_with_its_version(self):
        facts = package_source.parse("bash", POLICY_INSTALLED)
        self.assertTrue(facts["installed"])
        self.assertEqual(facts["version"], "5.2.15-2")

    def test_an_installed_package_still_offers_its_candidate(self):
        facts = package_source.parse("bash", POLICY_INSTALLED)
        self.assertEqual(facts["candidate"], "5.2.15-2")

    def test_the_dpkg_status_line_is_not_called_a_source(self):
        facts = package_source.parse("bash", POLICY_INSTALLED)
        self.assertNotIn("dpkg/status", facts["source"])

    def test_a_candidate_package_is_available_from_a_repository(self):
        facts = package_source.parse("htop", POLICY_AVAILABLE)
        self.assertFalse(facts["installed"])
        self.assertEqual(facts["candidate"], "3.2.1-1")
        self.assertIn("deb.debian.org", facts["source"])

    def test_no_candidate_is_not_an_available_answer(self):
        facts = package_source.parse("somepkg", POLICY_NO_CANDIDATE)
        self.assertNotIn("candidate", facts)

    def test_a_name_the_source_never_mentioned_is_not_asked(self):
        facts = package_source.parse("ghost", "")
        self.assertFalse(facts["asked"])

    def test_another_packages_output_does_not_answer_for_this_one(self):
        facts = package_source.parse("htop", POLICY_INSTALLED)
        self.assertFalse(facts["asked"])

    def test_a_non_text_output_is_refused(self):
        with self.assertRaises(ValueError):
            package_source.parse("htop", None)


class StatesAgreeTests(unittest.TestCase):
    """The two modules must answer with one voice: the facts feed the five states."""

    def test_installed_text_reads_as_installed(self):
        row = package_states.classify("bash", package_source.facts_for_states("bash", POLICY_INSTALLED))
        self.assertEqual(row["state"], "installed")
        self.assertEqual(row["version"], "5.2.15-2")

    def test_a_real_candidate_reads_as_available(self):
        row = package_states.classify("htop", package_source.facts_for_states("htop", POLICY_AVAILABLE))
        self.assertEqual(row["state"], "available")
        self.assertEqual(row["candidate"], "3.2.1-1")

    def test_a_known_name_without_a_candidate_reads_as_missing(self):
        row = package_states.classify("somepkg", package_source.facts_for_states("somepkg", POLICY_NO_CANDIDATE))
        self.assertEqual(row["state"], "missing")

    def test_a_name_nobody_asked_about_reads_as_unknown(self):
        row = package_states.classify("ghost", package_source.facts_for_states("ghost", ""))
        self.assertEqual(row["state"], "unknown")

    def test_the_facts_carry_no_extra_keys(self):
        facts = package_source.facts_for_states("htop", POLICY_AVAILABLE)
        self.assertEqual(set(facts) - {"installed", "version", "candidate", "source"}, set())


if __name__ == "__main__":
    unittest.main()
