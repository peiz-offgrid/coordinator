"""coordinator_start.py sweeps only the Git checkouts the Boundary owns."""
import subprocess
import unittest

from tests.helpers import Sandbox, add_script_paths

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


if __name__ == "__main__":
    unittest.main()
