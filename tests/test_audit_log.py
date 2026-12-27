"""The audit trail must prove its own integrity without ever blocking a user action.

These tests cover the positive path (entries chain and verify), the negative
cases that matter for trust (an edited, reordered or damaged file is reported as
broken, not as fine) and the failure path (an unwritable home returns False and
raises nothing).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import audit_log  # noqa: E402


class AuditLogTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self._dir.name
        self.addCleanup(self._restore)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self._previous

    def _lines(self):
        return audit_log.log_path().read_text(encoding="utf-8").strip().splitlines()

    def test_one_entry_is_written_and_verifies_from_genesis(self):
        self.assertTrue(audit_log.record("file moved to trash", path="notes.txt"))
        rows = audit_log.read_entries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["seq"], 1)
        self.assertEqual(rows[0]["prev"], audit_log.GENESIS)
        self.assertEqual(rows[0]["action"], "file moved to trash")
        self.assertEqual(rows[0]["details"], {"path": "notes.txt"})
        result = audit_log.verify()
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["entries"], 1)
        self.assertFalse(result["carried"])

    def test_the_second_entry_links_to_the_first(self):
        audit_log.record("consent given", scope="document reading")
        audit_log.record("consent withdrawn", scope="document reading")
        rows = audit_log.read_entries()
        self.assertEqual([row["seq"] for row in rows], [1, 2])
        self.assertEqual(rows[1]["prev"], rows[0]["digest"])
        self.assertEqual(audit_log.verify()["state"], "ok")

    def test_an_edited_entry_is_reported_as_broken_at_its_position(self):
        audit_log.record("file moved to trash", path="a.txt")
        audit_log.record("file moved to trash", path="b.txt")
        path = audit_log.log_path()
        rows = [json.loads(line) for line in self._lines()]
        rows[0]["details"] = {"path": "c.txt"}
        path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n",
                        encoding="utf-8")
        result = audit_log.verify()
        self.assertEqual(result["state"], "broken")
        self.assertEqual(result["broken_at"], 1)
        self.assertIn("changed", result["reason"])

    def test_reordered_entries_are_reported_as_broken(self):
        audit_log.record("first", n=1)
        audit_log.record("second", n=2)
        lines = self._lines()
        audit_log.log_path().write_text("\n".join([lines[1], lines[0]]) + "\n", encoding="utf-8")
        result = audit_log.verify()
        self.assertEqual(result["state"], "broken")
        self.assertEqual(result["broken_at"], 1, "the swapped head no longer starts at the genesis link")
        self.assertTrue(result["reason"])

    def test_a_damaged_line_is_reported_instead_of_ignored(self):
        audit_log.record("first")
        path = audit_log.log_path()
        path.write_text(path.read_text(encoding="utf-8") + "{not json}\n", encoding="utf-8")
        result = audit_log.verify()
        self.assertEqual(result["state"], "broken")
        self.assertEqual(result["broken_at"], 2)
        self.assertEqual(result["entries"], 1)
        self.assertEqual(len(audit_log.read_entries()), 1, "a damaged line stops the read, never raises")

    def test_a_missing_trail_is_unknown_and_never_ok(self):
        result = audit_log.verify()
        self.assertEqual(result["state"], "unknown")
        self.assertEqual(result["entries"], 0)
        self.assertEqual(audit_log.read_entries(), [])

    def test_an_unwritable_location_returns_false_and_raises_nothing(self):
        with mock.patch.object(audit_log, "log_path",
                               return_value=Path("/proc/nope/audit.log")):
            self.assertFalse(audit_log.record("settings opened"))
            self.assertEqual(audit_log.read_entries(), [])
            self.assertEqual(audit_log.verify()["state"], "unknown")

    def test_an_invalid_action_or_detail_is_refused_before_writing(self):
        for bad in ("", "  ", "two\nlines", "x" * 100, 7, None):
            with self.assertRaises(ValueError):
                audit_log.record(bad)
        with self.assertRaises(ValueError):
            audit_log.record("ok", payload=object())
        with self.assertRaises(ValueError):
            audit_log.record("ok", **{"": "empty name"})
        with self.assertRaises(ValueError):
            audit_log.record("ok", text="x" * (audit_log.MAX_DETAIL_BYTES + 1))
        self.assertEqual(audit_log.read_entries(), [])

    def test_a_rotated_trail_keeps_the_chain(self):
        with mock.patch.object(audit_log, "MAX_BYTES", 400):
            for index in range(4):
                self.assertTrue(audit_log.record("step", n=index))
        path = audit_log.log_path()
        rotated = path.with_suffix(".log.old")
        self.assertTrue(rotated.exists())
        self.assertTrue(path.exists())
        result = audit_log.verify()
        self.assertEqual(result["state"], "ok")
        self.assertTrue(result["carried"])
        self.assertGreater(result["entries"], 0)
        self.assertEqual(audit_log.verify(rotated)["state"], "ok")

    def test_a_first_entry_linking_to_a_missing_trail_is_broken(self):
        audit_log.record("first")
        path = audit_log.log_path()
        rows = [json.loads(line) for line in self._lines()]
        rows[0]["prev"] = "f" * 64
        body = {key: rows[0][key] for key in ("seq", "at", "action", "details", "prev")}
        rows[0]["digest"] = audit_log._digest(body)
        path.write_text(json.dumps(rows[0], sort_keys=True) + "\n", encoding="utf-8")
        result = audit_log.verify()
        self.assertEqual(result["state"], "broken")
        self.assertEqual(result["broken_at"], 1)
        self.assertIn("not beside it", result["reason"])

    def test_read_entries_honours_a_limit_and_stays_oldest_first(self):
        for index in range(3):
            audit_log.record("step", n=index)
        rows = audit_log.read_entries(limit=2)
        self.assertEqual([row["details"]["n"] for row in rows], [0, 1])
        with self.assertRaises(ValueError):
            audit_log.read_entries(limit=0)

    def test_describe_audit_log_speaks_for_each_state(self):
        audit_log.record("first")
        self.assertIn("chain intact", audit_log.describe_audit_log(audit_log.verify()))
        self.assertIn("empty", audit_log.describe_audit_log(
            {"state": "ok", "entries": 0, "broken_at": None, "carried": False, "reason": ""}))
        self.assertIn("does not verify", audit_log.describe_audit_log(
            {"state": "broken", "entries": 2, "broken_at": 3, "carried": False,
             "reason": "Entry 3 is not readable JSON"}))
        self.assertIn("unavailable", audit_log.describe_audit_log(
            {"state": "unknown", "entries": 0, "broken_at": None, "carried": False,
             "reason": "No audit trail is recorded on this machine yet"}))
        with self.assertRaises(ValueError):
            audit_log.describe_audit_log({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
