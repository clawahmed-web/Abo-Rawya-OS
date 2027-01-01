"""Every program gets one of four states, and a machine that cannot answer says so.

The negative cases carry the weight here: an unreadable package database must
end in "unknown", never in a guessed "not installed", and a name outside the
reviewed list must be refused instead of being reported as missing software.
"""
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
import program_status
from program_status import (AVAILABLE, INSTALLED, NOT_INSTALLED, UNKNOWN,
                            describe_program_states, program_states, reviewed_packages)


class Result:
    def __init__(self, stdout="", stderr="", returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


class Runner:
    """Answer dpkg-query and apt-cache from fixtures; record what was asked."""

    def __init__(self, installed=(), candidates=None, dpkg=None, apt=None):
        self.installed = tuple(installed)
        self.candidates = dict(candidates or {})
        self.dpkg = dpkg
        self.apt = apt
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append(tuple(args))
        if args[0].endswith("dpkg-query"):
            if self.dpkg is not None:
                raise self.dpkg
            rows = "".join("{}\tinstalled\n".format(name) for name in self.installed)
            return Result(stdout=rows or "bash\tinstalled\n")
        if args[0].endswith("apt-cache"):
            if self.apt is not None:
                raise self.apt
            name = args[-1]
            if name not in self.candidates:
                return Result(stdout="{}:\n  Installed: (none)\n".format(name))
            value = self.candidates[name]
            if value is None:
                return Result(stdout="{}:\n  Installed: (none)\n  Candidate: (none)\n".format(name))
            return Result(stdout="{}:\n  Installed: (none)\n  Candidate: {}\n".format(name, value))
        raise AssertionError("unexpected command {}".format(args))


class ProgramStatesTests(unittest.TestCase):
    def test_an_installed_program_is_installed_and_asks_no_metadata(self):
        runner = Runner(installed=("firefox-esr",))
        summary = program_states(["firefox-esr"], runner)
        self.assertEqual(summary["state"], "ok")
        self.assertEqual(summary["programs"], [{"package": "firefox-esr", "state": INSTALLED, "reason": ""}])
        self.assertFalse([call for call in runner.calls if call[0].endswith("apt-cache")])

    def test_a_program_with_a_local_candidate_is_available(self):
        runner = Runner(candidates={"vlc": "3.0.21-0+deb12u1"})
        summary = program_states(["vlc"], runner)
        self.assertEqual(summary["programs"][0]["state"], AVAILABLE)
        self.assertEqual(summary["counts"][AVAILABLE], 1)

    def test_a_program_without_a_candidate_is_not_installed(self):
        runner = Runner(candidates={"vlc": None})
        summary = program_states(["vlc"], runner)
        self.assertEqual(summary["programs"][0]["state"], NOT_INSTALLED)
        self.assertIn("no candidate", summary["programs"][0]["reason"])

    def test_an_unreadable_package_database_is_unknown_not_missing(self):
        runner = Runner(dpkg=OSError("no dpkg"))
        summary = program_states(["vlc", "git"], runner)
        self.assertEqual(summary["state"], UNKNOWN)
        self.assertEqual([program["state"] for program in summary["programs"]], [UNKNOWN, UNKNOWN])
        self.assertEqual(summary["counts"][NOT_INSTALLED], 0, "unknown is never reported as missing")
        self.assertIn("unknown", describe_program_states(summary).lower())

    def test_a_failing_package_query_is_unknown_for_that_program_only(self):
        runner = Runner(installed=("git",), apt=subprocess.TimeoutExpired("apt-cache", 15))
        summary = program_states(["git", "vlc"], runner)
        self.assertEqual(summary["state"], "ok")
        self.assertEqual([program["state"] for program in summary["programs"]], [INSTALLED, UNKNOWN])
        self.assertEqual(summary["counts"][UNKNOWN], 1)

    def test_an_empty_request_reports_nothing(self):
        summary = program_states([], Runner())
        self.assertEqual(summary["programs"], [])
        self.assertEqual(set(summary["counts"].values()), {0})
        self.assertIn("No programs", describe_program_states(summary))

    def test_only_reviewed_program_names_are_reported(self):
        for bad in (["not-a-real-package"], ["vlc", "vlc"], "vlc", [7], None):
            with self.assertRaises(ValueError):
                program_states(bad, Runner())
        self.assertTrue(reviewed_packages(), "the reviewed list must not be empty")
        self.assertEqual(len(set(reviewed_packages())), len(reviewed_packages()))

    def test_describe_counts_each_state_in_one_sentence(self):
        runner = Runner(installed=("git",), candidates={"vlc": "3.0.21", "gimp": None})
        text = describe_program_states(program_states(["git", "vlc", "gimp"], runner))
        self.assertIn("3 program(s)", text)
        self.assertIn("1 installed", text)
        self.assertIn("1 available", text)
        self.assertIn("1 not installed", text)

    def test_describe_refuses_a_result_it_did_not_collect(self):
        with self.assertRaises(ValueError):
            describe_program_states({"state": "ok"})
        with self.assertRaises(ValueError):
            describe_program_states({"state": "maybe", "programs": [], "counts": {}})
        with self.assertRaises(ValueError):
            describe_program_states(None)


if __name__ == "__main__":
    unittest.main()


class OneReaderTests(unittest.TestCase):
    """`program_status` and `package_source` must read the policy text the same way."""

    POLICY_AVAILABLE = (
        "htop:\n"
        "  Installed: (none)\n"
        "  Candidate: 3.2.1-1\n"
        "  Version table:\n"
        "     3.2.1-1 500\n"
        "        500 http://deb.debian.org/debian bookworm/main amd64 Packages\n"
    )
    POLICY_NONE = "htop:\n  Installed: (none)\n  Candidate: (none)\n  Version table:\n"
    POLICY_SILENT = ""

    def _runner(self, text):
        class Done:
            returncode = 0
            stdout = text
            stderr = ""
        return lambda argv, **kwargs: Done()

    def test_a_real_candidate_reads_as_available(self):
        import package_source
        self.assertIn("candidate", package_source.parse("htop", self.POLICY_AVAILABLE))
        self.assertEqual(program_status._apt_candidate("htop", self._runner(self.POLICY_AVAILABLE)), True)

    def test_no_candidate_reads_as_no_candidate(self):
        self.assertEqual(program_status._apt_candidate("htop", self._runner(self.POLICY_NONE)), False)

    def test_an_answer_about_nothing_reads_as_unknown(self):
        self.assertIsNone(program_status._apt_candidate("htop", self._runner(self.POLICY_SILENT)))

    def test_the_dpkg_status_line_is_not_a_candidate(self):
        text = ("htop:\n  Installed: (none)\n  Candidate: (none)\n  Version table:\n"
                "        100 /var/lib/dpkg/status\n")
        self.assertEqual(program_status._apt_candidate("htop", self._runner(text)), False)
