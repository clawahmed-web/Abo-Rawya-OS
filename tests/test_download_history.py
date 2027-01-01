"""The download record keeps the site, not the link, and stays bounded."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import download_flow as flow  # noqa: E402
import download_history as history  # noqa: E402


def started(source="https://example.test/dl/setup.exe"):
    return flow.begin("setup.exe", source)


def row(at="2027-01-01T06:00:00", state=None):
    record = started()
    built = history.entry(record, at)
    if state is not None:
        built["state"] = state
    return built


class HostTests(unittest.TestCase):
    def test_the_site_is_kept(self):
        self.assertEqual(history.host_of("https://example.test/a/b?x=1"), "example.test")

    def test_the_query_is_dropped(self):
        self.assertNotIn("token", history.host_of("https://example.test/a?token=SECRET"))

    def test_the_site_is_lower_case(self):
        self.assertEqual(history.host_of("https://Example.TEST/a"), "example.test")

    def test_a_port_is_not_part_of_the_site(self):
        self.assertEqual(history.host_of("https://example.test:8443/a"), "example.test")

    def test_a_plain_http_link_is_allowed(self):
        self.assertEqual(history.host_of("http://example.test/a"), "example.test")

    def test_another_scheme_is_refused(self):
        with self.assertRaises(ValueError):
            history.host_of("ftp://example.test/a")

    def test_a_link_without_a_site_is_refused(self):
        with self.assertRaises(ValueError):
            history.host_of("https:///a")


class EntryTests(unittest.TestCase):
    def test_a_row_carries_the_name_the_site_and_the_time(self):
        built = history.entry(started(), "2027-01-01T06:00:00")
        self.assertEqual(built["name"], "setup.exe")
        self.assertEqual(built["host"], "example.test")
        self.assertEqual(built["at"], "2027-01-01T06:00:00")

    def test_a_row_keeps_the_state_of_the_download(self):
        built = history.entry(started(), "2027-01-01T06:00:00")
        self.assertEqual(built["state"], flow.WAITING_SCAN)

    def test_a_row_does_not_keep_the_full_address(self):
        built = history.entry(started("https://example.test/a?token=SECRET"), "2027-01-01T06:00:00")
        self.assertNotIn("SECRET", str(built))

    def test_a_row_needs_a_time(self):
        with self.assertRaises(ValueError):
            history.entry(started(), "")

    def test_a_row_needs_a_record(self):
        with self.assertRaises(ValueError):
            history.entry("setup.exe", "2027-01-01T06:00:00")

    def test_a_negative_size_is_refused(self):
        record = started()
        record["size"] = -1
        with self.assertRaises(ValueError):
            history.entry(record, "2027-01-01T06:00:00")

    def test_the_row_does_not_share_the_steps_list(self):
        record = started()
        built = history.entry(record, "2027-01-01T06:00:00")
        built["steps"].append("extra")
        self.assertNotIn("extra", record["steps"])


class AppendTests(unittest.TestCase):
    def test_a_row_is_added_at_the_end(self):
        rows = history.append([row()], row("2027-01-01T07:00:00"))
        self.assertEqual([item["at"] for item in rows],
                         ["2027-01-01T06:00:00", "2027-01-01T07:00:00"])

    def test_the_oldest_row_falls_off_at_the_limit(self):
        rows = [row("2027-01-01T0{}:00:00".format(number)) for number in range(3)]
        grown = history.append(rows, row("2027-01-01T09:00:00"), limit=3)
        self.assertEqual(len(grown), 3)
        self.assertEqual(grown[-1]["at"], "2027-01-01T09:00:00")
        self.assertNotIn("2027-01-01T00:00:00", [item["at"] for item in grown])

    def test_the_old_list_is_not_changed(self):
        rows = [row()]
        history.append(rows, row("2027-01-01T07:00:00"))
        self.assertEqual(len(rows), 1)

    def test_a_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            history.append([], row(), limit=0)

    def test_a_row_without_a_site_is_refused(self):
        with self.assertRaises(ValueError):
            history.append([], {"name": "setup.exe"})

    def test_rows_must_be_a_list(self):
        with self.assertRaises(ValueError):
            history.append("rows", row())


class SummaryTests(unittest.TestCase):
    def test_an_empty_record_says_zero(self):
        self.assertEqual(history.summary([])["total"], 0)

    def test_the_states_are_counted(self):
        rows = [row(state=flow.REFUSED), row(state=flow.REFUSED), row(state=flow.ALLOWED)]
        self.assertEqual(history.summary(rows)["by_state"][flow.REFUSED], 2)

    def test_the_newest_time_is_reported(self):
        rows = [row("2027-01-01T06:00:00"), row("2027-01-01T08:00:00")]
        self.assertEqual(history.summary(rows)["newest"], "2027-01-01T08:00:00")


class ClearTests(unittest.TestCase):
    def test_nothing_is_clearable_below_the_keep_count(self):
        self.assertEqual(history.clearable([row()], keep=20), [])

    def test_only_the_old_rows_are_clearable(self):
        rows = [row("2027-01-01T0{}:00:00".format(number)) for number in range(5)]
        self.assertEqual([item["at"] for item in history.clearable(rows, keep=2)],
                         ["2027-01-01T00:00:00", "2027-01-01T01:00:00", "2027-01-01T02:00:00"])

    def test_clearing_leaves_the_newest_rows(self):
        rows = [row("2027-01-01T0{}:00:00".format(number)) for number in range(5)]
        self.assertEqual(len(history.keep_newest(rows, keep=2)), 2)

    def test_clearing_never_empties_the_record(self):
        rows = [row("2027-01-01T0{}:00:00".format(number)) for number in range(5)]
        self.assertTrue(history.keep_newest(rows, keep=1))

    def test_a_keep_count_must_be_positive(self):
        with self.assertRaises(ValueError):
            history.clearable([row()], keep=0)


class LineTests(unittest.TestCase):
    def test_the_line_names_the_file_and_the_site(self):
        text = history.line(row())
        self.assertIn("setup.exe", text)
        self.assertIn("example.test", text)

    def test_a_line_needs_a_row(self):
        with self.assertRaises(ValueError):
            history.line({"name": "setup.exe"})


if __name__ == "__main__":
    unittest.main()
