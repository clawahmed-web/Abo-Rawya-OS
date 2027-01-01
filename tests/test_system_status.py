import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from system_status import *
class StatusTests(unittest.TestCase):
    def test_proc_fixture_and_bad_data(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            self.assertEqual(read_status(p,p/'power',p/'no-disk-here'),Status(None,None))
            (p/"meminfo").write_text("MemTotal: 1000 kB\nMemAvailable: 250 kB\n")
            (p/"uptime").write_text("3661.1 0.0")
            read=lambda:read_status(p,p/'power',p/'no-disk-here')
            self.assertEqual(read(),Status(75,3661,memory_free_gb=0.0,memory_total_gb=0.0))
            self.assertEqual(label(read()),"RAM 75% · Up 1h 1m")
        self.assertIsNone(memory_percent("MemTotal: 0 kB"))
        self.assertIsNone(uptime_seconds("nan"))
    def test_battery_missing_and_valid(self):
        with tempfile.TemporaryDirectory() as d:
            power=Path(d)
            self.assertEqual(battery_status(power),(None,None))
            b=power/"BAT0";b.mkdir()
            for name,value in (("type","Battery"),("capacity","73"),("status","Charging")):(b/name).write_text(value)
            self.assertEqual(battery_status(power),(73,True))
            self.assertIn("Battery 73% charging",label(Status(50,10,73,True)))
            (b/"capacity").write_text("999")
            self.assertEqual(battery_status(power),(None,None))
