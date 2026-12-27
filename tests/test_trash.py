import os,sys,tempfile,unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from trash import MascotTrash
import audit_log
class TrashTests(unittest.TestCase):
    def test_move_restore_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); path=root/"hello.txt"; path.write_text("original")
            trash=MascotTrash(root/"trash"); token=trash.move(path)
            self.assertFalse(path.exists()); self.assertEqual(len(trash.entries()),1)
            path.write_text("new")
            with self.assertRaises(FileExistsError): trash.restore(token)
            self.assertEqual(path.read_text(),"new")
            path.unlink(); self.assertEqual(trash.restore(token),path)
            self.assertEqual(path.read_text(),"original"); self.assertEqual(trash.entries(),[])
    def test_reject_directory_symlink_and_token(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); trash=MascotTrash(root/"trash")
            p=root/"a"; p.write_text("a"); link=root/"link"; link.symlink_to(p)
            for item in (root,link):
                with self.assertRaises(ValueError): trash.move(item)
            with self.assertRaises(ValueError): trash.restore("../escape")

class TrashAuditTests(unittest.TestCase):
    """Moving a file to the trash is a change to the user's data, so it is recorded."""

    def setUp(self):
        self._state = tempfile.TemporaryDirectory()
        self.addCleanup(self._state.cleanup)
        self._previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self._state.name
        self.addCleanup(self._restore_state)

    def _restore_state(self):
        if self._previous is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self._previous

    def test_move_and_restore_are_both_recorded_and_verify(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); path = root / "hello.txt"; path.write_text("original")
            trash = MascotTrash(root / "trash")
            token = trash.move(path)
            rows = audit_log.read_entries()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["action"], "file moved to trash")
            self.assertEqual(rows[0]["details"], {"path": str(path), "token": token})
            trash.restore(token)
            rows = audit_log.read_entries()
            self.assertEqual([row["action"] for row in rows],
                             ["file moved to trash", "file restored from trash"])
            self.assertEqual(audit_log.verify()["state"], "ok")

    def test_a_refused_restore_records_nothing_extra(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); path = root / "hello.txt"; path.write_text("original")
            trash = MascotTrash(root / "trash")
            token = trash.move(path)
            path.write_text("new")
            with self.assertRaises(FileExistsError):
                trash.restore(token)
            self.assertEqual(len(audit_log.read_entries()), 1)

    def test_an_unwritable_audit_location_never_blocks_the_move(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); path = root / "hello.txt"; path.write_text("original")
            trash = MascotTrash(root / "trash")
            with mock.patch.object(audit_log, "log_path", return_value=Path("/proc/nope/audit.log")):
                token = trash.move(path)
                self.assertEqual(len(trash.entries()), 1)
                self.assertFalse(path.exists())
                self.assertEqual(trash.restore(token), path)
                self.assertEqual(path.read_text(), "original")
