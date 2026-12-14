import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from trash import MascotTrash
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
