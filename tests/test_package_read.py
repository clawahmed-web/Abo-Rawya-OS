"""Asking the machine about a list of programs, with a runner the test supplies."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import package_read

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

TEXTS = {"bash": POLICY_INSTALLED, "htop": POLICY_AVAILABLE, "somepkg": POLICY_NO_CANDIDATE}


def runner_for(texts, code=0):
    calls = []

    def runner(argv):
        calls.append(list(argv))
        name = argv[-1]
        return (code, texts.get(name, ""), "")

    runner.calls = calls
    return runner


class ReadOneTests(unittest.TestCase):
    def test_an_installed_package_reads_installed(self):
        row = package_read.read_one("bash", runner_for(TEXTS))
        self.assertEqual(row["state"], "installed")
        self.assertEqual(row["version"], "5.2.15-2")

    def test_a_candidate_reads_available(self):
        row = package_read.read_one("htop", runner_for(TEXTS))
        self.assertEqual(row["state"], "available")

    def test_a_known_name_without_a_candidate_reads_missing(self):
        row = package_read.read_one("somepkg", runner_for(TEXTS))
        self.assertEqual(row["state"], "missing")

    def test_an_unknown_name_reads_unknown(self):
        row = package_read.read_one("ghost", runner_for(TEXTS))
        self.assertEqual(row["state"], "unknown")

    def test_a_failed_command_reads_unknown_with_a_reason(self):
        row = package_read.read_one("bash", runner_for(TEXTS, code=100))
        self.assertEqual(row["state"], "unknown")
        self.assertTrue(row["because"])

    def test_the_command_is_the_policy_command(self):
        runner = runner_for(TEXTS)
        package_read.read_one("htop", runner)
        self.assertEqual(runner.calls, [["apt-cache", "policy", "htop"]])

    def test_a_runner_that_answers_wrongly_is_refused(self):
        with self.assertRaises(ValueError):
            package_read.read_one("bash", lambda argv: "nope")

    def test_a_non_integer_code_is_refused(self):
        with self.assertRaises(ValueError):
            package_read.read_one("bash", lambda argv: ("0", POLICY_INSTALLED, ""))


class ReadStatesTests(unittest.TestCase):
    def test_every_name_gets_a_row_in_order(self):
        rows = package_read.read_states(["htop", "bash"], runner_for(TEXTS))
        self.assertEqual([row["name"] for row in rows], ["htop", "bash"])

    def test_duplicates_are_asked_once(self):
        runner = runner_for(TEXTS)
        rows = package_read.read_states(["htop", " htop "], runner)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(runner.calls), 1)

    def test_a_blank_name_is_refused(self):
        with self.assertRaises(ValueError):
            package_read.read_states(["htop", "  "], runner_for(TEXTS))

    def test_names_must_be_a_list(self):
        with self.assertRaises(ValueError):
            package_read.read_states("htop", runner_for(TEXTS))

    def test_a_runner_is_required(self):
        with self.assertRaises(ValueError):
            package_read.read_states(["htop"], None)

    def test_the_summary_uses_the_five_states(self):
        rows = package_read.read_states(["bash", "htop", "somepkg", "ghost"], runner_for(TEXTS))
        counts = package_read.summary(rows)
        self.assertEqual(counts, {"installed": 1, "available": 1, "missing": 1, "unknown": 1, "blocked": 0})


if __name__ == "__main__":
    unittest.main()
