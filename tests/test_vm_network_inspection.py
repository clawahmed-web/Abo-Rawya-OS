import sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_network_inspection import inspect_guest_interfaces

UUID="12345678-1234-1234-1234-123456789abc"
XML="""<domain><uuid>12345678-1234-1234-1234-123456789abc</uuid><devices>
<interface type="network"><mac address="52:54:00:12:34:56"/><source network="default"/><model type="e1000e"/><link state="up"/></interface>
<interface type="bridge"><mac address="52:54:00:12:34:57"/><source bridge="br-test"/></interface>
</devices></domain>"""

class GuestInterfaceInspectionTests(unittest.TestCase):
    def runner_for(self, xml=XML, rc=0):
        calls=[]
        def runner(args,**kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args,rc,xml,"libvirt failure" if rc else "")
        return calls,runner
    def test_reads_network_and_bridge_nics_without_mutation(self):
        calls,runner=self.runner_for()
        result=inspect_guest_interfaces(UUID,finder=lambda _: "/usr/bin/virsh",runner=runner)
        self.assertEqual(result["interface_count"],2)
        self.assertEqual(result["interfaces"][0]["source"],{"network":"default"})
        self.assertEqual(result["interfaces"][0]["model"],"e1000e")
        self.assertEqual(result["interfaces"][0]["link_state"],"up")
        self.assertEqual(result["interfaces"][1]["source"],{"bridge":"br-test"})
        self.assertEqual(calls[0][-2:],["dumpxml",UUID])
    def test_reports_guest_with_no_nics(self):
        xml=f'<domain><uuid>{UUID}</uuid><devices/></domain>'
        _,runner=self.runner_for(xml)
        result=inspect_guest_interfaces(UUID,finder=lambda _: "virsh",runner=runner)
        self.assertEqual(result["interfaces"],[])
    def test_rejects_bad_uuid_remote_uri_and_missing_tool(self):
        with self.assertRaises(ValueError): inspect_guest_interfaces("not-a-uuid")
        with self.assertRaises(ValueError): inspect_guest_interfaces(UUID,"qemu+ssh://host/system")
        with self.assertRaises(FileNotFoundError): inspect_guest_interfaces(UUID,finder=lambda _:None)
    def test_rejects_command_failure_malformed_xml_and_uuid_mismatch(self):
        _,runner=self.runner_for(rc=1)
        with self.assertRaises(ValueError): inspect_guest_interfaces(UUID,finder=lambda _: "virsh",runner=runner)
        _,runner=self.runner_for("<broken")
        with self.assertRaises(ValueError): inspect_guest_interfaces(UUID,finder=lambda _: "virsh",runner=runner)
        _,runner=self.runner_for(XML.replace(UUID,"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"))
        with self.assertRaises(ValueError): inspect_guest_interfaces(UUID,finder=lambda _: "virsh",runner=runner)

if __name__=="__main__": unittest.main()
