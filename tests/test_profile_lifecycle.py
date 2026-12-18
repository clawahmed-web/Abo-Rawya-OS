import json
import os
import fcntl
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0,str(ROOT))
from install_profiles import CORE,plan
from profile_lifecycle import (MAX_HISTORY, ProfileConflict, ProfileStateError,
                               read_state, change_state, transition_preview)
from preferences import load,save,commit_profile_change


class ProfileLifecycleTests(unittest.TestCase):
    def test_deselection_keeps_required_and_unrequested_packages(self):
        delta=transition_preview(["office","cybersecurity"],["gaming"])
        self.assertEqual(delta["added_profiles"],("gaming",))
        self.assertEqual(set(delta["deactivated_profiles"]),{"office","cybersecurity"})
        self.assertIn("lynis",delta["no_longer_requested_but_kept"])
        self.assertIn("libreoffice",delta["no_longer_requested_but_kept"])
        self.assertTrue(CORE.issubset(delta["still_requested"]))
        self.assertTrue(CORE.isdisjoint(delta["no_longer_requested_but_kept"]))
        self.assertEqual(set(delta["newly_requested"]),set(plan(["gaming"])["requested"])-set(plan(["office","cybersecurity"])["requested"]))
        self.assertNotIn("remove",delta)

    def test_legacy_migration_and_revisions(self):
        old={"installation_modes":["gaming"],"installation_modes_language":"ar"}
        self.assertEqual(read_state(old)["profile_revision"],0)
        current=change_state(old,0,["gaming"],["office","gaming"],"en")
        self.assertEqual(current["profile_revision"],1)
        self.assertEqual(current["profile_history"][0]["before"],["gaming"])
        self.assertEqual(current["installation_modes"],["office","gaming"])
        no_change=change_state(current,1,["office","gaming"],["gaming","office"],"ar")
        self.assertEqual(no_change["profile_history"],current["profile_history"])
        self.assertEqual(no_change["profile_revision"],1)
        self.assertEqual(no_change["installation_modes_language"],"ar")
        restored=change_state(no_change,1,["office","gaming"],["gaming"],"ar",restore=True)
        self.assertEqual(restored["profile_revision"],2)
        self.assertEqual(restored["profile_history"][-1]["operation"],"restore")
        self.assertEqual(read_state(restored),restored)

    def test_bounded_history_and_invalid_revision(self):
        current=read_state({})
        for i in range(MAX_HISTORY+5):
            target=["office"] if i%2==0 else []
            current=change_state(current,i,current["installation_modes"],target,"en")
        self.assertEqual(current["profile_revision"],MAX_HISTORY+5)
        self.assertEqual(len(current["profile_history"]),MAX_HISTORY)
        self.assertEqual(current["profile_history"][0]["revision"],6)
        self.assertEqual(read_state(current),current)
        current["profile_history"][-1]["after"]=["windows"]
        with self.assertRaises(ProfileStateError):read_state(current)
        for invalid in ({"profile_revision":True},{"profile_revision":1},{"profile_history":[{}]}):
            with self.subTest(invalid=invalid),self.assertRaises(ProfileStateError):read_state(invalid)

    def test_invalid_and_stale_plans_do_not_change_state(self):
        current=change_state({},0,[],["office"],"en")
        with self.assertRaises(ProfileConflict):change_state(current,0,[],["gaming"],"en")
        with self.assertRaises(ProfileConflict):change_state(current,1,["gaming"],[],"en")
        with self.assertRaises(ProfileConflict):change_state(current,1,["office"],["gaming"],"en",restore=True)
        with self.assertRaises(ValueError):change_state(current,1,["office"],["unknown"],"en")
        self.assertEqual(current["installation_modes"],["office"])
        self.assertEqual(current["profile_revision"],1)

    def test_atomic_commit_preserves_unrelated_settings_and_stale_general_save(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            path.write_text(json.dumps({"installation_modes":["gaming"],"mascot_size":120}))
            baseline=load(path)
            first=commit_profile_change(0,["gaming"],["office"],"ar",path=path)
            self.assertEqual(first["mascot_size"],120)
            self.assertEqual(first["profile_revision"],1)
            baseline["mascot_size"]=140
            save(baseline,path)
            state=load(path)
            self.assertEqual(state["installation_modes"],["office"])
            self.assertEqual(state["profile_history"],first["profile_history"])
            self.assertEqual(state["mascot_size"],140)
            before=path.read_bytes()
            with self.assertRaises(ProfileConflict):
                commit_profile_change(0,["gaming"],[],"en",path=path)
            self.assertEqual(path.read_bytes(),before)
            restored=commit_profile_change(1,["office"],["gaming"],"ar",restore=True,path=path)
            self.assertEqual(restored["mascot_size"],140)
            self.assertEqual(restored["profile_history"][-1]["operation"],"restore")
            self.assertEqual(load(path),restored)

    def test_write_failure_and_busy_lock_leave_previous_file_intact(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            commit_profile_change(0,[],["office"],"en",path=path)
            before=path.read_bytes()
            with patch("preferences.os.replace",side_effect=OSError("fixture write failure")):
                with self.assertRaises(OSError):
                    commit_profile_change(1,["office"],["gaming"],"en",path=path)
            self.assertEqual(path.read_bytes(),before)
            self.assertFalse(list(path.parent.glob(".prefs-*")))
            with open(str(path)+".lock","w") as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with self.assertRaises(BlockingIOError):
                    commit_profile_change(1,["office"],[],"en",path=path)
            self.assertEqual(path.read_bytes(),before)

    def test_corrupt_persisted_history_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            path.write_text(json.dumps({"installation_modes":["office"],"profile_revision":2,"profile_history":[]}))
            before=path.read_bytes()
            with self.assertRaises(ProfileStateError):
                commit_profile_change(0,["office"],[],"en",path=path)
            with self.assertRaises(OSError):save({"mascot_size":150},path)
            self.assertEqual(path.read_bytes(),before)


if __name__=="__main__":unittest.main()
