import json
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import privacy_gate


def tree(files):
    root = Path(tempfile.mkdtemp(prefix="privacy-gate-test-"))
    for name, payload in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload if isinstance(payload, bytes) else payload.encode())
    return root


def gate(root):
    return privacy_gate.run(Namespace(extracted_dir=str(root), iso=None, squashfs=None,
                                      workdir=None, keep=False, max_seconds=60,
                                      max_bytes=64 * 1024 * 1024))


class PrivacyGateTests(unittest.TestCase):
    def tearDown(self):
        pass

    def assertResult(self, files, expected):
        root = tree(files)
        try:
            return gate(root)
        finally:
            privacy_gate.shutil.rmtree(root, ignore_errors=True)

    def test_clean_image_passes(self):
        report = self.assertResult({
            "etc/os-release": 'PRETTY_NAME="Abo Rawya OS"\n',
            "etc/default/keyboard": "XKBLAYOUT=us\n",
            "etc/ssl/certs/ca-certificates.crt": "-----BEGIN CERTIFICATE-----\nabc\n",
            "usr/lib/abo-rawya/hub.py": "def main():\n    return 0\n",
        }, "pass")
        self.assertEqual(report["result"], "pass")
        self.assertEqual(report["findings"], [])
        self.assertGreater(report["scanned"]["files"], 0)

    def test_github_token_blocks_upload(self):
        token = "ghp_" + "a" * 40
        report = self.assertResult({"usr/lib/abo-rawya/leak.py": f"TOKEN = '{token}'\n"}, "fail")
        self.assertEqual(report["result"], "fail")
        self.assertIn("github_token", {f["rule"] for f in report["findings"]})
        self.assertNotIn(token, json.dumps(report))

    def test_owner_phone_blocks_upload(self):
        report = self.assertResult({"usr/share/abo-rawya/notes.txt": "call +201018084403\n"}, "fail")
        self.assertIn("owner_phone", {f["rule"] for f in report["findings"]})
        self.assertNotIn("201018084403", json.dumps(report))

    def test_private_key_file_blocks_upload(self):
        report = self.assertResult({"etc/abo/signing.key": "-----BEGIN RSA PRIVATE KEY-----\nx\n"}, "fail")
        self.assertIn("private_key_file", {f["rule"] for f in report["findings"]})

    def test_key_store_blocks_upload(self):
        report = self.assertResult({"usr/lib/abo-rawya/release.jks": b"\x00binary"}, "fail")
        self.assertIn("key_store_file", {f["rule"] for f in report["findings"]})

    def test_ssh_host_key_blocks_upload(self):
        report = self.assertResult({"etc/ssh/ssh_host_ed25519_key": b"\x00PRIVATE KEY"}, "fail")
        self.assertIn("ssh_host_key", {f["rule"] for f in report["findings"]})

    def test_root_residue_blocks_upload(self):
        report = self.assertResult({"root/.bashrc": "export A=1\n", "root/build.log": "x\n"}, "fail")
        self.assertIn("root_residue", {f["rule"] for f in report["findings"]})

    def test_library_header_constant_is_not_a_key(self):
        # Crypto libraries carry the PEM header as a constant; that is not a key.
        report = self.assertResult({
            "usr/lib/x86_64-linux-gnu/libcrypto.so.3": b"\x00binary-----BEGIN PRIVATE KEY-----",
        }, "pass")
        self.assertEqual(report["result"], "pass")

    def test_embedded_key_block_blocks_upload(self):
        blob = (b"\x00-----BEGIN RSA PRIVATE KEY-----\n" + b"QUJD" * 40
                + b"\n-----END RSA PRIVATE KEY-----\n")
        report = self.assertResult({"usr/lib/abo-rawya/blob.bin": blob}, "fail")
        self.assertIn("private_key_block", {f["rule"] for f in report["findings"]})

    def test_the_budget_covers_a_full_debian_image(self):
        # A real live root is several gigabytes; a budget below that turns a
        # clean image into a closed failure, which is what happened once.
        self.assertGreaterEqual(privacy_gate.DEFAULT_MAX_BYTES, 4 * 1024 ** 3)
        self.assertGreaterEqual(privacy_gate.DEFAULT_MAX_SECONDS, 900)
        self.assertGreaterEqual(privacy_gate.MAX_BINARY_BYTES, 32 * 1024)

    def test_missing_input_fails_closed(self):
        report = gate(Path("/nonexistent-tree-for-privacy-gate"))
        self.assertEqual(report["result"], "fail")
        self.assertTrue(report["error"])

    def test_empty_image_fails_closed(self):
        root = tree({"usr/share/doc/placeholder.txt": "x\n"})
        try:
            report = gate(root)
        finally:
            privacy_gate.shutil.rmtree(root, ignore_errors=True)
        self.assertEqual(report["result"], "fail")
        self.assertTrue(report["error"])


if __name__ == "__main__":
    unittest.main()
