import sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from libvirt_network import inspect_default_network,start_default_nat
class LibvirtNetworkTests(unittest.TestCase):
    def setup_runner(self, active=False, mode="nat", start_rc=0, dhcp=True, dns=True):
        calls=[]
        ip="<ip address='192.168.122.1' netmask='255.255.255.0'>"
        if dhcp: ip+="<dhcp><range start='192.168.122.2' end='192.168.122.254'/></dhcp>"
        ip+="</ip>"
        dns_xml="<dns><forwarder addr='1.1.1.1'/></dns>" if dns else ""
        xml=f"<network><name>default</name><forward mode='{mode}'/><bridge name='virbr0'/>{ip}{dns_xml}</network>"
        def runner(args,**kwargs):
            calls.append(args)
            if "net-info" in args:
                return subprocess.CompletedProcess(args,0,"Name: default\\nActive: "+("yes" if active else "no")+"\\n","")
            if "net-dumpxml" in args: return subprocess.CompletedProcess(args,0,xml,"")
            if "net-start" in args: return subprocess.CompletedProcess(args,start_rc,"","failure" if start_rc else "")
            raise AssertionError(args)
        return calls,runner
    def test_inspection_is_read_only_and_reports_dhcp_dns(self):
        calls,runner=self.setup_runner()
        state=inspect_default_network(finder=lambda n:"/usr/bin/virsh",runner=runner)
        self.assertEqual(state["dhcp_ranges"],[{"start":"192.168.122.2","end":"192.168.122.254"}])
        self.assertEqual(state["dns_forwarders"],["1.1.1.1"])
        self.assertEqual(state["bridge"],"virbr0")
        self.assertEqual(len(calls),2)
        self.assertFalse(any("net-start" in c for c in calls))
    def test_missing_dhcp_and_dns_are_empty(self):
        _,runner=self.setup_runner(dhcp=False,dns=False)
        state=inspect_default_network(finder=lambda n:"/usr/bin/virsh",runner=runner)
        self.assertEqual(state["dhcp_ranges"],[])
        self.assertEqual(state["dns_forwarders"],[])
    def test_start_only_after_explicit_invocation(self):
        calls,runner=self.setup_runner()
        self.assertEqual(start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner),"started")
        self.assertEqual(calls[-1][-2:],["net-start","default"])
    def test_active_network_is_not_restarted(self):
        calls,runner=self.setup_runner(active=True)
        self.assertEqual(start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner),"already-active")
        self.assertEqual(len(calls),2)
    def test_rejects_non_nat_networks(self):
        for mode in ("bridge","route",""):
            calls,runner=self.setup_runner(mode=mode)
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner)
            self.assertFalse(any("net-start" in c for c in calls))
    def test_rejects_remote_uri_and_missing_tool(self):
        with self.assertRaises(ValueError): inspect_default_network("qemu+ssh://host/system")
        with self.assertRaises(FileNotFoundError): inspect_default_network(finder=lambda n:None)
    def test_start_failure_is_reported(self):
        calls,runner=self.setup_runner(start_rc=1)
        with self.assertRaises(RuntimeError): start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner)
if __name__=="__main__": unittest.main()
