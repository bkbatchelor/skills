"""ingest.py keeps files it did not create, and splits TSV columns on tabs."""
import subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ingest.py"


class OutFolder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "keep"
        self.src = self.root / "orders.csv"
        self.rows(1)

    def rows(self, n):
        self.src.write_text("id,qty\n" + "1,4\n" * n)

    def put(self, name, text="mine"):
        p = self.out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def ingest(self, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.src), "--out", str(self.out), *extra],
                              capture_output=True, text=True)

    def files(self):
        return sorted(p.relative_to(self.out).as_posix() for p in self.out.rglob("*"))

    def test_unrelated_files_survive_ingest_and_reingest(self):
        mine = [self.put("notes.txt"), self.put("sub/a.txt")]
        self.assertEqual(self.ingest().returncode, 0)
        self.assertEqual(self.ingest("--force").returncode, 0)
        self.assertEqual([p.read_text() for p in mine], ["mine", "mine"])

    def test_reingest_removes_leftovers(self):
        self.rows(2001)
        self.ingest()
        self.assertIn("rows-002.csv", self.files())
        self.rows(1)
        self.assertEqual(self.ingest().returncode, 0)
        self.assertNotIn("rows-002.csv", self.files())

    def test_reingest_removes_leftovers_made_before_the_manifest(self):
        self.rows(2001)
        self.ingest()
        (self.out / ".ingest-manifest.json").unlink()
        self.put("notes.txt")
        self.rows(1)
        self.assertEqual(self.ingest().returncode, 0)
        self.assertNotIn("rows-002.csv", self.files())
        self.assertIn("notes.txt", self.files())

    def test_name_clash_stops_before_changing_anything(self):
        for name in ("INDEX.md", "profile.md"):
            with self.subTest(name):
                mine = self.put(name)
                before = self.files()
                r = self.ingest()
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(name, r.stderr)
                self.assertEqual((mine.read_text(), self.files()), ("mine", before))
                mine.unlink()

    def test_manifest_cannot_delete_outside_the_folder(self):
        outside = self.root / "outside.txt"
        outside.write_text("mine")
        self.put(".ingest-manifest.json", '["../outside.txt"]')
        self.assertEqual(self.ingest().returncode, 0)
        self.assertTrue(outside.exists())

    def test_tsv_columns_are_split_on_tabs(self):
        self.src = self.root / "orders.tsv"
        self.src.write_text("id\tname\tqty\n1\tbell, brass\t4\n2\tpump\t7\n")
        self.assertEqual(self.ingest().returncode, 0)
        profile = (self.out / "profile.md").read_text()
        self.assertIn("Columns: 3", profile)
        self.assertIn("| name | text | 2 | bell, brass; pump |", profile)
        self.assertIn("cols: id, name, qty", (self.out / "INDEX.md").read_text())
        self.assertEqual((self.out / "rows-001.csv").read_text().splitlines(),
                         ["id,name,qty", '1,"bell, brass",4', "2,pump,7"])


if __name__ == "__main__":
    unittest.main()
