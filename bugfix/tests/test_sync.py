import pathlib
import re
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
BUGFIX = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BUGFIX))
import sync  # noqa: E402

# Named in the shared files but never bundled.
EXTERNAL = {"profile.md", "SKILL.md", "CHANGELOG.md", "backlog.md", "bugfix-log.md"}


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        for skill in sync.SKILLS:
            (self.root / skill).mkdir()
            (self.root / skill / "SKILL.md").write_text("x\n")
        sync.sync(self.root)

    def test_committed_copies_match(self):
        self.assertEqual(sync.sync(BUGFIX, check=True), [])

    def test_check_finds_an_edited_copy_and_sync_repairs_it(self):
        copy = self.root / "bug-fix" / "references" / "rules.md"
        copy.write_text("edited\n")
        self.assertEqual(sync.sync(self.root, check=True), [copy])
        sync.sync(self.root)
        self.assertEqual(sync.sync(self.root, check=True), [])

    def test_folder_without_skill_md_is_skipped(self):
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(sync.sync(pathlib.Path(empty)), [])

    def test_each_skill_installs_alone(self):
        """Every bundled file a copy names is in the same skill, apart from
        templates the contract lists for other skills."""
        for skill in sync.SKILLS:
            refs = self.root / skill / "references"
            for doc in refs.iterdir():
                names = re.findall(r"`([\w-]+\.md)`", doc.read_text())
                for name in set(names) - EXTERNAL:
                    if doc.name == "report-contract.md" and name.endswith("-template.md"):
                        self.assertTrue((sync.SHARED / "templates" / name).is_file(), name)
                    else:
                        self.assertTrue((refs / name).is_file(), f"{skill}/{doc.name}: {name}")
                self.assertNotIn("_shared", doc.read_text())


if __name__ == "__main__":
    unittest.main()
