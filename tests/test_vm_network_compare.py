import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_network_compare import compare_guest_network_reports
UUID="12345678-1234-1234-1234-123456789abc"

def reports():
 return (
  {"uuid":UUID,"leases":[
   {"mac":"52:54:00:12:34:56","ip":"192.168.122.10"},
   {"mac":"52:54:00:12:34:57","ip":"192.168.122.11"},
   {"mac":"52:54:00:12:34:58","ip":"192.168.122.12"}]},
  {"uuid":UUID,"interfaces":[
   {"name":"eth0","mac":"52:54:00:12:34:56","addresses":[{"ip":"192.168.122.10"}]},
   {"name":"eth1","mac":"52:54:00:12:34:57","addresses":[{"ip":"192.168.122.99"}]},
   {"name":"eth2","mac":"52:54:00:12:34:59","addresses":[{"ip":"10.0.0.2"}]},
   {"name":"eth3","mac":"","addresses":[]}]}
 )

class GuestNetworkCompareTests(unittest.TestCase):
 def test_classifies_match_mismatch_static_and_missing_mac(self):
  leases,agent=reports();result=compare_guest_network_reports(leases,agent)
  self.assertEqual([x["status"] for x in result["comparisons"]],["matched","address-mismatch","no-dhcp-lease-for-mac","mac-unavailable"])
  self.assertEqual(result["unmatched_lease_macs"],["52:54:00:12:34:58"])
  self.assertEqual(result["counts"]["matched"],1)
  self.assertEqual(result["evidence"],"snapshot-correlation-only")
 def test_rejects_different_or_invalid_guest_ids(self):
  leases,agent=reports();agent["uuid"]="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
  with self.assertRaisesRegex(ValueError,"different guests"):compare_guest_network_reports(leases,agent)
  leases["uuid"]="bad"
  with self.assertRaises(ValueError):compare_guest_network_reports(leases,agent)
 def test_rejects_invalid_report_shapes(self):
  with self.assertRaises(ValueError):compare_guest_network_reports({}, {})
  leases,agent=reports();leases["leases"]=None
  with self.assertRaises(ValueError):compare_guest_network_reports(leases,agent)
 def test_does_not_mutate_input_reports(self):
  leases,agent=reports();before=(repr(leases),repr(agent))
  compare_guest_network_reports(leases,agent)
  self.assertEqual(before,(repr(leases),repr(agent)))

if __name__=="__main__":unittest.main()
