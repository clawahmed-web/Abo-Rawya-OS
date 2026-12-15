import unittest
from windows_boot_capture import capture_schedule

class ScheduleTests(unittest.TestCase):
    def test_full(self):
        self.assertEqual(capture_schedule('full'), (30, 30))
    def test_quick(self):
        self.assertEqual(capture_schedule('quick'), (12, 15))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            capture_schedule('invalid')

if __name__ == '__main__':
    unittest.main()
