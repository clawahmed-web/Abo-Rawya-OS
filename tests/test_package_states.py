"""Five honest states for a package, and never a guess dressed as a yes."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import package_states


def state(name, **facts):
    return package_states.classify(name, facts)


class InstalledTests(unittest.TestCase):
    def test_an_installed_package_says_so(self):
        self.assertEqual(state("git", installed=True)["state"], "installed")

    def test_an_installed_package_can_carry_a_version(self):
        self.assertEqual(state("git", installed=True, version="2.43")["version"], "2.43")

    def test_an_installed_package_without_a_version_is_fine(self):
        self.assertNotIn("version", state("git", installed=True))

    def test_an_empty_version_is_refused(self):
        with self.assertRaises(ValueError):
            state("git", installed=True, version="  ")


class AvailableTests(unittest.TestCase):
    def test_a_candidate_makes_it_available(self):
        self.assertEqual(state("htop", installed=False, candidate="htop 3.3")["state"], "available")

    def test_the_candidate_is_kept(self):
        self.assertEqual(state("htop", installed=False, candidate="htop 3.3")["candidate"], "htop 3.3")

    def test_an_empty_candidate_is_refused(self):
        with self.assertRaises(ValueError):
            state("htop", installed=False, candidate="  ")


class MissingTests(unittest.TestCase):
    def test_a_searched_source_with_nothing_is_missing(self):
        self.assertEqual(state("foo", installed=False, source="debian")["state"], "missing")

    def test_the_source_is_kept(self):
        self.assertEqual(state("foo", installed=False, source="debian")["source"], "debian")

    def test_an_empty_source_is_refused(self):
        with self.assertRaises(ValueError):
            state("foo", installed=False, source=" ")


class UnknownTests(unittest.TestCase):
    def test_nothing_known_is_unknown(self):
        self.assertEqual(state("foo", installed=False)["state"], "unknown")

    def test_unknown_says_there_is_not_enough_to_say(self):
        self.assertEqual(state("foo", installed=False)["reason"], package_states.UNKNOWN)

    def test_unknown_is_not_the_same_as_missing(self):
        self.assertNotEqual(state("foo", installed=False)["state"], state("foo", installed=False, source="debian")["state"])


class BlockedTests(unittest.TestCase):
    def test_a_block_reason_wins_over_installed(self):
        self.assertEqual(state("wine", installed=True, blocked_reason="المالك رفض")["state"], "blocked")

    def test_a_block_reason_wins_over_a_candidate(self):
        self.assertEqual(state("wine", installed=False, candidate="wine 9", blocked_reason="ممنوع")["state"], "blocked")

    def test_the_block_reason_is_kept(self):
        self.assertEqual(state("wine", installed=False, blocked_reason="المالك رفض")["because"], "المالك رفض")

    def test_an_empty_block_reason_is_refused(self):
        with self.assertRaises(ValueError):
            state("wine", installed=False, blocked_reason="  ")


class ShapeTests(unittest.TestCase):
    def test_a_package_needs_a_name(self):
        with self.assertRaises(ValueError):
            state("  ", installed=True)

    def test_installed_must_be_true_or_false(self):
        with self.assertRaises(ValueError):
            state("git", installed="yes")

    def test_the_facts_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            package_states.classify("git", ["installed"])

    def test_every_row_has_one_of_the_five_states(self):
        for name, facts in [("a", {"installed": True}), ("b", {"installed": False})]:
            self.assertIn(package_states.classify(name, facts)["state"], package_states.STATES)


class SummaryTests(unittest.TestCase):
    def test_the_summary_counts_each_state(self):
        rows = [{"state": "installed"}, {"state": "installed"}, {"state": "unknown"}]
        self.assertEqual(package_states.summary(rows)["installed"], 2)

    def test_the_summary_always_has_all_five_keys(self):
        self.assertEqual(sorted(package_states.summary([])), sorted(package_states.STATES))

    def test_a_row_with_an_unknown_state_is_refused(self):
        with self.assertRaises(ValueError):
            package_states.summary([{"state": "maybe"}])

    def test_the_blocked_list_carries_the_reason(self):
        rows = [{"name": "wine", "state": "blocked", "because": "المالك رفض"}]
        self.assertEqual(package_states.blocked_by_owner(rows), [{"name": "wine", "because": "المالك رفض"}])

    def test_the_blocked_list_ignores_other_states(self):
        rows = [{"name": "git", "state": "installed"}]
        self.assertEqual(package_states.blocked_by_owner(rows), [])


if __name__ == "__main__":
    unittest.main()
