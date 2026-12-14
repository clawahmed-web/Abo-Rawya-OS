import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from system_status import *
class StatusTests(unittest.TestCase):
    def test_proc_fixture_and_bad_data(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            self.assertEqual(read_status(p),Status(None,None))
            (p/"meminfo").write_text("MemTotal: 1000 kB\nMemAvailable: 250 kB\n")
            (p/"uptime").write_text("3661.1 0.0")
            self.assertEqual(read_status(p),Status(75,3661))
            self.assertEqual(label(read_status(p)),"RAM 75% · Up 1h 1m")
        self.assertIsNone(memory_percent("MemTotal: 0 kB"))
        self.assertIsNone(uptime_seconds("nan"))
