"""A guest snapshot fits only with the reserve kept, and never at the cost of the way back."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import vm_snapshot_budget as budget  # noqa: E402
import vm_snapshot_space as space  # noqa: E402


def snaps():
    return [
        {"name": "unverified", "size_gib": 5, "verified": False, "order": 1},
        {"name": "older", "size_gib": 10, "verified": True, "order": 2},
        {"name": "newest", "size_gib": 8, "verified": True, "order": 3},
    ]


class NeededTests(unittest.TestCase):
    def test_the_need_is_the_growth_plus_the_reserve(self):
        self.assertEqual(space.needed(20), 20 + budget.RESERVE_GIB)

    def test_a_zero_growth_still_needs_the_reserve(self):
        self.assertEqual(space.needed(0), space.RESERVE_GIB)

    def test_a_negative_growth_is_refused(self):
        with self.assertRaises(ValueError):
            space.needed(-1)

    def test_a_negative_reserve_is_refused(self):
        with self.assertRaises(ValueError):
            space.needed(10, -1)


class CreateTests(unittest.TestCase):
    def test_plenty_of_room_creates(self):
        self.assertEqual(space.plan(200, 20, snaps())["action"], space.CREATE)

    def test_the_reserve_is_counted_in_the_answer(self):
        self.assertEqual(space.plan(200, 20, snaps())["needed"], 20 + budget.RESERVE_GIB)

    def test_exactly_enough_room_creates(self):
        self.assertEqual(space.plan(20 + budget.RESERVE_GIB, 20, snaps())["action"], space.CREATE)

    def test_one_gigabyte_short_does_not_create(self):
        self.assertNotEqual(space.plan(19 + budget.RESERVE_GIB, 20, snaps())["action"], space.CREATE)


class CandidateTests(unittest.TestCase):
    def test_an_unverified_snapshot_is_a_candidate(self):
        names = [item["name"] for item in space.candidates(snaps())]
        self.assertEqual(names[0], "unverified")

    def test_the_newest_verified_snapshot_is_never_a_candidate(self):
        self.assertNotIn("newest", [item["name"] for item in space.candidates(snaps())])

    def test_an_older_verified_snapshot_is_a_candidate(self):
        self.assertIn("older", [item["name"] for item in space.candidates(snaps())])

    def test_no_verified_snapshot_means_no_candidates(self):
        only_unverified = [{"name": "a", "size_gib": 5, "verified": False}]
        self.assertEqual(space.candidates(only_unverified), [])

    def test_a_snapshot_needs_a_name(self):
        with self.assertRaises(ValueError):
            space.candidates([{"size_gib": 5}])

    def test_a_snapshot_needs_a_positive_size(self):
        with self.assertRaises(ValueError):
            space.candidates([{"name": "a", "size_gib": 0}])

    def test_the_candidates_are_a_list(self):
        with self.assertRaises(ValueError):
            space.candidates("snapshots")


class PruneTests(unittest.TestCase):
    def test_a_short_host_prunes_the_unverified_one_first(self):
        answer = space.plan(space.needed(5) - 1, 5, snaps())
        self.assertEqual(answer["action"], space.PRUNE_THEN_CREATE)
        self.assertEqual(answer["prune"][0], "unverified")

    def test_pruning_goes_on_until_the_room_is_there(self):
        answer = space.plan(space.needed(20) - 6, 20, snaps())
        self.assertEqual(answer["prune"], ["unverified", "older"])

    def test_the_way_back_is_kept_through_the_prune(self):
        answer = space.plan(space.needed(20) - 6, 20, snaps())
        self.assertNotIn("newest", answer["prune"])

    def test_pruning_stops_as_soon_as_it_is_enough(self):
        answer = space.plan(space.needed(5) - 1, 5, snaps())
        self.assertEqual(len(answer["prune"]), 1)


class RefuseTests(unittest.TestCase):
    def test_a_hopeless_shortfall_is_refused(self):
        self.assertEqual(space.plan(10, 500, snaps())["action"], space.REFUSE)

    def test_the_shortfall_is_named(self):
        answer = space.plan(10, 500, snaps())
        self.assertGreater(answer["shortfall"], 0)

    def test_a_refusal_names_the_prune_it_considered(self):
        answer = space.plan(10, 500, snaps())
        self.assertEqual(answer["prune"], ["unverified", "older"])


class BudgetTests(unittest.TestCase):
    def test_the_reserve_is_the_budget_modules_number(self):
        self.assertEqual(space.RESERVE_GIB, budget.RESERVE_GIB)

    def test_the_snapshot_limit_is_the_budget_modules_number(self):
        self.assertEqual(space.MAX_SNAPSHOTS, budget.MAX_SNAPSHOTS)

    def test_a_guest_at_the_limit_is_refused(self):
        at_limit = [{"name": "s{}".format(index), "size_gib": 5, "verified": True,
                     "order": index} for index in range(budget.MAX_SNAPSHOTS)]
        self.assertEqual(space.plan(10000, 10, at_limit)["action"], space.REFUSE)

    def test_the_limit_refusal_names_the_numbers(self):
        at_limit = [{"name": "s{}".format(index), "size_gib": 5, "verified": True,
                     "order": index} for index in range(budget.MAX_SNAPSHOTS)]
        reason = space.plan(10000, 10, at_limit)["reason"]
        self.assertIn(str(budget.MAX_SNAPSHOTS), reason)

    def test_a_guest_below_the_limit_is_not_refused_for_the_count(self):
        self.assertTrue(space.within_limit(snaps()))

    def test_pruning_is_not_suggested_when_the_limit_is_the_reason(self):
        at_limit = [{"name": "s{}".format(index), "size_gib": 5, "verified": True,
                     "order": index} for index in range(budget.MAX_SNAPSHOTS)]
        self.assertEqual(space.plan(10000, 10, at_limit)["prune"], [])


class DescribeTests(unittest.TestCase):
    def test_every_answer_has_a_line(self):
        self.assertTrue(space.describe(space.plan(200, 20, snaps())).strip())

    def test_a_description_needs_a_plan(self):
        with self.assertRaises(ValueError):
            space.describe({})


if __name__ == "__main__":
    unittest.main()
