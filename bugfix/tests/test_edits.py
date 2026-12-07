import contextlib
import io
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
BUGFIX = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BUGFIX / "bug-fix" / "scripts"))
import edits  # noqa: E402


class EditsTest(unittest.TestCase):
    def setUp(self):
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = pathlib.Path(tmp.name) / "repo"
        self.repo.mkdir()
        self.state = pathlib.Path(tmp.name) / "state"
        self.old = self.repo / "old.txt"
        self.old.write_text("dirty before the run\n")
        self.new = self.repo / "tests" / "unit" / "test_new.py"

    def test_undo_restores_edits_and_removes_new_files_and_folders(self):
        edits.keep(self.state, [self.old, self.new])
        self.old.write_text("fixed\n")
        self.new.parent.mkdir(parents=True)
        self.new.write_text("test\n")
        edits.undo(self.state)
        self.assertEqual(self.old.read_text(), "dirty before the run\n")
        self.assertFalse((self.repo / "tests").exists())
        diff = (self.state / "abandoned.diff").read_text()
        self.assertIn("+fixed", diff)
        self.assertIn("+test", diff)

    def test_keeping_twice_holds_the_first_copy(self):
        edits.keep(self.state, [self.old])
        self.old.write_text("first edit\n")
        edits.keep(self.state, [self.old])
        edits.undo(self.state)
        self.assertEqual(self.old.read_text(), "dirty before the run\n")

    def test_undo_restores_a_deleted_file(self):
        edits.keep(self.state, [self.old])
        self.old.unlink()
        edits.undo(self.state)
        self.assertEqual(self.old.read_text(), "dirty before the run\n")

    @unittest.skipUnless(shutil.which("patch"), "patch is not installed")
    def test_abandoned_diff_applies_again(self):
        gone = self.repo / "gone.txt"
        gone.write_text("delete me\n")
        edits.keep(self.state, [self.old, self.new, gone])
        self.old.write_bytes(b"no final newline\r\nlast")
        self.new.parent.mkdir(parents=True)
        self.new.write_text("test\n")
        gone.unlink()
        edits.undo(self.state)
        subprocess.run(["patch", "-s", "-p1", "-d", "/", "-i", str(self.state / "abandoned.diff")],
                       check=True)
        self.assertEqual(self.old.read_bytes(), b"no final newline\r\nlast")
        self.assertEqual(self.new.read_text(), "test\n")
        self.assertFalse(gone.exists())

    def test_undo_with_nothing_kept(self):
        edits.undo(self.state)
        self.assertEqual(self.old.read_text(), "dirty before the run\n")


if __name__ == "__main__":
    unittest.main()
