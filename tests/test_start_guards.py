"""Tests for what delegate_start.py and delegate_cap.py check before a delegate starts, and how it starts pi."""
from __future__ import annotations

import json
import subprocess
import time
import unittest
import uuid

from tests.helpers import COORD_SCRIPTS, Sandbox, add_script_paths, make_terminal
from tests.screens import PI_TRUST_SCREEN, PI_WORKING_SCREEN

add_script_paths()
import delegate_start  # noqa: E402
import fleet  # noqa: E402

LISTED_COORDINATOR = {"address": "t1", "agent": "pi", "status": "done"}


def git(*args: str) -> None:
    subprocess.run(["git", *args], check=True, capture_output=True)


class TestStartGuards(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.write_backlog("demo", "# demo\n\n## Boundary\nOwns.\n\n## Standing yes\n\n## Open\n\n## Done\n")
        self.brief = self.sb.root / "BRIEF.md"
        self.brief.write_text("# Brief\n")
        self.calls = self.sb.root / "hc_calls.log"
        self.screen = self.sb.root / "screen.txt"

    def tearDown(self):
        self.sb.cleanup()

    def make_repo(self):
        repo = self.sb.root / "repo"
        git("init", "-q", "-b", "main", str(repo))
        git("-C", str(repo), "-c", "user.email=t@e.com", "-c", "user.name=T", "commit", "-q", "--allow-empty", "-m", "init")
        worktree = self.sb.root / "worktrees" / "repo" / "task"
        git("-C", str(repo), "worktree", "add", "-q", "-b", "task", str(worktree))
        return repo, worktree

    def start(self, cwd, *flags: str, listed_delegate: dict, delegate: dict, screen: str = "", env_seconds: str = "0"):
        """Run delegate_start.py d1 against a fake hc whose new terminal t2 is listed as listed_delegate and got as
        delegate, and whose `hc read` prints screen. Every hc call is logged to self.calls."""
        self.write_hc(listed_delegate, delegate, screen)
        return self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "d1", "--task", "t", "--cwd", str(cwd),
                                  "--brief", str(self.brief), *flags,
                                  env_extra={"HC_TERMINAL_ID": "t1", "COORDINATOR_FAILURE_WATCH_SECONDS": env_seconds})

    def write_hc(self, listed_delegate: dict, delegate: dict, screen: str = ""):
        self.screen.write_text(screen)
        spawned = self.sb.root / "spawned"
        if spawned.exists():
            spawned.unlink()
        before = json.dumps({"terminals": [LISTED_COORDINATOR]})
        after = json.dumps({"terminals": [LISTED_COORDINATOR, listed_delegate]})
        coordinator = json.dumps(make_terminal("t1", None, "demo", "done", role="coordinator"))
        self.sb.write_stub("hc", f"""echo "$@" >> "{self.calls}"
case "$1" in
  ls) if [ -f "{spawned}" ]; then echo '{after}'; else echo '{before}'; fi ;;
  get) if [ "$2" = "t1" ]; then echo '{coordinator}'; else echo '{json.dumps(delegate)}'; fi ;;
  run) touch "{spawned}"; echo '{{"address":"t2"}}' ;;
  read) cat "{self.screen}" ;;
esac
""")

    def start_pi(self, cwd, *flags: str):
        return self.start(cwd, "--model", "anthropic/claude-sonnet-5-5", *flags,
                          listed_delegate={"address": "t2", "agent": "pi", "status": "working"},
                          delegate=make_terminal("t2", "d1", "demo", "working"))

    def hc_run_line(self) -> str:
        return next(line for line in self.calls.read_text().splitlines() if line.startswith("run "))

    def test_a_start_after_its_own_allowed_check_uses_the_slot_that_check_held(self):
        self.sb.write_backlog("other", "# other\n\n## Boundary\nOwns.\n\n## Open\n")
        settings = json.loads(self.sb.config_path.read_text())
        settings["max_global_working_delegates"] = 2
        self.sb.config_path.write_text(json.dumps(settings))
        terms = [make_terminal("t1", None, "demo", "done", role="coordinator"),
                 make_terminal("t2", "o1", "other", "working")]
        tf = self.sb.root / "terms.json"
        tf.write_text(json.dumps(terms))

        def check(*flags):
            return self.sb.run_script(COORD_SCRIPTS / "delegate_cap.py", "--domain", "demo", "--terminals", str(tf),
                                      *flags, env_extra={"HC_TERMINAL_ID": "t1"})

        first = check("--starting", "d1")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        again = check("--starting", "d1")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn("d1 already holds a slot", again.stdout)
        another = check("--starting", "d2")
        self.assertEqual(another.returncode, 1, another.stdout + another.stderr)

    def test_main_checkout_detection_covers_its_subfolders_but_not_a_linked_worktree_or_a_plain_folder(self):
        repo, worktree = self.make_repo()
        (repo / "sub").mkdir()
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        self.assertTrue(delegate_start.main_checkout(str(repo)))
        self.assertTrue(delegate_start.main_checkout(str(repo / "sub")))
        self.assertFalse(delegate_start.main_checkout(str(worktree)))
        self.assertFalse(delegate_start.main_checkout(str(plain)))

    def test_a_main_checkout_is_refused_with_the_way_forward_and_starts_with_in_main_checkout(self):
        repo, _ = self.make_repo()
        refused = self.start_pi(repo)
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("main checkout", refused.stderr)
        self.assertIn("worktree add", refused.stderr)
        self.assertIn("--in-main-checkout", refused.stderr)
        self.assertFalse(any(line.startswith("run ") for line in self.calls.read_text().splitlines()))

        allowed = self.start_pi(repo, "--in-main-checkout")
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        self.assertIn(f"--cwd {repo.resolve()}", self.hc_run_line())

    def test_a_model_pi_does_not_list_is_refused_before_anything_starts(self):
        self.sb.write_stub("pi", "echo 'provider model'; echo 'openai-codex gpt-6.2-sol'\n")
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        refused = self.start(plain, "--model", "openai-codex/gpt-6.2-luna",
                             listed_delegate={"address": "t2", "agent": "pi", "status": "working"},
                             delegate=make_terminal("t2", "d1", "demo", "working"))
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("pi lists no model openai-codex/gpt-6.2-luna", refused.stderr)
        self.assertIn("openai-codex/gpt-6.2-sol", refused.stderr)
        self.assertFalse(any(line.startswith("run ") for line in self.calls.read_text().splitlines()))

    def test_a_delegate_that_errors_in_its_first_seconds_is_closed_and_not_recorded(self):
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        failing = make_terminal("t2", "d1", "demo", "working")
        failing["status"] = {"app": "pi", "state": "error", "msg": "The model is not supported"}
        started = self.start(plain, listed_delegate={"address": "t2", "agent": "pi", "status": "working"},
                             delegate=failing, env_seconds="5")
        self.assertEqual(started.returncode, delegate_start.FAILED_AT_START, started.stdout + started.stderr)
        self.assertIn("d1 failed right after it started: The model is not supported", started.stderr)
        calls = self.calls.read_text().splitlines()
        self.assertIn("kill t2", calls)
        self.assertIn("rm t2", calls)
        self.assertFalse(list((self.sb.state_dir / "delegates").glob("*.json")))

    def test_a_batch_starts_each_delegate_and_ends_with_one_next_line(self):
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        self.write_hc({"address": "t2", "agent": "pi", "status": "working"}, make_terminal("t2", "d1", "demo", "working"))
        batch = self.sb.root / "batch.json"
        batch.write_text(json.dumps([{"name": n, "task": f"part {n}", "cwd": str(plain), "brief": str(self.brief)}
                                     for n in ("p1", "p2")]))
        ran = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "--batch", str(batch),
                                 env_extra={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn("== p1 (exit 0)", ran.stdout)
        self.assertIn("p2: started", ran.stdout)
        self.assertEqual(ran.stdout.count("next:"), 1, ran.stdout)
        self.assertIn("next: write the handle of p1, p2 in Open", ran.stdout)
        self.assertEqual(len([line for line in self.calls.read_text().splitlines() if line.startswith("run ")]), 2)

    def test_a_batch_with_shared_instructions_writes_short_briefs(self):
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        shared = self.sb.root / "worker.md"
        shared.write_text("# Worker\n")
        taken = self.sb.backlog_dir / "briefs" / "p1"
        taken.mkdir(parents=True)
        (taken / "REPORT.md").write_text("old report\n")
        self.write_hc({"address": "t2", "agent": "pi", "status": "working"}, make_terminal("t2", "d1", "demo", "working"))
        batch = self.sb.root / "batch.json"
        batch.write_text(json.dumps({"instructions": str(shared), "delegates": [
            {"name": n, "task": f"task {n}", "cwd": str(plain), "brief_text": f"Dida task {n} only."}
            for n in ("p1", "p2")]}))
        ran = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "--batch", str(batch),
                                 env_extra={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        p2 = (self.sb.backlog_dir / "briefs" / "p2" / "BRIEF.md").read_text()
        self.assertTrue(p2.startswith(f"# Brief: task p2\n\nRead {shared.resolve()} first and follow it."), p2)
        self.assertIn("Dida task p2 only.", p2)
        self.assertEqual((taken / "REPORT.md").read_text(), "old report\n")
        fresh = [f for f in (self.sb.backlog_dir / "briefs").glob("p1-*/BRIEF.md")]
        self.assertEqual(len(fresh), 1, ran.stdout)
        self.assertIn("Dida task p1 only.", fresh[0].read_text())

    def test_brief_text_and_brief_together_are_refused(self):
        ran = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "d1", "--task", "t", "--cwd", str(self.sb.root),
                                 "--brief", str(self.brief), "--brief-text", "x", env_extra={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(ran.returncode, 2)
        self.assertIn("not both", ran.stderr)

    def test_a_batch_entry_without_a_brief_starts_nothing(self):
        self.write_hc({"address": "t2", "agent": "pi", "status": "working"}, make_terminal("t2", "d1", "demo", "working"))
        batch = self.sb.root / "batch.json"
        batch.write_text(json.dumps([{"name": "p1", "task": "x", "cwd": str(self.sb.root)}]))
        ran = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "--batch", str(batch),
                                 env_extra={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(ran.returncode, 2, ran.stdout + ran.stderr)
        self.assertIn("lacks brief", ran.stderr)
        self.assertFalse(self.calls.exists())

    def test_a_linked_worktree_and_a_folder_outside_git_start_without_the_flag(self):
        _, worktree = self.make_repo()
        plain = self.sb.root / "notes-folder"
        plain.mkdir()
        for cwd in (worktree, plain):
            started = self.start_pi(cwd)
            self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
            self.assertIn("started d1 as terminal t2", started.stdout)
            self.calls.unlink()
            for record in (self.sb.state_dir / "delegates").glob("*.json"):
                record.unlink()

    def test_a_delegate_starts_pi_with_the_brief_the_args_the_fleet_labels_and_a_record(self):
        settings = json.loads(self.sb.config_path.read_text())
        settings["delegate_pi_args"] = ["--offline"]
        self.sb.config_path.write_text(json.dumps(settings))
        work = self.sb.root / "wt"
        work.mkdir()
        started = self.start(work, "--model", "anthropic/claude-sonnet-5-5", "--thinking", "high",
                             listed_delegate={"address": "t2", "agent": "pi", "status": "working"},
                             delegate=dict(make_terminal("t2", "d1", "demo", "working"), state="live"),
                             screen=PI_WORKING_SCREEN)
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        run_line = self.hc_run_line()
        records = [json.loads(path.read_text()) for path in (self.sb.state_dir / "delegates").glob("*.json")]
        self.assertEqual(len(records), 1)
        session = records[0]["session"]
        self.assertEqual(str(uuid.UUID(session)), session)
        self.assertIn(f"pi --offline --name demo [t] --session-id {session} --model anthropic/claude-sonnet-5-5 "
                      f"--thinking high -- Read {self.brief.resolve()} and do what it says.", run_line)
        for label in ("fleet.domain=demo", "fleet.task=t", "fleet.agent=pi", f"fleet.session={session}",
                      "fleet.model=anthropic/claude-sonnet-5-5", "fleet.effort=high",
                      f"fleet.brief={self.brief.resolve()}"):
            self.assertIn(f"--label {label}", run_line)
        self.assertIn("`## Findings`", self.brief.read_text())
        self.assertEqual(records[0]["program"], "pi")
        self.assertIn(session, started.stdout)

    def test_without_a_model_pi_runs_its_default_and_a_bad_thinking_level_is_refused(self):
        work = self.sb.root / "wt"
        work.mkdir()
        started = self.start(work, listed_delegate={"address": "t2", "agent": "pi", "status": "working"},
                             delegate=dict(make_terminal("t2", "d1", "demo", "working"), state="live"),
                             screen=PI_WORKING_SCREEN)
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        self.assertNotIn("--model", self.hc_run_line())
        self.assertNotIn("--thinking", self.hc_run_line())
        refused = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "d2", "--task", "t", "--cwd", str(work),
                                     "--brief", str(self.brief), "--thinking", "huge")
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        no_brief = self.sb.run_script(COORD_SCRIPTS / "delegate_start.py", "d2", "--task", "t", "--cwd", str(work))
        self.assertIn("pass --brief", no_brief.stderr)

    def test_a_pi_trust_screen_at_start_is_reported_with_its_tab_and_never_answered(self):
        work = self.sb.root / "wt"
        work.mkdir()
        waiting = dict(make_terminal("t2", "d1", "demo", "working"), state="live", status=None, exit_code=None)
        started = self.start(work, listed_delegate={"address": "t2", "agent": "pi", "state": "live", "status": "idle"},
                             delegate=waiting, screen=PI_TRUST_SCREEN)
        self.assertEqual(started.returncode, delegate_start.WAITS_ON_THE_USER, started.stdout + started.stderr)
        waits = [line for line in started.stdout.splitlines() if "Trust project folder?" in line]
        self.assertEqual(len(waits), 1, started.stdout)
        self.assertIn("pi's", waits[0])
        self.assertIn('tab "demo [t]"', waits[0])
        self.assertIn("Nothing was typed", waits[0])
        self.assertIn("Handle:", started.stdout)
        commands = {line.split()[0] for line in self.calls.read_text().splitlines()}
        self.assertEqual(commands - {"ls", "get", "run", "read"}, set())
        self.assertEqual(len(list((self.sb.state_dir / "delegates").glob("*.json"))), 1)

    def test_a_delegate_without_a_session_file_counts_as_working_and_ends_once_quiet_by_its_status(self):
        coord = make_terminal("t1", None, "demo", "done", role="coordinator")
        delegate = make_terminal("t2", "d1", "demo", "working")
        delegate["labels"].update({"fleet.agent": "pi", "fleet.session": "6f0e7a52-pi", "fleet.brief": "/none/BRIEF.md"})
        tf = self.sb.root / "terms.json"
        tf.write_text(json.dumps([coord, delegate]))
        cap = self.sb.run_script(COORD_SCRIPTS / "delegate_cap.py", "--domain", "demo", "--terminals", str(tf))
        self.assertEqual(cap.returncode, 0, cap.stdout + cap.stderr)
        self.assertIn("1 of 3 working", cap.stdout)

        two_days_ago_ms = int((time.time() - 2 * 24 * 3600) * 1000)
        idle = dict(delegate, status={"state": "idle"}, status_ms=two_days_ago_ms)
        listed = json.dumps({"terminals": [LISTED_COORDINATOR, {"address": "t2", "agent": "pi", "status": "idle"}]})
        self.sb.write_stub("hc", f"""
case "$1 $2" in
  "ls "*) echo '{listed}' ;;
  "get t1") echo '{json.dumps(coord)}' ;;
  "get t2") echo '{json.dumps(idle)}' ;;
  "read --lines") echo shown ;;
  "kill t2"|"rm t2") ;;
  *) echo "unexpected hc $*" >&2; exit 9 ;;
esac
""")
        ended = self.sb.run_script(COORD_SCRIPTS / "delegate_end.py", "d1",
                                   env_extra={"HC_TERMINAL_ID": "t1", "HOME": str(self.sb.root)})
        self.assertEqual(ended.returncode, 0, ended.stdout + ended.stderr)
        self.assertIn("--resume d1", ended.stdout)
        record = json.loads((self.sb.state_dir / "ended" / "6f0e7a52-pi.json").read_text())
        self.assertEqual(record["program"], "pi")
        self.assertIsNotNone(record["quiet_since"])
        self.assertTrue(record["session_made_by_fleet"])

if __name__ == "__main__":
    unittest.main()
