import sys,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from windows_vm import guests,start_guest,shutdown_guest
class WindowsVmTests(unittest.TestCase):
    def test_local_selection_and_state_guards(self):
        key="12345678-1234-1234-1234-123456789abc";calls=[];state=["shut off"]
        def runner(args,**kwargs):
            calls.append(args);verb=args[3]
            value={"list":key,"domname":"Existing guest","domstate":state[0],"start":"","shutdown":""}[verb]
            return subprocess.CompletedProcess(args,0,value,"")
        finder=lambda n:"/usr/bin/virsh"
        uri="qemu:///session"
        self.assertEqual(guests(uri,finder,runner)[0].uuid,key)
        start_guest(uri,key,finder,runner)
        self.assertEqual(calls[-1],["/usr/bin/virsh","--connect",uri,"start",key])
        with self.assertRaises(ValueError):shutdown_guest(uri,key,finder,runner)
        state[0]="running";shutdown_guest(uri,key,finder,runner)
        with self.assertRaises(ValueError):start_guest(uri,key,finder,runner)
        with self.assertRaises(ValueError):guests("qemu+ssh://remote/system",finder,runner)
        with self.assertRaises(ValueError):start_guest(uri,"--bad",finder,runner)
    def test_console_plan_local_running_guest_only(self):
        from windows_vm import console_plan
        key="12345678-1234-1234-1234-123456789abc"
        def runner(args,**kwargs):return subprocess.CompletedProcess(args,0,"running\n","")
        finder=lambda n:"/usr/bin/"+n
        self.assertEqual(console_plan("qemu:///session",key,finder,runner),("/usr/bin/virt-viewer",("--connect","qemu:///session",key)))
        with self.assertRaises(ValueError):console_plan("qemu+ssh://remote/system",key,finder,runner)
        with self.assertRaises(ValueError):console_plan("qemu:///session","--bad",finder,runner)
        with self.assertRaises(ValueError):console_plan("qemu:///session",key,finder,lambda *a,**k:subprocess.CompletedProcess(a,0,"shut off",""))
        with self.assertRaises(FileNotFoundError):console_plan("qemu:///session",key,lambda n:"/usr/bin/virsh" if n=="virsh" else None,runner)
