import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_route import recommend
from test_pe_inspect import fixture


class EXERouteTests(unittest.TestCase):
    def test_trust_and_available_engines(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.exe"
            p.write_bytes(fixture())
            all_tools = lambda name: "/usr/bin/" + name
            wine_only = lambda name: "/usr/bin/wine" if name == "wine" else None
            vm_only = lambda name: "/usr/bin/virsh" if name == "virsh" else None
            for trusted, game, tools, engine in (
                (False, True, all_tools, "windows-vm-review"),
                (False, False, wine_only, "blocked"),
                (True, True, all_tools, "proton-review"),
                (True, False, all_tools, "wine-review"),
                (True, False, vm_only, "windows-vm-review"),
                (True, False, lambda name: None, "blocked"),
            ):
                with self.subTest(engine=engine, trusted=trusted, game=game):
                    result = recommend(p, trusted=trusted, game=game, which=tools)
                    self.assertEqual(result.engine, engine)
                    self.assertTrue(result.requires_consent)

    def test_reject_invalid_and_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.exe"
            def unexpected_probe(name):
                self.fail("Invalid file must be rejected before probing engines")
            for data in (b"MZ", fixture(flags=0x2002), fixture(subsystem=1), fixture(machine=0xaa64)):
                p.write_bytes(data)
                self.assertEqual(recommend(p, trusted=True, which=unexpected_probe).engine, "blocked")
            self.assertEqual(recommend(p.with_suffix(".msi"), which=unexpected_probe).engine, "blocked")
            self.assertEqual(recommend(p.with_name("missing.exe"), which=unexpected_probe).engine, "blocked")
