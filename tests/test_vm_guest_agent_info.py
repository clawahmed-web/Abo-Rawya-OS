import json,sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_guest_agent_info import inspect_guest_agent_capabilities
UUID="12345678-1234-1234-1234-123456789abc"
PAYLOAD={"return":{"version":"9.2.0","supported_commands":[
 {"name":"guest-ping","enabled":True},
 {"name":"guest-network-get-interfaces","enabled":True},
 {"name":"guest-exec","enabled":True},
 {"name":"bad command","enabled":True},
 {"name":"guest-shutdown","enabled":False}]}}
class GuestAgentInfoTests(unittest.TestCase):
 def runner_for(self,payload=PAYLOAD,rc=0):
  calls=[]
  def runner(args,**kwargs):
   calls.append(args);out=payload if isinstance(payload,str) else json.dumps(payload)
   return subprocess.CompletedProcess(args,rc,out,"agent unavailable" if rc else "")
  return calls,runner
 def test_reports_version_and_read_only_capabilities(self):
  calls,runner=self.runner_for()
  result=inspect_guest_agent_capabilities(UUID,finder=lambda _:"virsh",runner=runner)
  self.assertEqual(result["version"],"9.2.0")
  self.assertTrue(result["network_interfaces_supported"])
  self.assertEqual(result["command_count"],4)
  self.assertIn("guest-info",calls[0][-3])
  self.assertNotIn("guest-exec",calls[0][-3])
 def test_reports_disabled_network_command(self):
  payload={"return":{"version":"1.0","supported_commands":[{"name":"guest-network-get-interfaces","enabled":False}]}}
  _,runner=self.runner_for(payload)
  self.assertFalse(inspect_guest_agent_capabilities(UUID,finder=lambda _:"virsh",runner=runner)["network_interfaces_supported"])
 def test_rejects_bad_uuid_remote_uri_missing_tool_and_agent_failure(self):
  with self.assertRaises(ValueError):inspect_guest_agent_capabilities("bad")
  with self.assertRaises(ValueError):inspect_guest_agent_capabilities(UUID,"qemu+ssh://host/system")
  with self.assertRaises(FileNotFoundError):inspect_guest_agent_capabilities(UUID,finder=lambda _:None)
  _,runner=self.runner_for(rc=1)
  with self.assertRaisesRegex(RuntimeError,"did not respond"):inspect_guest_agent_capabilities(UUID,finder=lambda _:"virsh",runner=runner)
 def test_rejects_invalid_json_and_response_shape(self):
  _,runner=self.runner_for("{bad")
  with self.assertRaisesRegex(ValueError,"invalid JSON"):inspect_guest_agent_capabilities(UUID,finder=lambda _:"virsh",runner=runner)
  _,runner=self.runner_for({"return":[]})
  with self.assertRaisesRegex(ValueError,"invalid"):inspect_guest_agent_capabilities(UUID,finder=lambda _:"virsh",runner=runner)
if __name__=="__main__":unittest.main()
