"""Patch 157: exercise the existing-guest lifecycle contract without touching host VMs."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))
import windows_vm

GUEST = "12345678-1234-4234-8234-123456789abc"


class FakeVirsh:
    def __init__(self, state="shut off"):
        self.state = state
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        command = args[3:]
        if command[:1] == ["domstate"]:
            return SimpleNamespace(returncode=0, stdout=self.state, stderr="")
        if command[:1] == ["start"]:
            if self.state != "shut off":
                return SimpleNamespace(returncode=1, stdout="", stderr="already active")
            self.state = "running"
            return SimpleNamespace(returncode=0, stdout="started", stderr="")
        if command[:1] == ["shutdown"]:
            if self.state != "running":
                return SimpleNamespace(returncode=1, stdout="", stderr="not active")
            self.state = "shut off"
            return SimpleNamespace(returncode=0, stdout="shutdown", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")


class GuestLifecycleTests(unittest.TestCase):
    def test_start_only_selected_shut_off_guest(self):
        runner = FakeVirsh()
        windows_vm.start_guest("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virsh", runner=runner)
        self.assertEqual(runner.state, "running")
        self.assertEqual(runner.calls[-1][0][3:], ["start", GUEST])

    def test_shutdown_only_selected_running_guest(self):
        runner = FakeVirsh("running")
        windows_vm.shutdown_guest("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virsh", runner=runner)
        self.assertEqual(runner.state, "shut off")
        self.assertEqual(runner.calls[-1][0][3:], ["shutdown", GUEST])

    def test_start_rejects_running_guest_without_mutation(self):
        runner = FakeVirsh("running")
        with self.assertRaisesRegex(ValueError, "shut-off"):
            windows_vm.start_guest("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virsh", runner=runner)
        self.assertEqual(runner.state, "running")
        self.assertEqual(len(runner.calls), 1)

    def test_shutdown_rejects_stopped_guest_without_mutation(self):
        runner = FakeVirsh()
        with self.assertRaisesRegex(ValueError, "running"):
            windows_vm.shutdown_guest("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virsh", runner=runner)
        self.assertEqual(runner.state, "shut off")
        self.assertEqual(len(runner.calls), 1)

    def test_console_plan_requires_running_guest_and_local_uri(self):
        runner = FakeVirsh()
        with self.assertRaisesRegex(ValueError, "Start the selected guest"):
            windows_vm.console_plan("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virt-viewer", runner=runner)
        runner.state = "running"
        plan = windows_vm.console_plan("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virt-viewer", runner=runner)
        self.assertEqual(plan, ("/usr/bin/virt-viewer", ("--connect", "qemu:///session", GUEST)))
        with self.assertRaisesRegex(ValueError, "local"):
            windows_vm.console_plan("https://remote.invalid", GUEST, finder=lambda _: "/usr/bin/virt-viewer", runner=runner)

    def test_invalid_uuid_is_rejected_before_invoking_virsh(self):
        runner = FakeVirsh()
        with self.assertRaisesRegex(ValueError, "UUID"):
            windows_vm.start_guest("qemu:///session", "not-a-uuid", finder=lambda _: "/usr/bin/virsh", runner=runner)
        self.assertEqual(runner.calls, [])

    def test_missing_viewer_is_reported(self):
        runner = FakeVirsh("running")
        with self.assertRaisesRegex(FileNotFoundError, "virt-viewer"):
            windows_vm.console_plan("qemu:///session", GUEST, finder=lambda name: "/usr/bin/virsh" if name == "virsh" else None, runner=runner)

    def test_virsh_failure_does_not_claim_success(self):
        def failed(args, **kwargs):
            return SimpleNamespace(returncode=1, stdout="", stderr="permission denied")
        with self.assertRaisesRegex(ValueError, "libvirt request failed"):
            windows_vm.start_guest("qemu:///session", GUEST, finder=lambda _: "/usr/bin/virsh", runner=failed)


if __name__ == "__main__":
    unittest.main()
