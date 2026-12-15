import pathlib
import tempfile
import unittest
from windows_boot_capture import verify_transitions, validate_ppm

class TransitionTests(unittest.TestCase):
    def test_raster_validation(self):
        valid = b'P6\n2 2\n255\n' + bytes(12)
        self.assertEqual(validate_ppm(valid), (2, 2))
        for bad in (valid[:-1], valid + b'x', b'P6\n0 2\n255\n', b'P6\n2 2\n254\n' + bytes(12), b'P6\n99999 2\n255\n'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_ppm(bad)

    def test_distinct_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            names = ('before-next.ppm', 'after-next.ppm', 'setup-options.ppm')
            for i, name in enumerate(names):
                (out / name).write_bytes(b'P6\n20 20\n255\n' + bytes([i]) * 1200)
            self.assertEqual(len(verify_transitions(out)), 3)
            (out / names[2]).write_bytes((out / names[1]).read_bytes())
            with self.assertRaises(ValueError):
                verify_transitions(out)
            # A header-only change must not make an identical screen pass.
            (out / names[2]).write_bytes((out / names[1]).read_bytes().replace(b'20 20', b'20  20', 1))
            with self.assertRaisesRegex(ValueError, 'identical pixels'):
                verify_transitions(out)
            (out / names[2]).write_bytes(b'bad')
            with self.assertRaises(ValueError):
                verify_transitions(out)

if __name__ == '__main__':
    unittest.main()
