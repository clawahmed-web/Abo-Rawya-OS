import unittest
from windows_iso_discovery import discover, official

class DiscoveryTests(unittest.TestCase):
    def test_links(self):
        self.assertEqual(discover('<a href="https://download.microsoft.com/a.iso">ISO</a><a href="https://microsoft.com.evil.test/a.iso">bad</a>'), ["https://download.microsoft.com/a.iso"])
        self.assertFalse(official("http://microsoft.com/a"))
        self.assertFalse(official("https://user@microsoft.com/a"))
