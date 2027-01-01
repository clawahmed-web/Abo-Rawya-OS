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

class RateTests(unittest.TestCase):
    def test_network_bytes_skips_the_two_header_lines(self):
        text=("Inter-|   Receive                                                |  Transmit\n"
              " face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed\n"
              "    lo:    1000      10    0    0    0     0          0         0     1000      10    0    0    0     0       0          0\n"
              "  eth0:  500000     400    0    0    0     0          0         0   200000     300    0    0    0     0       0          0\n")
        self.assertEqual(network_bytes(text),{"lo":(1000,1000),"eth0":(500000,200000)})

    def test_a_short_or_broken_line_is_left_out(self):
        text="eth0: 1 2 3\neth1: x 0 0 0 0 0 0 0 5\neth2: 10 0 0 0 0 0 0 0 20\n"
        self.assertEqual(network_bytes(text),{"eth2":(10,20)})

    def test_network_rate_is_per_second_and_per_interface(self):
        rates=network_rate({"eth0":(1000,500),"wlan0":(10,10)},
                           {"eth0":(3000,1500),"wlan0":(20,30)},2)
        self.assertEqual(rates,{"eth0":(1000,500),"wlan0":(5,10)})

    def test_network_rate_refuses_what_it_cannot_divide(self):
        self.assertEqual(network_rate({"eth0":(1,1)},{"eth0":(2,2)},0),{})
        self.assertEqual(network_rate(None,{"eth0":(2,2)},2),{})
        self.assertEqual(network_rate({"eth0":(5,5)},{"eth0":(1,1)},2),{})

    def test_an_interface_that_appeared_has_no_rate_yet(self):
        self.assertEqual(network_rate({"eth0":(1,1)},{"eth0":(3,3),"wlan0":(9,9)},2),
                         {"eth0":(1,1)})

    def test_disk_sectors_reads_the_fields_and_skips_loop_and_ram(self):
        text=("   8       0 sda 100 0 2000 0 50 0 4000 0 0 0 0\n"
              "   7       0 loop0 5 0 10 0 5 0 10 0 0 0 0\n"
              "   1       0 ram0 1 0 2 0 1 0 2 0 0 0 0\n"
              " 253       0 vda 10 0 300 0 20 0 600 0 0 0 0\n")
        self.assertEqual(disk_sectors(text),{"sda":(2000,4000),"vda":(300,600)})

    def test_disk_rate_is_bytes_per_second(self):
        rates=disk_rate({"sda":(10,20)},{"sda":(30,60)},2)
        self.assertEqual(rates,{"sda":(5120,10240)})
        self.assertEqual(disk_rate({"sda":(10,20)},{"sda":(30,60)},2,sector_bytes=0),{})

    def test_brightness_percent(self):
        self.assertEqual(brightness_percent("120","255"),47)
        self.assertEqual(brightness_percent("255","255"),100)
        self.assertIsNone(brightness_percent("10","0"))
        self.assertIsNone(brightness_percent("abc","255"))
        self.assertIsNone(brightness_percent("999","255"))

    def test_brightness_reads_the_first_backlight_that_answers(self):
        with tempfile.TemporaryDirectory() as d:
            first=Path(d)/"intel_backlight";first.mkdir()
            (first/"brightness").write_text("100")
            (first/"max_brightness").write_text("400")
            self.assertEqual(brightness(Path(d)),25)
            self.assertIsNone(brightness(Path(d)/"nothing-here"))
