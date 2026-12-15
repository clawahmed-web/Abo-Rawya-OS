import hashlib
import pathlib
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from windows_boot_media import validate

class MediaTests(unittest.TestCase):
    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)/"test.iso"
            p.write_bytes(b"fixture")
            digest = hashlib.sha256(b"fixture").hexdigest()
            with patch("windows_boot_media.subprocess.run") as run:
                run.return_value = subprocess.CompletedProcess([],0,"Path = efi/boot/bootx64.efi\nPath = sources/boot.wim","")
                self.assertEqual(validate(p,digest),p)
                with self.assertRaises(ValueError):
                    validate(p,"0"*64)
                run.return_value.stdout = "Path = other"
                with self.assertRaises(ValueError):
                    validate(p,digest)

if __name__ == "__main__":
    unittest.main()
