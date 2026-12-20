import json,sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_guest_agent import inspect_guest_agent_interfaces

UUID="12345678-1234-1234-1234-123456789abc"
PAYLOAD={"return":[
 {"name":"Ethernet","hardware-address":"52:54:00:12:34:56","ip-addresses":[
  {"ip-address":"192.168.122.101","ip-address-type":"ipv4","prefix":24},
  {"ip-address":"2001:db8::20","ip-address-type":"ipv6","prefix":64}]},
 {"name":"Loopback Pseudo-Interface","hardware-address":"","ip-addresses":[
  {"ip-address":"127.0.0.1","ip-address-type":"ipv4","prefix":8}]}
]}

class GuestAgentInspectionTests(unittest.TestCase):
 def runner_for(self,payload=PAYLOAD,rc=0):
  calls=[]
  def runner(args,**kwargs):
   calls.append(args)
   output=payload if isinstance(payload,str) else json.dumps(payload)
   return subprocess.CompletedProcess(args,rc,output,"guest agent unavailable" if rc else "")
  return calls,runner
 def test_parses_ipv4_ipv6_and_is_read_only(self):
  calls,runner=self.runner_for()
  result=inspect_guest_agent_interfaces(UUID,finder=lambda _:"virsh",runner=runner)
  self.assertEqual(result["interface_count"],2)
  nic=result["interfaces"][0]
  self.assertEqual(nic["mac"],"52:54:00:12:34:56")
  self.assertEqual(nic["addresses"][0],{"ip":"192.168.122.101","prefix":24,"family":"ipv4"})
  self.assertEqual(nic["addresses"][1]["ip"],"2001:db8::20")
  self.assertIn("qemu-agent-command",calls[0])
  self.assertIn("guest-network-get-interfaces",calls[0][-3])
  self.assertNotIn("guest-set",str(calls[0]))
 def test_filters_invalid_addresses_and_malformed_rows(self):
  payload={"return":[{"name":"eth0","hardware-address":"bad","ip-addresses":[
   {"ip-address":"999.1.1.1","prefix":24},
   {"ip-address":"10.0.0.2","ip-address-type":"ipv6","prefix":24},
   {"ip-address":"10.0.0.3","ip-address-type":"ipv4","prefix":99},
   {"ip-address":"10.0.0.4","ip-address-type":"ipv4","prefix":24}]},"bad-row"]}
  _,runner=self.runner_for(payload)
  result=inspect_guest_agent_interfaces(UUID,finder=lambda _:"virsh",runner=runner)
  self.assertEqual(result["interfaces"][0]["mac"],"")
  self.assertEqual(result["interfaces"][0]["addresses"],[{"ip":"10.0.0.4","prefix":24,"family":"ipv4"}])
 def test_rejects_bad_uuid_remote_uri_missing_tool_and_agent_failure(self):
  with self.assertRaises(ValueError):inspect_guest_agent_interfaces("bad")
  with self.assertRaises(ValueError):inspect_guest_agent_interfaces(UUID,"qemu+ssh://host/system")
  with self.assertRaises(FileNotFoundError):inspect_guest_agent_interfaces(UUID,finder=lambda _:None)
  _,runner=self.runner_for(rc=1)
  with self.assertRaisesRegex(RuntimeError,"guest agent"):inspect_guest_agent_interfaces(UUID,finder=lambda _:"virsh",runner=runner)
 def test_rejects_invalid_json_and_missing_return(self):
  _,runner=self.runner_for("{broken")
  with self.assertRaisesRegex(ValueError,"invalid JSON"):inspect_guest_agent_interfaces(UUID,finder=lambda _:"virsh",runner=runner)
  _,runner=self.runner_for({"error":{"desc":"unsupported"}})
  with self.assertRaisesRegex(ValueError,"unsupported"):inspect_guest_agent_interfaces(UUID,finder=lambda _:"virsh",runner=runner)

if __name__=="__main__":unittest.main()
