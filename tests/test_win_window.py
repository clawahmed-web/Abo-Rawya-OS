"""A guest window is only opened when the guest can actually answer."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import win_window

HOST = {
    "vm_state": "running",
    "address": "192.168.122.41",
    "user": "ahmed",
    "rdp_enabled": True,
    "apps": [{"path": "C:\\Tools\\calc.exe"}],
}


def host(**changes):
    request = dict(HOST)
    request.update(changes)
    return request


class StateTests(unittest.TestCase):
    def test_a_stopped_guest_is_refused(self):
        self.assertEqual(win_window.plan(host(vm_state="shut off"))["reason"], win_window.NOT_RUNNING)

    def test_a_paused_guest_is_refused(self):
        self.assertEqual(win_window.plan(host(vm_state="paused"))["reason"], win_window.NOT_RUNNING)

    def test_a_missing_state_is_refused(self):
        request = host()
        del request["vm_state"]
        self.assertEqual(win_window.plan(request)["reason"], win_window.NOT_RUNNING)

    def test_a_refused_plan_carries_no_windows(self):
        self.assertEqual(win_window.plan(host(vm_state="shut off"))["windows"], [])


class AddressTests(unittest.TestCase):
    def test_a_missing_address_is_refused(self):
        self.assertEqual(win_window.plan(host(address=None))["reason"], win_window.NO_ADDRESS)

    def test_an_empty_address_is_refused(self):
        self.assertEqual(win_window.plan(host(address="   "))["reason"], win_window.NO_ADDRESS)

    def test_an_address_with_a_space_is_refused(self):
        self.assertEqual(win_window.plan(host(address="192.168.1.4 x"))["reason"], win_window.BAD_ADDRESS)

    def test_traversal_in_an_address_is_refused(self):
        self.assertEqual(win_window.plan(host(address="a..b"))["reason"], win_window.BAD_ADDRESS)

    def test_an_ipv4_address_is_accepted(self):
        self.assertEqual(win_window.plan(host(address="10.0.2.15"))["host"]["address"], "10.0.2.15")

    def test_a_hostname_is_accepted(self):
        self.assertEqual(win_window.plan(host(address="win-guest.local"))["host"]["address"], "win-guest.local")

    def test_an_address_is_trimmed(self):
        self.assertEqual(win_window.plan(host(address="  10.0.2.15 "))["host"]["address"], "10.0.2.15")


class UserTests(unittest.TestCase):
    def test_a_missing_user_is_refused(self):
        self.assertEqual(win_window.plan(host(user=None))["reason"], win_window.NO_USER)

    def test_a_blank_user_is_refused(self):
        self.assertEqual(win_window.plan(host(user="  "))["reason"], win_window.NO_USER)

    def test_a_domain_user_is_accepted(self):
        self.assertEqual(win_window.plan(host(user="GUEST\\ahmed"))["host"]["user"], "GUEST\\ahmed")


class RemoteDesktopTests(unittest.TestCase):
    def test_a_closed_remote_desktop_is_refused(self):
        self.assertEqual(win_window.plan(host(rdp_enabled=False))["reason"], win_window.RDP_OFF)

    def test_a_missing_remote_desktop_flag_is_refused(self):
        request = host()
        del request["rdp_enabled"]
        self.assertEqual(win_window.plan(request)["reason"], win_window.RDP_OFF)


class AppTests(unittest.TestCase):
    def test_apps_must_be_a_list(self):
        self.assertEqual(win_window.plan(host(apps="calc"))["reason"], win_window.NOT_A_LIST)

    def test_an_empty_list_is_refused(self):
        self.assertEqual(win_window.plan(host(apps=[]))["reason"], win_window.NO_APPS)

    def test_a_missing_path_is_refused(self):
        self.assertEqual(win_window.plan(host(apps=[{"label": "Calc"}]))["reason"], win_window.NO_APP)

    def test_a_blank_path_is_refused(self):
        self.assertEqual(win_window.plan(host(apps=[{"path": "  "}]))["reason"], win_window.NO_APP)

    def test_a_relative_path_is_refused(self):
        self.assertEqual(
            win_window.plan(host(apps=[{"path": "Tools\\calc.exe"}]))["reason"], win_window.BAD_APP)

    def test_a_unix_path_is_refused(self):
        self.assertEqual(
            win_window.plan(host(apps=[{"path": "/usr/bin/calc"}]))["reason"], win_window.BAD_APP)

    def test_a_path_is_trimmed(self):
        result = win_window.plan(host(apps=[{"path": "  C:\\Tools\\calc.exe  "}]))
        self.assertEqual(result["windows"][0]["path"], "C:\\Tools\\calc.exe")

    def test_the_label_falls_back_to_the_program_name(self):
        self.assertEqual(win_window.window({"path": "C:\\Tools\\notepad++.exe"})["label"], "notepad++")

    def test_a_given_label_is_kept(self):
        self.assertEqual(win_window.window({"path": "C:\\Tools\\calc.exe", "label": "Calculator"})["label"], "Calculator")

    def test_a_path_with_no_program_name_has_no_label(self):
        self.assertEqual(win_window.window({"path": "C:\\"})["reason"], win_window.NO_LABEL)

    def test_the_same_label_twice_is_refused(self):
        apps = [{"path": "C:\\a\\calc.exe", "label": "Calc"}, {"path": "C:\\b\\calc.exe", "label": "calc"}]
        self.assertEqual(win_window.plan(host(apps=apps))["reason"], win_window.DUPLICATE)

    def test_two_distinct_labels_are_accepted(self):
        apps = [{"path": "C:\\a\\calc.exe"}, {"path": "C:\\b\\word.exe"}]
        self.assertEqual(len(win_window.plan(host(apps=apps))["windows"]), 2)

    def test_arguments_must_be_strings(self):
        with self.assertRaises(ValueError):
            win_window.window({"path": "C:\\Tools\\calc.exe", "args": [1]})

    def test_a_window_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            win_window.window(["C:\\Tools\\calc.exe"])


class SecretTests(unittest.TestCase):
    def test_a_password_in_the_plan_is_refused(self):
        self.assertEqual(win_window.plan(host(password="hunter2"))["reason"], win_window.PASSWORD_REFUSED)

    def test_a_capitalised_password_is_refused(self):
        self.assertEqual(win_window.plan(host(Password="hunter2"))["reason"], win_window.PASSWORD_REFUSED)

    def test_a_pin_in_the_plan_is_refused(self):
        self.assertEqual(win_window.plan(host(pin="1234"))["reason"], win_window.PASSWORD_REFUSED)

    def test_a_refused_secret_never_reaches_a_window(self):
        result = win_window.plan(host(secret="x"))
        self.assertEqual(result["windows"], [])


class ArgumentTests(unittest.TestCase):
    def setUp(self):
        self.result = win_window.plan(host())
        self.argv = self.result["windows"][0]["argv"]

    def test_the_connection_comes_first(self):
        self.assertEqual(self.argv[0], "xfreerdp")
        self.assertEqual(self.argv[1], "/v:192.168.122.41")
        self.assertEqual(self.argv[2], "/u:ahmed")

    def test_the_program_is_the_remote_application(self):
        self.assertIn("/app:program:C:\\Tools\\calc.exe", self.argv)

    def test_the_label_names_the_window(self):
        self.assertIn("/app:name:calc", self.argv)

    def test_no_password_argument_is_ever_built(self):
        joined = " ".join(self.argv)
        self.assertNotIn("/p:", joined)
        self.assertNotIn("password", joined.lower())

    def test_extra_arguments_become_the_command_line(self):
        result = win_window.plan(host(apps=[{"path": "C:\\Tools\\calc.exe", "args": ["/x", "/y"]}]))
        self.assertIn("/app:cmd:/x /y", result["windows"][0]["argv"])

    def test_arguments_need_a_host_and_a_window(self):
        with self.assertRaises(ValueError):
            win_window.arguments("192.168.122.41", {"label": "calc"})


class FileTests(unittest.TestCase):
    def setUp(self):
        self.rdp = win_window.plan(host())["windows"][0]["rdp"]

    def test_the_file_prompts_for_credentials(self):
        self.assertIn("prompt for credentials:i:1", self.rdp)

    def test_the_file_carries_no_password(self):
        self.assertNotIn("password", self.rdp.lower().replace("prompt for credentials", ""))

    def test_the_file_points_at_the_address(self):
        self.assertIn("full address:s:192.168.122.41", self.rdp)

    def test_the_file_opens_the_program_as_an_application(self):
        self.assertIn("remoteapplicationmode:i:1", self.rdp)
        self.assertIn("remoteapplicationprogram:s:C:\\Tools\\calc.exe", self.rdp)

    def test_the_file_uses_windows_line_endings(self):
        self.assertTrue(self.rdp.endswith("\r\n"))

    def test_a_file_needs_a_host_and_a_window(self):
        with self.assertRaises(ValueError):
            win_window.rdp_text({"address": "10.0.2.15"}, "calc")


class LineTests(unittest.TestCase):
    def test_a_refusal_is_one_line(self):
        text = win_window.line(win_window.plan(host(vm_state="shut off")))
        self.assertIn(win_window.NOT_RUNNING, text)
        self.assertNotIn("\n", text)

    def test_a_plan_is_one_line_with_the_names(self):
        apps = [{"path": "C:\\a\\calc.exe"}, {"path": "C:\\b\\word.exe"}]
        text = win_window.line(win_window.plan(host(apps=apps)))
        self.assertIn("calc", text)
        self.assertIn("word", text)
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            win_window.line({"windows": []})


if __name__ == "__main__":
    unittest.main()
