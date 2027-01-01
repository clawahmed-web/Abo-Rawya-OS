"""Which programs are using the machine, read from /proc without psutil."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import process_list as owner  # noqa: E402

STAT = ("1234 (firefox) S 1 1234 1234 0 -1 4194304 100 0 0 0 30 70 0 0 20 0 8 0 "
        "5000 1000000 250 18446744073709551615 0 0 0 0 0 0 0 0 0 0 0 0 17 3 0 0 0 0 0")


class StatTests(unittest.TestCase):
    def test_the_name_may_contain_spaces_and_brackets(self):
        row = owner.parse_stat(STAT.replace("(firefox)", "(Web Content (tab))"))
        self.assertEqual(row["name"], "Web Content (tab)")
        self.assertEqual(row["pid"], 1234)
        self.assertEqual(row["cpu_ticks"], 100)
        self.assertEqual(row["rss_bytes"], 250 * 4096)

    def test_a_broken_line_is_refused(self):
        for bad in ("", "no brackets here", "(noname) S 1", "abc (x) S 1 2 3"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.parse_stat(bad)

    def test_resident_memory_comes_from_the_status_file(self):
        text = "Name:\tfirefox\nVmPeak:\t 900000 kB\nVmRSS:\t  20480 kB\n"
        self.assertEqual(owner.parse_status(text), 20480 * 1024)
        self.assertIsNone(owner.parse_status("Name:\tfirefox\n"))
        self.assertIsNone(owner.parse_status("VmRSS:\t  not a number kB\n"))


class ShareTests(unittest.TestCase):
    def test_a_full_core_for_one_second_is_a_hundred_percent(self):
        self.assertEqual(owner.cpu_share({1: 100}, {1: 200}, 1), {1: 100.0})
        self.assertEqual(owner.cpu_share({1: 100}, {1: 150}, 1), {1: 50.0})

    def test_a_process_that_did_not_exist_before_has_no_share(self):
        self.assertEqual(owner.cpu_share({1: 100}, {1: 200, 2: 50}, 1), {1: 100.0})

    def test_what_cannot_be_divided_is_not_guessed(self):
        self.assertEqual(owner.cpu_share({1: 100}, {1: 200}, 0), {})
        self.assertEqual(owner.cpu_share(None, {1: 200}, 1), {})
        self.assertEqual(owner.cpu_share({1: 200}, {1: 100}, 1), {})
        self.assertEqual(owner.cpu_share({1: 100}, {1: 200}, 1, cores=0), {})


class SnapshotTests(unittest.TestCase):
    def test_it_reads_the_processes_it_can_and_leaves_the_broken_one_out(self):
        with tempfile.TemporaryDirectory() as d:
            proc = Path(d)
            good = proc / "1234"
            good.mkdir()
            (good / "stat").write_text(STAT)
            broken = proc / "9999"
            broken.mkdir()
            (broken / "stat").write_text("not a stat line")
            (proc / "self").mkdir()
            rows = owner.snapshot(proc)
            self.assertEqual([row["pid"] for row in rows], [1234])
            self.assertEqual(rows[0]["name"], "firefox")

    def test_a_missing_proc_gives_an_empty_list(self):
        self.assertEqual(owner.snapshot(Path("/no-such-proc-here")), [])


class TopTests(unittest.TestCase):
    ROWS = [
        {"pid": 1, "name": "a", "rss_bytes": 10, "cpu_percent": 5.0},
        {"pid": 2, "name": "b", "rss_bytes": 30, "cpu_percent": 1.0},
        {"pid": 3, "name": "c", "rss_bytes": 30, "cpu_percent": 9.0},
        {"pid": 4, "name": "d", "rss_bytes": None, "cpu_percent": None},
    ]

    def test_the_biggest_come_first_and_ties_go_by_pid(self):
        self.assertEqual([row["pid"] for row in owner.top(self.ROWS, "rss_bytes", 3)], [2, 3, 1])
        self.assertEqual([row["pid"] for row in owner.top(self.ROWS, "cpu_percent", 2)], [3, 1])

    def test_a_row_without_the_reading_is_not_in_the_list(self):
        self.assertNotIn(4, [row["pid"] for row in owner.top(self.ROWS, "rss_bytes", 9)])

    def test_the_arguments_are_checked(self):
        with self.assertRaises(ValueError):
            owner.top(self.ROWS, "whatever")
        with self.assertRaises(ValueError):
            owner.top(self.ROWS, "rss_bytes", 0)
        with self.assertRaises(ValueError):
            owner.top("rows", "rss_bytes")

    def test_the_line_says_the_name_and_the_numbers(self):
        lines = owner.describe([{"pid": 1, "name": "firefox", "rss_bytes": 2097152,
                                 "cpu_percent": 12.5}])
        self.assertIn("firefox", lines[0])
        self.assertIn("2.0", lines[0])
        self.assertIn("12.5", lines[0])


if __name__ == "__main__":
    unittest.main()
