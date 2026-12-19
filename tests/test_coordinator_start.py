"""coordinator_start.py sweeps only the Git checkouts the Boundary owns."""
import subprocess
import unittest

from tests.helpers import COORD_SCRIPTS, Sandbox, add_script_paths

add_script_paths()
import coordinator_start  # noqa: E402


def git_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)


class TestOwnedCheckouts(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()

    def tearDown(self):
        self.sb.cleanup()

    def notes(self, boundary: str):
        path = self.sb.root / "demo-notes.md"
        path.write_text(f"# demo\n\n## Boundary\n\n{boundary}\n\n## Open\n")
        return path

    def test_only_checkouts_before_the_adjacent_line_count(self):
        owned, adjacent, plain = (self.sb.root / n for n in ("owned", "adjacent", "plain"))
        git_repo(owned)
        git_repo(adjacent)
        plain.mkdir()
        (owned / "sub").mkdir()
        notes = self.notes(f"Owns `{owned}`, `{owned}/sub` and `{plain}`.\n\nAdjacent: `{adjacent}`.")
        self.assertEqual(coordinator_start.owned_checkouts(notes), [str(owned.resolve())])

    def test_a_folder_outside_git_owns_no_checkout(self):
        plain = self.sb.root / "vault"
        plain.mkdir()
        self.assertEqual(coordinator_start.owned_checkouts(self.notes(f"Owns the vault `{plain}`.")), [])

    def test_no_notes_owns_no_checkout(self):
        self.assertEqual(coordinator_start.owned_checkouts(self.sb.root / "missing.md"), [])


# A herdr-core with only this terminal, a coordinator in no domain yet.
HC = """case "$1" in
  ls) echo '{"terminals":[{"address":"t1","agent":"pi","status":"idle"}]}' ;;
  get) echo '{"address":"t1","labels":{"herdr.space":"s1"},"status":{"state":"idle"}}' ;;
esac
"""


class TestNewDomain(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()

    def tearDown(self):
        self.sb.cleanup()

    def test_a_new_domain_gets_empty_notes_and_a_next_line_to_fill_them(self):
        self.sb.write_stub("hc", HC)
        ran = self.sb.run_script(COORD_SCRIPTS / "coordinator_start.py", "fresh", env_extra={"HC_TERMINAL_ID": "t1"})
        notes = self.sb.backlog_dir / "fresh-notes.md"
        later = self.sb.backlog_dir / "fresh-later.md"
        self.assertTrue(notes.is_file(), ran.stdout + ran.stderr)
        text = notes.read_text()
        for heading in ("## Boundary", "## References", "## Standing yes", "## Open"):
            self.assertIn(heading, text)
        self.assertEqual(later.read_text(), "## Later\n\n## Done\n")
        self.assertIn("created", ran.stdout)
        self.assertIn("next: write the Boundary in", ran.stdout)
        self.assertNotIn("no notes file", ran.stdout + ran.stderr)

    def test_existing_notes_are_left_alone(self):
        self.sb.write_stub("hc", HC)
        notes = self.sb.backlog_dir / "kept-notes.md"
        notes.write_text("# kept notes\n\n## Boundary\n\nOwns nothing.\n\n## Open\n")
        ran = self.sb.run_script(COORD_SCRIPTS / "coordinator_start.py", "kept", env_extra={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(notes.read_text(), "# kept notes\n\n## Boundary\n\nOwns nothing.\n\n## Open\n")
        self.assertIn("next: act on each WARNING", ran.stdout)

    def test_an_unsafe_domain_name_is_refused(self):
        ran = self.sb.run_script(COORD_SCRIPTS / "coordinator_start.py", "../evil")
        self.assertEqual(ran.returncode, 2)
        self.assertFalse(list(self.sb.backlog_dir.glob("*")))


if __name__ == "__main__":
    unittest.main()
