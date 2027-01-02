"""The record of a first start: what it keeps, and what it never keeps."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import first_boot
import first_boot_state


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = Path(self.folder) / "first-boot.json"
        self.addCleanup(lambda: [p.unlink() for p in Path(self.folder).rglob("*") if p.is_file()])

    def answered(self):
        setup = first_boot.Setup({})
        setup.answer("language", "ar")
        setup.answer("region", "Africa/Cairo")
        setup.answer("keyboard", "ar")
        setup.answer("network", "wifi")
        return setup


class Record(Base):
    def test_a_machine_that_never_started_has_no_record(self):
        self.assertIsNone(first_boot_state.read(self.path))
        self.assertFalse(first_boot_state.complete(self.path))

    def test_half_the_questions_is_not_a_finished_setup(self):
        setup = self.answered()
        record = first_boot_state.save(setup, self.path)
        self.assertFalse(record["complete"])
        self.assertIn("account", record["missing"])
        self.assertFalse(first_boot_state.complete(self.path))

    def test_a_finished_setup_is_remembered(self):
        setup = self.answered()
        setup.answer("account", {"set": True})
        setup.answer("privacy", {"telemetry": False, "crash_reports": False})
        first_boot_state.save(setup, self.path)
        self.assertTrue(first_boot_state.complete(self.path))

    def test_the_answers_come_back_on_a_restart(self):
        setup = self.answered()
        first_boot_state.save(setup, self.path)
        again = first_boot_state.load_setup(self.path)
        self.assertEqual(again.answers["language"], "ar")
        self.assertEqual(again.answers["region"], "Africa/Cairo")

    def test_a_broken_record_asks_the_questions_again(self):
        self.path.write_text("{not json", encoding="utf-8")
        self.assertIsNone(first_boot_state.read(self.path))
        self.assertFalse(first_boot_state.complete(self.path))

    def test_a_record_from_another_format_is_not_trusted(self):
        self.path.write_text(json.dumps({"format": 0, "complete": True, "answers": {}}),
                             encoding="utf-8")
        self.assertFalse(first_boot_state.complete(self.path))


class Secrets(Base):
    def test_no_password_is_ever_written_into_the_record(self):
        setup = self.answered()
        setup.answer("account", {"set": True})
        setup.answer("privacy", {"telemetry": False, "crash_reports": False})
        first_boot_state.save(setup, self.path)
        written = self.path.read_text(encoding="utf-8")
        self.assertNotIn("password", written.lower())
        self.assertIn('"set": true', written)


class Place(Base):
    def test_the_record_lives_beside_the_programs_own_files(self):
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self.folder}):
            self.assertEqual(first_boot_state.state_path(),
                             Path(self.folder) / "abo-rawya" / "first-boot.json")
