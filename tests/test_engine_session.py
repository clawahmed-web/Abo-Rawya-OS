"""The desktop builds one session, and the ledger is what decides each call."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import call_pace as pace
import engine_gateway as gateway
import engine_session as session


URL = "https://gateway.example"
KEY = "k-123"
NOW = 1700000000
MESSAGES = [{"role": "user", "content": "اسأل حاجة"}]


def write_calls(path, items, raw=()):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for item in items:
            handle.write(json.dumps(item) + "\n")
        for line in raw:
            handle.write(line + "\n")


def read_calls(path):
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def reply(neurons=9.32):
    return 200, {"response": "تمام", "model": "m", "ms": 100, "usage": {"neurons": neurons}}


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="rawya-session-")
        self.home = os.path.join(self.folder.name, "home")
        os.makedirs(self.home)
        self.now = NOW
        self.sent = 0

    def tearDown(self):
        self.folder.cleanup()

    def post(self, url, headers, body):
        self.sent += 1
        return reply()

    def clock(self):
        return self.now

    def session(self, **kwargs):
        return session.session(URL, KEY, self.post, home=self.home, now=self.clock, **kwargs)

    def path(self):
        return session.default_path(self.home)


class PathTests(unittest.TestCase):
    def test_the_ledger_sits_under_the_state_folder(self):
        self.assertIn(os.path.join(".local", "state", "abo-rawya"), session.default_path("/home/x"))

    def test_the_ledger_is_one_file_named_calls(self):
        self.assertTrue(session.default_path("/home/x").endswith("calls.jsonl"))

    def test_a_home_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            session.default_path(3)

    def test_an_empty_home_is_refused(self):
        with self.assertRaises(ValueError):
            session.default_path("  ")

    def test_prepare_creates_the_folder(self):
        where = os.path.join(self.home_of_scratch(), "state", "calls.jsonl")
        session.prepare(where)
        self.assertTrue(os.path.isdir(os.path.dirname(where)))

    def home_of_scratch(self):
        folder = tempfile.TemporaryDirectory(prefix="rawya-prep-")
        self.addCleanup(folder.cleanup)
        return folder.name

    def test_prepare_keeps_the_path_it_was_given(self):
        where = os.path.join(self.home_of_scratch(), "state", "calls.jsonl")
        self.assertEqual(session.prepare(where), where)

    def test_prepare_refuses_a_path_that_is_not_text(self):
        with self.assertRaises(ValueError):
            session.prepare(5)

    def test_prepare_refuses_a_folder_that_is_a_file(self):
        folder = self.home_of_scratch()
        blocker = os.path.join(folder, "state")
        with open(blocker, "w", encoding="utf-8") as handle:
            handle.write("x")
        with self.assertRaises(ValueError):
            session.prepare(os.path.join(blocker, "calls.jsonl"))

    def test_prepare_accepts_a_folder_that_already_exists(self):
        folder = self.home_of_scratch()
        self.assertEqual(session.prepare(os.path.join(folder, "calls.jsonl")), os.path.join(folder, "calls.jsonl"))


class SessionTests(Base):
    def test_the_session_is_a_gateway(self):
        self.assertIsInstance(self.session(), gateway.Gateway)

    def test_the_session_remembers_where_its_ledger_is(self):
        self.assertEqual(self.session().ledger_path, self.path())

    def test_the_first_call_goes(self):
        self.assertTrue(self.session().ask("m", MESSAGES)["ok"])

    def test_the_first_call_reaches_the_network(self):
        self.session().ask("m", MESSAGES)
        self.assertEqual(self.sent, 1)

    def test_the_call_lands_in_the_ledger_file(self):
        self.session().ask("m", MESSAGES)
        self.assertTrue(os.path.exists(self.path()))

    def test_a_second_call_right_away_never_reaches_the_network(self):
        engine = self.session()
        engine.ask("m", MESSAGES)
        engine.ask("m", MESSAGES)
        self.assertEqual(self.sent, 1)

    def test_a_second_call_right_away_is_gated(self):
        engine = self.session()
        engine.ask("m", MESSAGES)
        self.assertTrue(engine.ask("m", MESSAGES)["gated"])

    def test_a_call_after_the_gap_goes_again(self):
        engine = self.session()
        engine.ask("m", MESSAGES)
        self.now += pace.MIN_GAP_S
        self.assertTrue(engine.ask("m", MESSAGES)["ok"])

    def test_a_new_session_reads_the_same_ledger(self):
        engine = self.session()
        engine.ask("m", MESSAGES)
        second = self.session()
        self.assertTrue(second.ask("m", MESSAGES)["gated"])

    def test_the_benchmark_kind_reaches_the_ledger(self):
        self.session().ask("m", MESSAGES, pace.BENCHMARK)
        self.assertEqual(read_calls(self.path())[0]["kind"], pace.BENCHMARK)

    def test_a_benchmark_at_its_cap_is_refused(self):
        write_calls(self.path(), [{"ts": NOW - 600, "neurons": 5000, "kind": pace.BENCHMARK}])
        self.assertTrue(self.session().ask("m", MESSAGES, pace.BENCHMARK)["gated"])

    def test_a_benchmark_at_its_cap_leaves_the_chat_alone(self):
        write_calls(self.path(), [{"ts": NOW - 600, "neurons": 5000, "kind": pace.BENCHMARK}])
        self.assertTrue(self.session().ask("m", MESSAGES)["ok"])

    def test_a_clock_that_is_not_callable_is_refused(self):
        with self.assertRaises(ValueError):
            session.session(URL, KEY, self.post, home=self.home, now=NOW)

    def test_a_post_that_is_not_callable_is_refused(self):
        with self.assertRaises(ValueError):
            session.session(URL, KEY, None, home=self.home, now=self.clock)

    def test_an_address_that_is_not_https_is_refused(self):
        with self.assertRaises(ValueError):
            session.session("http://gateway.example", KEY, self.post, home=self.home, now=self.clock)


class StatusTests(Base):
    def test_the_status_names_the_ledger(self):
        self.assertEqual(session.status(home=self.home, now=self.clock)["path"], self.path())

    def test_a_fresh_day_starts_with_the_whole_budget(self):
        self.assertEqual(session.status(home=self.home, now=self.clock)["remaining"]["neurons_left"],
                         pace.DAY_NEURONS)

    def test_a_fresh_day_may_call(self):
        self.assertTrue(session.status(home=self.home, now=self.clock)["gate"]["allowed"])

    def test_a_call_shows_in_the_status(self):
        self.session().ask("m", MESSAGES)
        self.assertLess(session.status(home=self.home, now=self.clock)["remaining"]["neurons_left"],
                        pace.DAY_NEURONS)

    def test_a_call_right_away_shows_as_a_wait(self):
        self.session().ask("m", MESSAGES)
        self.assertEqual(session.status(home=self.home, now=self.clock)["gate"]["state"], pace.WAIT)

    def test_a_broken_line_is_reported(self):
        write_calls(self.path(), [], raw=["not json"])
        self.assertEqual(session.status(home=self.home, now=self.clock)["broken"], 1)

    def test_a_broken_line_does_not_stop_the_status(self):
        write_calls(self.path(), [], raw=["not json"])
        self.assertTrue(session.status(home=self.home, now=self.clock)["gate"]["allowed"])

    def test_the_status_can_be_asked_for_an_explicit_path(self):
        where = os.path.join(self.folder.name, "other", "calls.jsonl")
        self.assertEqual(session.status(path=where, now=self.clock)["path"], where)


if __name__ == "__main__":
    unittest.main()
