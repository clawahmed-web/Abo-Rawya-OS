"""What the machine is in the middle of, after the power went out."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import interrupt_recovery as recovery


SNAPSHOT = {"verified": True, "digest": "a" * 64}


def journal(**kwargs):
    base = {"kind": "update", "phase": "staging", "started_at": 1700000000}
    base.update(kwargs)
    return base


class JournalTests(unittest.TestCase):
    def test_a_journal_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess("update")

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(kind="backup"))

    def test_an_unknown_phase_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(phase="halfway"))

    def test_a_missing_time_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess({"kind": "update", "phase": "staging"})

    def test_a_negative_time_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(started_at=-1))

    def test_a_true_time_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(started_at=True))

    def test_a_download_journal_is_read(self):
        self.assertEqual(recovery.assess(journal(kind="download"))["kind"], "download")

    def test_a_restore_journal_is_read(self):
        self.assertEqual(recovery.assess(journal(kind="restore"))["kind"], "restore")


class DoneTests(unittest.TestCase):
    def test_a_finished_operation_is_clean(self):
        self.assertEqual(recovery.assess(journal(phase="done"))["state"], recovery.CLEAN)

    def test_a_finished_operation_has_no_steps(self):
        self.assertEqual(recovery.assess(journal(phase="done"))["steps"], [])

    def test_a_finished_operation_says_so(self):
        self.assertIn("خلصت", recovery.assess(journal(phase="done"))["reason"])


class SafePhaseTests(unittest.TestCase):
    def phases(self):
        return ("snapshot", "staging", "verify")

    def test_every_phase_before_the_swap_is_interrupted(self):
        for phase in self.phases():
            self.assertEqual(recovery.assess(journal(phase=phase))["state"], recovery.INTERRUPTED)

    def test_the_reason_says_the_old_files_are_untouched(self):
        for phase in self.phases():
            self.assertIn("قبل التبديل", recovery.assess(journal(phase=phase))["reason"])

    def test_the_steps_start_with_the_staging_folder(self):
        answer = recovery.assess(journal(phase="staging", staging="/var/tmp/stage"))
        self.assertIn("/var/tmp/stage", answer["steps"][0])

    def test_the_steps_check_the_snapshot(self):
        answer = recovery.assess(journal(phase="verify"))
        self.assertIn("اللقطة", " ".join(answer["steps"]))

    def test_the_steps_do_not_touch_system_files(self):
        answer = recovery.assess(journal(phase="staging"))
        self.assertIn("من غير ما تلمس", answer["steps"][-1])


class SwapTests(unittest.TestCase):
    def test_a_swap_with_a_verified_snapshot_is_interrupted(self):
        self.assertEqual(recovery.assess(journal(phase="swap", snapshot=SNAPSHOT))["state"],
                         recovery.INTERRUPTED)

    def test_the_reason_says_the_files_are_half_and_half(self):
        self.assertIn("نصه", recovery.assess(journal(phase="swap", snapshot=SNAPSHOT))["reason"])

    def test_the_steps_verify_the_digests_first(self):
        answer = recovery.assess(journal(phase="swap", snapshot=SNAPSHOT))
        self.assertIn("بصمة", answer["steps"][0])

    def test_the_steps_name_the_snapshot(self):
        self.assertIn("a" * 8, " ".join(recovery.assess(journal(phase="swap", snapshot=SNAPSHOT))["steps"]))

    def test_a_swap_without_a_snapshot_is_unknown(self):
        self.assertEqual(recovery.assess(journal(phase="swap"))["state"], recovery.UNKNOWN)

    def test_an_unverified_snapshot_is_unknown(self):
        self.assertEqual(recovery.assess(journal(phase="swap",
                                                 snapshot={"verified": False,
                                                           "digest": "a" * 64}))["state"],
                         recovery.UNKNOWN)

    def test_a_short_snapshot_digest_is_unknown(self):
        self.assertEqual(recovery.assess(journal(phase="swap",
                                                 snapshot={"verified": True,
                                                           "digest": "abc"}))["state"],
                         recovery.UNKNOWN)

    def test_the_unknown_answer_says_it_will_not_guess(self):
        self.assertIn("مش هخمّن", recovery.assess(journal(phase="swap"))["reason"])

    def test_the_unknown_answer_does_not_touch_anything(self):
        self.assertIn("متلمسش", recovery.assess(journal(phase="swap"))["steps"][0])

    def test_the_unknown_answer_leaves_the_decision_to_the_owner(self):
        self.assertIn("قرار", " ".join(recovery.assess(journal(phase="swap"))["steps"]))


class PostCheckTests(unittest.TestCase):
    def test_an_interrupted_post_check_is_interrupted(self):
        self.assertEqual(recovery.assess(journal(phase="post_check", snapshot=SNAPSHOT))["state"],
                         recovery.INTERRUPTED)

    def test_the_steps_run_the_check_again(self):
        answer = recovery.assess(journal(phase="post_check", snapshot=SNAPSHOT))
        self.assertIn("الفحص", answer["steps"][0])

    def test_the_steps_offer_the_way_back(self):
        answer = recovery.assess(journal(phase="post_check", snapshot=SNAPSHOT))
        self.assertIn("ارجع", " ".join(answer["steps"]))

    def test_without_a_snapshot_the_way_back_is_named_generically(self):
        answer = recovery.assess(journal(phase="post_check"))
        self.assertIn("قبل التحديث", " ".join(answer["steps"]))


class SpaceTests(unittest.TestCase):
    def test_a_full_disk_stops_the_recovery(self):
        answer = recovery.assess(journal(phase="staging", free_mb=10))
        self.assertEqual(answer["state"], recovery.INTERRUPTED)

    def test_the_full_disk_reason_names_the_space(self):
        self.assertIn("مساحة", recovery.assess(journal(phase="staging", free_mb=10))["reason"])

    def test_the_first_step_frees_space(self):
        answer = recovery.assess(journal(phase="staging", free_mb=10))
        self.assertIn("فضّي", answer["steps"][0])

    def test_the_reserve_is_named_in_the_step(self):
        answer = recovery.assess(journal(phase="staging", free_mb=10))
        self.assertIn(str(recovery.RESERVE_MB), answer["steps"][0])

    def test_enough_space_goes_on_to_the_phase(self):
        answer = recovery.assess(journal(phase="staging", free_mb=5000))
        self.assertIn("قبل التبديل", answer["reason"])

    def test_a_negative_space_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(phase="staging", free_mb=-5))

    def test_a_space_that_is_not_a_whole_number_is_refused(self):
        with self.assertRaises(ValueError):
            recovery.assess(journal(phase="staging", free_mb=1.5))


class ShapeTests(unittest.TestCase):
    def test_every_answer_carries_a_state_from_the_list(self):
        for phase in recovery.PHASES:
            self.assertIn(recovery.assess(journal(phase=phase))["state"], recovery.STATES)

    def test_every_interrupted_answer_has_steps(self):
        for phase in ("snapshot", "staging", "verify", "swap", "post_check"):
            self.assertTrue(recovery.assess(journal(phase=phase, snapshot=SNAPSHOT))["steps"])

    def test_describe_reads_the_reason(self):
        self.assertIn("خلصت", recovery.describe(recovery.assess(journal(phase="done"))))

    def test_describe_marks_a_non_clean_answer(self):
        self.assertIn(recovery.INTERRUPTED, recovery.describe(recovery.assess(journal(phase="staging"))))

    def test_describe_refuses_an_unknown_answer(self):
        with self.assertRaises(ValueError):
            recovery.describe({"state": "maybe"})

    def test_the_module_touches_nothing(self):
        source = (LIB / "interrupt_recovery.py").read_text(encoding="utf-8")
        for word in ("open(", "os.remove", "shutil", "subprocess", "import socket"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
