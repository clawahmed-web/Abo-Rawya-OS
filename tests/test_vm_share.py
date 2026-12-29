"""A share is a hole in the wall: it gets a name, a mount point and a direction."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import vm_share


class PathTests(unittest.TestCase):
    def test_a_relative_path_is_refused(self):
        self.assertEqual(vm_share.share({"path": "srv/media"})["reason"], vm_share.BAD_PATH)

    def test_an_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            vm_share.share({"path": "  "})

    def test_traversal_is_refused(self):
        self.assertEqual(vm_share.share({"path": "/srv/../../etc"})["reason"], vm_share.TRAVERSAL)

    def test_the_root_is_refused(self):
        self.assertEqual(vm_share.share({"path": "/"})["reason"], vm_share.TOO_BROAD)

    def test_the_whole_home_is_refused(self):
        self.assertEqual(vm_share.share({"path": "/home"})["reason"], vm_share.TOO_BROAD)

    def test_a_system_directory_is_refused(self):
        self.assertEqual(vm_share.share({"path": "/etc"})["reason"], vm_share.TOO_BROAD)

    def test_a_normal_path_is_normalised(self):
        self.assertEqual(vm_share.share({"path": "/srv//media/"})["path"], "/srv/media")


class TagTests(unittest.TestCase):
    def test_the_name_falls_back_to_the_folder_name(self):
        self.assertEqual(vm_share.share({"path": "/srv/media"})["tag"], "media")

    def test_a_name_is_cleaned(self):
        self.assertEqual(vm_share.share({"path": "/srv/x", "tag": "My Share!"})["tag"], "my-share")

    def test_an_empty_name_falls_back_to_the_path(self):
        self.assertEqual(vm_share.share({"path": "/srv/x", "tag": "  "})["tag"], "x")

    def test_a_share_needs_a_usable_name(self):
        result = vm_share.share({"path": "/srv/---", "tag": "!!!"})
        self.assertFalse(result["ok"])


class MountTests(unittest.TestCase):
    def test_the_mount_point_follows_the_name(self):
        self.assertEqual(vm_share.share({"path": "/srv/media"})["mount"], "/mnt/media")

    def test_a_mount_point_must_be_absolute(self):
        self.assertEqual(vm_share.share({"path": "/srv/x", "mount": "mnt/x"})["reason"],
                         vm_share.NO_MOUNT)


class WriteTests(unittest.TestCase):
    def test_a_share_is_read_only_by_default(self):
        self.assertTrue(vm_share.share({"path": "/srv/media"})["read_only"])

    def test_write_access_is_given_when_asked(self):
        self.assertFalse(vm_share.share({"path": "/srv/media", "allow_write": True})["read_only"])

    def test_write_on_a_system_directory_is_refused(self):
        self.assertEqual(vm_share.share({"path": "/etc", "allow_write": True})["reason"],
                         vm_share.TOO_BROAD)


class ClipboardTests(unittest.TestCase):
    def test_the_default_direction_is_both(self):
        self.assertEqual(vm_share.share({"kind": "clipboard"})["direction"], "both")

    def test_one_way_is_allowed(self):
        self.assertEqual(vm_share.share({"kind": "clipboard", "direction": "to-guest"})["direction"],
                         "to-guest")

    def test_an_unknown_direction_is_refused(self):
        self.assertEqual(vm_share.share({"kind": "clipboard", "direction": "sideways"})["reason"],
                         vm_share.CLIPBOARD_DIRECTION)


class PlanTests(unittest.TestCase):
    def test_two_folders_and_a_clipboard_make_a_plan(self):
        result = vm_share.plan([{"path": "/srv/a"}, {"path": "/srv/b"}, {"kind": "clipboard"}])
        self.assertTrue(result["ok"])

    def test_a_duplicate_name_is_refused(self):
        result = vm_share.plan([{"path": "/srv/a"}, {"path": "/srv/b", "tag": "a"}])
        self.assertEqual(result["reason"], vm_share.DUPLICATE)

    def test_a_bad_share_fails_the_whole_plan(self):
        result = vm_share.plan([{"path": "/srv/a"}, {"path": "/"}])
        self.assertFalse(result["ok"])

    def test_a_plan_that_is_not_a_list_is_refused(self):
        self.assertEqual(vm_share.plan("/srv/a")["reason"], vm_share.NOT_A_LIST)

    def test_an_empty_plan_is_allowed(self):
        self.assertTrue(vm_share.plan([])["ok"])


class ArgumentTests(unittest.TestCase):
    def test_a_read_only_share_says_so(self):
        args = vm_share.arguments(vm_share.plan([{"path": "/srv/a"}]))
        self.assertIn("readonly=on", args[1])

    def test_a_writable_share_does_not(self):
        args = vm_share.arguments(vm_share.plan([{"path": "/srv/a", "allow_write": True}]))
        self.assertNotIn("readonly=on", args[1])

    def test_the_tag_is_in_the_argument(self):
        args = vm_share.arguments(vm_share.plan([{"path": "/srv/media"}]))
        self.assertIn("mount_tag=media", args[1])

    def test_a_clipboard_needs_no_folder_argument(self):
        self.assertEqual(vm_share.arguments(vm_share.plan([{"kind": "clipboard"}])), [])

    def test_a_refused_plan_has_no_arguments(self):
        self.assertEqual(vm_share.arguments(vm_share.plan([{"path": "/"}])), [])

    def test_arguments_need_a_plan(self):
        with self.assertRaises(ValueError):
            vm_share.arguments({"ok": True})


class LineTests(unittest.TestCase):
    def test_the_line_counts_folders_and_writable_ones(self):
        line = vm_share.line(vm_share.plan([{"path": "/srv/a"}, {"path": "/srv/b", "allow_write": True}]))
        self.assertIn("2 مجلد", line)
        self.assertIn("1 كتابة", line)

    def test_a_refusal_has_a_line(self):
        self.assertIn(vm_share.DUPLICATE,
                      vm_share.line(vm_share.plan([{"path": "/srv/a"}, {"path": "/srv/b", "tag": "a"}])))

    def test_a_line_needs_a_plan(self):
        with self.assertRaises(ValueError):
            vm_share.line({"shares": []})


if __name__ == "__main__":
    unittest.main()
