"""A game row says what is true on this machine, not what a forum said."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import games_matrix


def row(**changes):
    entry = {"name": "Genshin Impact", "anticheat": "custom", "linux": "gold"}
    entry.update(changes)
    return entry


class NameTests(unittest.TestCase):
    def test_a_missing_name_is_refused(self):
        self.assertEqual(games_matrix.game(row(name=None))["reason"], games_matrix.NO_NAME)

    def test_a_blank_name_is_refused(self):
        self.assertEqual(games_matrix.game(row(name="   "))["reason"], games_matrix.NO_NAME)

    def test_a_name_is_trimmed_and_squeezed(self):
        self.assertEqual(games_matrix.game(row(name="  Genshin   Impact "))["name"], "Genshin Impact")

    def test_a_row_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            games_matrix.game("Genshin Impact")


class AnticheatTests(unittest.TestCase):
    def test_an_unknown_anticheat_is_refused(self):
        self.assertEqual(games_matrix.game(row(anticheat="vanguard"))["reason"], games_matrix.BAD_ANTICHEAT)

    def test_no_anticheat_is_the_default(self):
        entry = row()
        del entry["anticheat"]
        self.assertEqual(games_matrix.game(entry)["anticheat"], "none")

    def test_anticheat_is_lowercased(self):
        self.assertEqual(games_matrix.game(row(anticheat="EAC"))["anticheat"], "eac")

    def test_a_kernel_anticheat_cannot_be_claimed_playable(self):
        self.assertEqual(games_matrix.game(row(anticheat="kernel", linux="gold"))["reason"], games_matrix.KERNEL_BLOCKED)

    def test_a_kernel_anticheat_is_accepted_when_blocked(self):
        self.assertTrue(games_matrix.game(row(anticheat="kernel", linux="blocked"))["ok"])

    def test_a_blocked_game_is_not_playable(self):
        self.assertFalse(games_matrix.game(row(anticheat="kernel", linux="blocked"))["playable"])


class StateTests(unittest.TestCase):
    def test_a_missing_state_is_refused(self):
        entry = row()
        del entry["linux"]
        self.assertEqual(games_matrix.game(entry)["reason"], games_matrix.BAD_STATE)

    def test_an_unknown_state_is_refused(self):
        self.assertEqual(games_matrix.game(row(linux="maybe"))["reason"], games_matrix.BAD_STATE)

    def test_works_is_playable(self):
        self.assertTrue(games_matrix.game(row(linux="works"))["playable"])

    def test_silver_is_playable(self):
        self.assertTrue(games_matrix.game(row(linux="silver"))["playable"])

    def test_broken_is_not_playable(self):
        self.assertFalse(games_matrix.game(row(linux="broken"))["playable"])

    def test_the_state_is_lowercased(self):
        self.assertEqual(games_matrix.game(row(linux="GOLD"))["linux"], "gold")


class MeasurementTests(unittest.TestCase):
    def test_a_number_without_a_place_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=60))["reason"], games_matrix.WINDOWS_NUMBER)

    def test_a_number_measured_in_a_vm_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=60, measured_on="vm"))["reason"], games_matrix.WINDOWS_NUMBER)

    def test_a_number_copied_from_windows_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=60, measured_on="windows"))["reason"], games_matrix.WINDOWS_NUMBER)

    def test_a_bare_metal_number_is_accepted(self):
        self.assertEqual(games_matrix.game(row(fps=58, measured_on="bare-metal"))["fps"], 58)

    def test_a_zero_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=0, measured_on="bare-metal"))["reason"], games_matrix.BAD_FPS)

    def test_a_negative_number_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=-5, measured_on="bare-metal"))["reason"], games_matrix.BAD_FPS)

    def test_a_word_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps="fast", measured_on="bare-metal"))["reason"], games_matrix.BAD_FPS)

    def test_a_boolean_is_refused(self):
        self.assertEqual(games_matrix.game(row(fps=True, measured_on="bare-metal"))["reason"], games_matrix.BAD_FPS)

    def test_a_playable_game_without_a_number_needs_one(self):
        self.assertTrue(games_matrix.game(row(linux="works"))["needs_measurement"])

    def test_a_blocked_game_does_not_need_a_number(self):
        self.assertFalse(games_matrix.game(row(anticheat="kernel", linux="blocked"))["needs_measurement"])

    def test_a_measured_game_does_not_need_one(self):
        self.assertFalse(games_matrix.game(row(fps=58, measured_on="bare-metal"))["needs_measurement"])


class MatrixTests(unittest.TestCase):
    def test_a_matrix_must_be_a_list(self):
        self.assertEqual(games_matrix.matrix({"name": "x"})["reason"], games_matrix.NOT_A_LIST)

    def test_an_empty_matrix_is_accepted(self):
        self.assertTrue(games_matrix.matrix([])["ok"])

    def test_a_duplicate_game_is_refused(self):
        entries = [row(name="PUBG", anticheat="kernel", linux="blocked"),
                   row(name="pubg", anticheat="kernel", linux="blocked")]
        self.assertEqual(games_matrix.matrix(entries)["reason"], games_matrix.DUPLICATE)

    def test_one_bad_row_refuses_the_whole_matrix(self):
        entries = [row(), row(name="PUBG", anticheat="kernel", linux="gold")]
        self.assertEqual(games_matrix.matrix(entries)["reason"], games_matrix.KERNEL_BLOCKED)
        self.assertEqual(games_matrix.matrix(entries)["rows"], [])

    def test_playable_games_rank_above_blocked_ones(self):
        entries = [row(name="PUBG", anticheat="kernel", linux="blocked"), row()]
        rows = games_matrix.matrix(entries)["rows"]
        self.assertEqual(rows[0]["name"], "Genshin Impact")
        self.assertEqual(rows[-1]["name"], "PUBG")

    def test_a_measured_game_ranks_above_an_unmeasured_one(self):
        entries = [row(name="A Game"), row(name="B Game", fps=30, measured_on="bare-metal")]
        rows = games_matrix.matrix(entries)["rows"]
        self.assertEqual(rows[0]["name"], "B Game")

    def test_the_higher_number_ranks_higher(self):
        entries = [row(name="Slow", fps=25, measured_on="bare-metal"),
                   row(name="Fast", fps=90, measured_on="bare-metal")]
        self.assertEqual([r["name"] for r in games_matrix.matrix(entries)["rows"]], ["Fast", "Slow"])

    def test_ranks_start_at_one_and_are_continuous(self):
        entries = [row(name="One"), row(name="Two", fps=30, measured_on="bare-metal"), row(name="Three")]
        rows = games_matrix.matrix(entries)["rows"]
        self.assertEqual([r["rank"] for r in rows], [1, 2, 3])


class PlanTests(unittest.TestCase):
    def test_only_playable_unmeasured_games_are_planned(self):
        entries = [row(name="Needs"), row(name="Has", fps=40, measured_on="bare-metal"),
                   row(name="Dead", linux="broken"), row(name="Blocked", anticheat="kernel", linux="blocked")]
        self.assertEqual(games_matrix.measurement_plan(games_matrix.matrix(entries)), ["Needs"])

    def test_a_refused_matrix_plans_nothing(self):
        self.assertEqual(games_matrix.measurement_plan({"ok": False, "reason": "x", "rows": []}), [])

    def test_a_plan_needs_a_matrix(self):
        with self.assertRaises(ValueError):
            games_matrix.measurement_plan({"rows": []})


class LineTests(unittest.TestCase):
    def test_a_refusal_is_one_line(self):
        text = games_matrix.line(games_matrix.matrix([row(anticheat="kernel", linux="gold")]))
        self.assertIn(games_matrix.KERNEL_BLOCKED, text)
        self.assertNotIn("\n", text)

    def test_a_matrix_line_counts_playable_and_measured(self):
        entries = [row(name="A", fps=50, measured_on="bare-metal"), row(name="B"),
                   row(name="C", anticheat="kernel", linux="blocked")]
        text = games_matrix.line(games_matrix.matrix(entries))
        self.assertIn("3", text)
        self.assertIn("2", text)
        self.assertNotIn("\n", text)

    def test_a_matrix_with_nothing_playable_says_so(self):
        text = games_matrix.line(games_matrix.matrix([row(anticheat="kernel", linux="blocked")]))
        self.assertIn("مفيش", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            games_matrix.line({"rows": []})


if __name__ == "__main__":
    unittest.main()
