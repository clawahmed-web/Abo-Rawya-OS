import pathlib
import tempfile
import unittest
from windows_boot_capture import verify_transitions

class TransitionTests(unittest.TestCase):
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
            (out / names[2]).write_bytes(b'bad')
            with self.assertRaises(ValueError):
                verify_transitions(out)

if __name__ == '__main__':
    unittest.main()
