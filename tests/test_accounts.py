"""An account is remembered; its password never is."""
import json
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import accounts


class AddTests(unittest.TestCase):
    def test_an_account_is_kept(self):
        kept = accounts.Accounts().add("GitHub", "حساب العمل", "ahmed-dev")
        self.assertEqual(kept["service"], "GitHub")

    def test_the_record_says_no_password_is_stored(self):
        self.assertFalse(accounts.Accounts().add("GitHub", "عمل", "ahmed")["password_stored"])

    def test_a_password_offered_is_refused(self):
        with self.assertRaises(ValueError):
            accounts.Accounts().add("GitHub", "عمل", "ahmed", password="hunter2")

    def test_the_refusal_says_where_a_password_belongs(self):
        with self.assertRaises(ValueError) as caught:
            accounts.Accounts().add("GitHub", "عمل", "ahmed", token="abc")
        self.assertIn("كلمة السر", str(caught.exception))

    def test_an_empty_service_is_refused(self):
        with self.assertRaises(ValueError):
            accounts.Accounts().add("  ", "عمل", "ahmed")

    def test_an_empty_user_name_is_refused(self):
        with self.assertRaises(ValueError):
            accounts.Accounts().add("GitHub", "عمل", " ")

    def test_the_same_account_twice_is_refused(self):
        store = accounts.Accounts()
        store.add("GitHub", "عمل", "ahmed")
        with self.assertRaises(ValueError):
            store.add("GitHub", "تاني", "ahmed")

    def test_two_services_with_the_same_name_are_fine(self):
        store = accounts.Accounts()
        store.add("GitHub", "عمل", "ahmed")
        store.add("GitLab", "عمل", "ahmed")
        self.assertEqual(store.report()["total"], 2)

    def test_an_account_starts_signed_out(self):
        self.assertFalse(accounts.Accounts().add("GitHub", "عمل", "ahmed")["signed_in"])


class SignInTests(unittest.TestCase):
    def setUp(self):
        self.store = accounts.Accounts()
        self.store.add("GitHub", "عمل", "ahmed")

    def test_signing_in_is_recorded_with_a_date(self):
        record = self.store.signed_in("GitHub", "ahmed")
        self.assertTrue(record["signed_in"])
        self.assertTrue(record["last_sign_in"])

    def test_signing_in_still_stores_no_password(self):
        self.assertFalse(self.store.signed_in("GitHub", "ahmed")["password_stored"])

    def test_signing_out_clears_it(self):
        self.store.signed_in("GitHub", "ahmed")
        self.assertTrue(self.store.signed_out("GitHub", "ahmed"))
        self.assertFalse(self.store.find("GitHub", "ahmed")["signed_in"])

    def test_signing_out_something_absent_says_so(self):
        self.assertFalse(self.store.signed_out("GitHub", "nobody"))

    def test_signing_in_an_unknown_account_is_an_error(self):
        with self.assertRaises(KeyError):
            self.store.signed_in("GitHub", "nobody")


class ListTests(unittest.TestCase):
    def setUp(self):
        self.store = accounts.Accounts()
        self.store.add("GitHub", "عمل", "ahmed")
        self.store.add("GitHub", "شخصي", "ahmed2")
        self.store.add("Cloudflare", "مشروع", "ahmed")

    def test_the_accounts_of_one_service_are_listed(self):
        self.assertEqual(len(self.store.for_service("GitHub")), 2)

    def test_removing_says_whether_it_was_there(self):
        self.assertTrue(self.store.remove("GitHub", "ahmed"))
        self.assertFalse(self.store.remove("GitHub", "ahmed"))

    def test_the_report_counts_the_accounts_per_service(self):
        report = self.store.report()
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["services"]["GitHub"], 2)

    def test_the_report_says_no_password_is_stored(self):
        self.assertFalse(self.store.report()["password_stored"])

    def test_the_report_counts_who_is_signed_in(self):
        self.store.signed_in("GitHub", "ahmed")
        self.assertEqual(self.store.report()["signed_in"], 1)

    def test_no_record_in_the_list_carries_a_value(self):
        self.assertNotIn("hunter2", json.dumps(self.store.for_service("GitHub"), ensure_ascii=False))

    def test_finding_an_unknown_account_is_an_error(self):
        with self.assertRaises(KeyError):
            self.store.find("GitHub", "nobody")


if __name__ == "__main__":
    unittest.main()
