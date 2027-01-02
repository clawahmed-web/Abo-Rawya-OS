"""The update page shows the six steps, the verdict and the reason - nothing of its own."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

import interrupted_update  # noqa: E402
import snapshot_verify  # noqa: E402
import update_page  # noqa: E402
import update_run  # noqa: E402

FILES = {"etc/hosts": {"size": 3, "sha256": "b" * 64}}
SNAPSHOT = dict(snapshot_verify.record("before the update", "2026-12-29T04:00:00Z", FILES),
                verified=True, version="1.0")
SNAPSHOT["digest"] = SNAPSHOT["manifest"]
NEW = b"new contents"
DIGEST = hashlib.sha256(NEW).hexdigest()


class ThePageAnswersAsData(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        base = Path(self.folder.name)
        self.root = base / "root"
        (self.root / "etc").mkdir(parents=True)
        (self.root / "etc/hosts").write_bytes(b"old")
        self.request = {"current": "1.0", "target": "1.1",
                        "manifest": [{"path": "etc/hosts", "sha256": DIGEST}],
                        "snapshot": SNAPSHOT, "free_mb": 4000, "needed_mb": 10,
                        "owner_word": "1.1", "package": {"etc/hosts": NEW},
                        "root": str(self.root), "config_home": str(base / "config"),
                        "now": 1000}

    def test_the_six_steps_are_the_ones_the_transaction_orders(self):
        page = update_page.screen(self.request)
        self.assertEqual(len(page["steps"]), 6)
        self.assertEqual([step["index"] for step in page["steps"]], [1, 2, 3, 4, 5, 6])
        self.assertEqual([step["phase"] for step in page["steps"]],
                         list(update_page.STEP_PHASES))

    def test_a_refused_plan_keeps_the_transactions_own_reason(self):
        self.request["free_mb"] = 1
        page = update_page.screen(self.request)
        self.assertFalse(page["may_run"])
        self.assertEqual(page["blocked_by"], "update_transaction")
        self.assertIn("update_transaction", page["line"])
        self.assertEqual(page["steps"][0]["state"], update_page.REFUSED)
        self.assertTrue(page["steps"][0]["note"], "the step says where it stopped")
        self.assertNotIn(page["steps"][0]["note"], page["line"],
                         "the reason is said once, above the steps")
        self.assertNotIn("المساحة", page["steps"][0]["note"])

    def test_without_the_word_nothing_may_run_and_the_gate_says_why(self):
        self.request["owner_word"] = "اعمل اللي انت شايفه"
        page = update_page.screen(self.request)
        self.assertFalse(page["may_run"])
        self.assertEqual(page["blocked_by"], "self_update_gate")
        self.assertIn("self_update_gate", page["line"])

    def test_a_run_reports_every_step_it_takes(self):
        answer = update_page.run(self.request)
        self.assertEqual(answer["state"], update_run.DONE)
        states = {step["phase"]: step["state"] for step in answer["steps"]}
        for phase in update_page.STEP_PHASES[:-1]:
            self.assertEqual(states[phase], update_page.DONE, phase)
        self.assertEqual(states["rollback"], update_page.SKIPPED,
                         "nothing had to go back")
        self.assertEqual((self.root / "etc/hosts").read_bytes(), NEW)

    def test_a_failed_post_check_shows_which_step_failed_and_leaves_the_marker(self):
        self.request["post_check"] = lambda: {"ok": False}
        answer = update_page.run(self.request)
        self.assertEqual(answer["state"], update_run.STOPPED)
        steps = {step["phase"]: step for step in answer["steps"]}
        self.assertEqual(steps["post_check"]["state"], update_page.FAILED)
        self.assertEqual(steps["rollback"]["state"], update_page.DONE)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")
        self.assertTrue(interrupted_update.marker_path(self.request["config_home"]).exists())

    def test_a_refused_page_never_calls_the_executor(self):
        self.request["owner_word"] = ""
        answer = update_page.run(self.request)
        self.assertEqual(answer["state"], update_page.REFUSED)
        self.assertIsNone(answer["run"])
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
