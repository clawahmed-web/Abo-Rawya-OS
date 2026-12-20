import sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_dhcp_leases import inspect_guest_dhcp_leases

UUID="12345678-1234-1234-1234-123456789abc"
TABLE=""" Name MAC Protocol Address
------------------------------------------------------------
 vnet0 52:54:00:12:34:56 ipv4 192.168.122.101/24
 vnet1 52:54:00:12:34:57 ipv6 2001:db8::10/64
"""

class GuestDhcpLeaseTests(unittest.TestCase):
    def runner_for(self, output=TABLE, rc=0):
        calls=[]
        def runner(args,**kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args,rc,output,"lease lookup failed" if rc else "")
        return calls,runner

    def test_parses_ipv4_and_ipv6_lease_rows_read_only(self):
        calls,runner=self.runner_for()
        result=inspect_guest_dhcp_leases(UUID,finder=lambda _: "virsh",runner=runner)
        self.assertEqual(result["lease_count"],2)
        self.assertEqual(result["leases"][0]["ip"],"192.168.122.101")
        self.assertEqual(result["leases"][0]["prefix"],24)
        self.assertEqual(result["leases"][1]["ip"],"2001:db8::10")
        self.assertEqual(result["source"],"lease")
        self.assertIn("domifaddr",calls[0])
        self.assertIn("lease",calls[0])
        self.assertNotIn("net-start",calls[0])

    def test_empty_or_invalid_rows_report_no_lease(self):
        _,runner=self.runner_for(" Name MAC Protocol Address\n bad row\n vnet0 52:54:00:12:34:56 ipv4 not-an-ip")
        result=inspect_guest_dhcp_leases(UUID,finder=lambda _: "virsh",runner=runner)
        self.assertEqual(result["leases"],[])

    def test_rejects_invalid_uuid_remote_uri_and_missing_virsh(self):
        with self.assertRaises(ValueError): inspect_guest_dhcp_leases("bad")
        with self.assertRaises(ValueError): inspect_guest_dhcp_leases(UUID,"qemu+ssh://host/system")
        with self.assertRaises(FileNotFoundError): inspect_guest_dhcp_leases(UUID,finder=lambda _:None)

    def test_reports_libvirt_failure(self):
        _,runner=self.runner_for(rc=1)
        with self.assertRaisesRegex(ValueError,"lease lookup failed"):
            inspect_guest_dhcp_leases(UUID,finder=lambda _: "virsh",runner=runner)

if __name__=="__main__": unittest.main()
