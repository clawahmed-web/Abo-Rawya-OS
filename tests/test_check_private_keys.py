"""The guard has to catch a key and leave ordinary files alone."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_private_keys

BODY = "QUJD" * 80  # 320 characters of key-shaped body
PGP_PRIVATE = ("-----BEGIN PGP " + "PRIVATE KEY BLOCK-----\n\n"
               + "\n".join(BODY[i:i + 64] for i in range(0, len(BODY), 64))
               + "\n-----END PGP " + "PRIVATE KEY BLOCK-----\n")
SHORT_BLOCK = "-----BEGIN RSA " + "PRIVATE KEY-----\nx\n-----END RSA " + "PRIVATE KEY-----\n"
PGP_PUBLIC = "-----BEGIN PGP PUBLIC KEY BLOCK-----\nx\n-----END-----\n"


def write(directory, name, body):
    path = Path(directory) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return str(path)


class FindingTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def test_a_private_key_block_is_found(self):
        path = write(self.dir, "leak.asc", PGP_PRIVATE)
        self.assertTrue(check_private_keys.scan([path]))

    def test_a_private_key_block_says_what_it_is(self):
        path = write(self.dir, "leak.asc", PGP_PRIVATE)
        self.assertIn("PRIVATE KEY BLOCK", check_private_keys.scan([path])[0]["why"])

    def test_a_private_key_in_a_plain_file_is_found(self):
        path = write(self.dir, "notes.txt", PGP_PRIVATE)
        self.assertTrue(check_private_keys.scan([path]))

    def test_a_public_key_is_left_alone(self):
        path = write(self.dir, "abo-rawya-release-signing.asc", PGP_PUBLIC)
        self.assertEqual(check_private_keys.scan([path]), [])

    def test_a_file_named_secret_is_found_even_when_it_looks_harmless(self):
        path = write(self.dir, "release-secret.asc", PGP_PUBLIC)
        self.assertTrue(check_private_keys.scan([path]))

    def test_a_file_named_private_key_is_found(self):
        path = write(self.dir, "private.key", "short\n")
        self.assertTrue(check_private_keys.scan([path]))

    def test_a_secret_named_markdown_file_is_not_a_key(self):
        path = write(self.dir, "secret-notes.md", "how to keep the key safe\n")
        self.assertEqual(check_private_keys.scan([path]), [])

    def test_an_openssh_key_is_found(self):
        body = "\n".join(BODY[i:i + 70] for i in range(0, len(BODY), 70))
        path = write(self.dir, "id_rsa", "-----BEGIN OPENSSH " + "PRIVATE KEY-----\n"
                     + body + "\n-----END OPENSSH " + "PRIVATE KEY-----\n")
        self.assertTrue(check_private_keys.scan([path]))

    def test_a_short_block_is_not_a_key(self):
        path = write(self.dir, "fixture.txt", SHORT_BLOCK)
        self.assertEqual(check_private_keys.scan([path]), [])

    def test_a_scanner_that_mentions_the_markers_is_not_a_key(self):
        source = ('BEGIN = rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----\\s*[A-Za-z0-9+/=]{100,}?"\n'
                  'END = rb"-----END [A-Z0-9 ]*PRIVATE KEY-----"\n')
        path = write(self.dir, "scanner.py", source)
        self.assertEqual(check_private_keys.scan([path]), [])

    def test_a_tree_is_walked(self):
        write(self.dir, "keys/public.asc", PGP_PUBLIC)
        write(self.dir, "keys/leak.asc", PGP_PRIVATE)
        self.assertEqual(len(check_private_keys.scan([self.dir])), 1)

    def test_the_git_directory_is_skipped(self):
        write(self.dir, ".git/objects/leak", PGP_PRIVATE)
        self.assertEqual(check_private_keys.scan([self.dir]), [])

    def test_a_clean_tree_has_no_findings(self):
        write(self.dir, "README.md", "# nothing to see\n")
        self.assertEqual(check_private_keys.scan([self.dir]), [])

    def test_findings_come_back_in_a_stable_order(self):
        write(self.dir, "b.asc", PGP_PRIVATE)
        write(self.dir, "a.asc", PGP_PRIVATE)
        paths = [item["path"] for item in check_private_keys.scan([self.dir])]
        self.assertEqual(paths, sorted(paths))

    def test_a_binary_file_is_not_read_as_text(self):
        path = Path(self.dir) / "blob.bin"
        path.write_bytes(b"\x00\x01" + PGP_PRIVATE.encode())
        self.assertEqual(check_private_keys.scan([str(path)]), [])


class RunTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def run_guard(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/check_private_keys.py"), *args],
                              capture_output=True, text=True)

    def test_a_clean_tree_exits_zero(self):
        write(self.dir, "README.md", "ok\n")
        self.assertEqual(self.run_guard(self.dir).returncode, 0)

    def test_a_private_key_exits_one(self):
        write(self.dir, "leak.asc", PGP_PRIVATE)
        self.assertEqual(self.run_guard(self.dir).returncode, 1)

    def test_the_failure_is_loud(self):
        write(self.dir, "leak.asc", PGP_PRIVATE)
        result = self.run_guard(self.dir)
        self.assertIn("REFUSED", result.stdout)

    def test_the_failure_names_the_file(self):
        path = write(self.dir, "leak.asc", PGP_PRIVATE)
        self.assertIn(path, self.run_guard(self.dir).stdout)

    def test_the_guard_does_not_flag_itself(self):
        self.assertEqual(self.run_guard(str(ROOT / "scripts")).returncode, 0)


if __name__ == "__main__":
    unittest.main()
