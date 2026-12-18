"""Tests for coordinator_restart screen reading, watch_issues viewer login, and foreign --pr watch pruning."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import add_script_paths
from tests.screens import PI_TRUST_SCREEN, pi_screen

add_script_paths()
import coordinator_restart  # noqa: E402
import pi_sessions  # noqa: E402
import restart_screen  # noqa: E402
import watch_cache  # noqa: E402
import watch_domain  # noqa: E402
import watch_issues  # noqa: E402
import watch_prs  # noqa: E402


def session_line(**entry) -> str:
    return json.dumps(entry) + "\n"


def assistant(text: str, stop: str = "stop", at: str = "2026-12-01T10:00:00.000Z") -> str:
    return session_line(type="message", id="a", timestamp=at,
                        message={"role": "assistant", "content": [{"type": "text", "text": text}], "stopReason": stop})


class TestRepliedReadyAndPromptBox(unittest.TestCase):
    def check_reply(self, reply: str) -> bool:
        with mock.patch.object(coordinator_restart.fleet, "last_reply", return_value=reply):
            return coordinator_restart.replied_ready({"address": "t17", "session": "s1"})

    def test_accepts_single_line_multi_paragraph_curly_quotes_and_natural_prose(self):
        for reply in ("ready for restart", "‘ready for restart’",
                      "Notes committed with no open asks, and I'm ready for restart.",
                      "Closed the answered inbox item, committed 91ae093, and disarmed the watcher.\n\n"
                      "Nothing else is running.\n\nready for restart",
                      "Notes committed.\n\nDisarmed the watcher; ready for\nrestart."):
            self.assertTrue(self.check_reply(reply), reply)

    def test_rejects_negations_and_meta_mentions(self):
        for reply in (
            "", "Checked status.",
            "Not ready for restart.",
            "Uncommitted notes remain, so I am not yet ready for restart.",
            "The coordinator isn’t ready for restart.",
            "Waiting on delegate d1 before I'm ready for restart.",
            "Answer the inbox question first, then I'll be ready for restart.",
            "Almost ready for restart.",
            "Once done I will reply: \"ready for restart\".",
            "Reply with \"ready for restart\".",
            "Print the line 'ready for restart'.",
        ):
            self.assertFalse(self.check_reply(reply), reply)

    def test_the_reply_comes_from_the_last_assistant_message_in_the_pi_session_file(self):
        with tempfile.TemporaryDirectory() as agent_dir:
            folder = Path(agent_dir) / "sessions" / "--work--"
            folder.mkdir(parents=True)
            (folder / "2026-12-01T09-00-00-000Z_s1.jsonl").write_text(
                session_line(type="session", version=3, id="s1", timestamp="2026-12-01T09:00:00.000Z", cwd="/work")
                + assistant("Disarmed the watcher.\n\nready for restart", at="2026-12-01T10:00:00.000Z")
                + assistant("", stop="error", at="2026-12-01T10:05:00.000Z")
                + session_line(type="compaction", id="c", timestamp="2026-12-01T10:06:00.000Z", summary="s",
                               firstKeptEntryId="a"))
            with mock.patch.dict(os.environ, {"PI_CODING_AGENT_DIR": agent_dir}):
                self.assertTrue(coordinator_restart.replied_ready({"address": "t17", "session": "s1"}))
                self.assertEqual(pi_sessions.transcript_marks("s1"),
                                 ("2026-12-01T10:00:00.000Z", "2026-12-01T10:06:00.000Z"))
                self.assertEqual(pi_sessions.last_response("s1").isoformat(), "2026-12-01T10:00:00+00:00")
                self.assertIsNone(pi_sessions.session_file("other"))

    def test_prompt_box_reads_drafts_multiline_drafts_and_missing_box(self):
        self.assertEqual(restart_screen.prompt_box_content(pi_screen()), "")
        self.assertEqual(restart_screen.prompt_box_content(pi_screen("/quit")), "/quit")
        self.assertEqual(restart_screen.prompt_box_content(pi_screen("/quit\nsecond line of unsent draft")),
                         "/quit\nsecond line of unsent draft")
        dialog_screen = " ready for restart\n Allow? → Yes  No\n"
        self.assertIsNone(restart_screen.prompt_box_content(dialog_screen))
        with mock.patch.object(coordinator_restart, "run", return_value=dialog_screen) as fake_run:
            with self.assertRaises(coordinator_restart.Refused):
                coordinator_restart.exit_session({"address": "t17"})
            self.assertEqual(fake_run.call_count, 1)


class TestTrustScreenAfterStart(unittest.TestCase):
    def start_waiting_on(self, screen: str):
        with mock.patch.object(coordinator_restart, "agent_in", return_value=None), \
                mock.patch.object(coordinator_restart.subprocess, "run", return_value=mock.Mock(stdout=screen)) as fake_run, \
                mock.patch.object(coordinator_restart, "SECONDS_TO_WAIT_FOR_START", 0.05), \
                mock.patch.object(coordinator_restart, "POLL_SECONDS", 0.01):
            with self.assertRaises(coordinator_restart.CheckError) as raised:
                coordinator_restart.report_started("t26", "web", tab="Web App")
        return raised.exception, fake_run

    def test_the_trust_screen_is_reported_with_its_tab_and_never_answered(self):
        error, fake_run = self.start_waiting_on(PI_TRUST_SCREEN)
        self.assertIn("terminal t26 (tab Web App) waits on pi's \"Trust project folder?\" screen", str(error))
        self.assertIn("Nothing was typed", str(error))
        self.assertEqual([call.args[0][:2] for call in fake_run.call_args_list], [["hc", "read"]])

    def test_the_trust_heading_alone_is_recognized_with_either_capital(self):
        for heading in ("Trust project folder?", "trust Project Folder?"):
            self.assertTrue(restart_screen.shows_trust_screen(f"\n {heading}\n"))
        self.assertFalse(restart_screen.shows_trust_screen(" Trust me, I created this project.\n"))

    def test_a_screen_without_the_trust_prompt_still_times_out_with_the_read_hint(self):
        error, _ = self.start_waiting_on("starting up\n")
        self.assertIn("no pi session showed in terminal t26", str(error))


class TestWatchIssuesViewerInQuery(unittest.TestCase):
    def test_open_since_uses_graphql_viewer_handles_ghost_and_fails_closed_without_viewer(self):
        commands: list[tuple[str, ...]] = []
        last_page = {"hasNextPage": False, "endCursor": None}
        nodes = [
            {"number": 9, "title": "Mine", "url": "u9", "createdAt": "2026-12-01T12:00:00Z", "author": {"login": "me"}},
            {"number": 8, "title": "Peer", "url": "u8", "createdAt": "2026-12-01T12:00:00Z", "author": {"login": "peer"}},
            {"number": 7, "title": "Deleted", "url": "u7", "createdAt": "2026-12-01T12:00:00Z", "author": None},
        ]

        def fake_run_json(*cmd, cwd=None):
            commands.append(cmd)
            return {
                "data": {
                    "viewer": {"login": "me"},
                    "repository": {
                        "issues": {"pageInfo": last_page, "nodes": []},
                        "pullRequests": {"pageInfo": last_page, "nodes": nodes},
                    },
                }
            }, None

        with mock.patch.object(watch_issues, "run_json", fake_run_json):
            items, failure = watch_issues.open_since("org/app", 1_700_000_000.0)
        self.assertIsNone(failure)
        self.assertEqual([(item["number"], item["opened_by"]) for item in items], [(8, "peer"), (7, "ghost")])
        self.assertTrue(all("user" not in cmd for cmd in commands))

        partial_no_viewer = {
            "data": {
                "viewer": None,
                "repository": {
                    "issues": {"pageInfo": last_page, "nodes": []},
                    "pullRequests": {"pageInfo": last_page, "nodes": nodes},
                },
            }
        }
        with mock.patch.object(watch_issues, "run_json", return_value=(partial_no_viewer, "gh exit 1: partial")):
            items, failure = watch_issues.open_since("org/app", 1_700_000_000.0)
        self.assertIsNone(items)
        self.assertIn("partial", failure)


    def test_open_since_without_pulls_asks_only_for_issues(self):
        commands: list[tuple[str, ...]] = []
        last_page = {"hasNextPage": False, "endCursor": None}
        issue = {"number": 7, "title": "Save fails", "url": "u7", "createdAt": "2026-12-01T12:00:00Z"}

        def fake_run_json(*cmd, cwd=None):
            commands.append(cmd)
            issues = {"pageInfo": last_page, "nodes": [issue]}
            return {"data": {"viewer": {"login": "me"}, "repository": {"issues": issues}}}, None

        with mock.patch.object(watch_issues, "run_json", fake_run_json):
            items, failure = watch_issues.open_since("org/app", 1_700_000_000.0, pulls=False)
        self.assertIsNone(failure)
        self.assertEqual([item["number"] for item in items], [7])
        self.assertIn("withPulls=false", commands[0])
        self.assertIn("withIssues=true", commands[0])


class TestForeignPrDroppedFromWatch(unittest.TestCase):
    def test_pr_snapshot_records_own_and_fails_closed_when_viewer_is_null(self):
        response = {
            "data": {
                "viewer": {"login": "me"},
                "repository": {
                    "p10": {
                        "state": "OPEN",
                        "reviewDecision": "",
                        "headRefName": "feat-mine",
                        "author": {"login": "me"},
                        "reviews": {"totalCount": 0, "nodes": []},
                        "comments": {"totalCount": 0, "nodes": []},
                        "commits": {"nodes": []},
                    },
                    "p20": {
                        "state": "OPEN",
                        "reviewDecision": "APPROVED",
                        "headRefName": "feat-theirs",
                        "author": {"login": "other-dev"},
                        "reviews": {"totalCount": 1, "nodes": [{"author": {"login": "reviewer"}}]},
                        "comments": {"totalCount": 0, "nodes": []},
                        "commits": {"nodes": []},
                    },
                },
            }
        }
        with mock.patch.object(watch_prs, "run_json", return_value=(response, None)):
            snap, failed = watch_prs.pr_snapshot(["org/repo#10", "ext/other#20"])
        self.assertEqual(failed, {})
        self.assertIs(snap["org/repo#10"]["own"], True)
        self.assertIs(snap["ext/other#20"]["own"], False)

        no_viewer = {"data": {"viewer": None, "repository": response["data"]["repository"]}}
        with mock.patch.object(watch_prs, "run_json", return_value=(no_viewer, None)):
            snap, failed = watch_prs.pr_snapshot(["org/repo#10"])
        self.assertEqual(snap, {})
        self.assertIn("viewer login", failed["org/repo"])

    def test_watched_pr_specs_and_prune_state_drop_foreign_pr_when_flag_is_removed(self):
        prs_seen = {
            "org/repo#10": {"slug": "org/repo", "own": True, "state": "OPEN"},
            "org/repo#11": {"slug": "org/repo", "own": False, "state": "OPEN"},
            "ext/other#20": {"slug": "ext/other", "own": False, "state": "OPEN"},
            "org/repo#12": {"slug": "org/repo", "state": "OPEN"},
        }
        kept = watch_domain.watched_pr_specs(
            found=set(),
            watched_before=set(prs_seen),
            open_numbers={"org/repo": []},
            failed={},
            prs_seen=prs_seen,
            text="- tracks ext/other#20 and #11 in prose\n",
        )
        self.assertEqual(kept, {"org/repo#10", "org/repo#12"})

        now = 1_000_000.0
        watch_cache.prune_state({}, prs_seen, set(), kept, [], {"org/repo": []}, now=now)
        self.assertEqual(prs_seen["org/repo#11"]["unwatched_at"], now)
        self.assertEqual(prs_seen["ext/other#20"]["unwatched_at"], now)
        self.assertNotIn("unwatched_at", prs_seen["org/repo#10"])

        watch_cache.prune_state(
            {}, prs_seen, set(), kept, [], {"org/repo": []},
            now=now + watch_cache.UNWATCHED_PR_KEPT_SECONDS,
        )
        self.assertNotIn("org/repo#11", prs_seen)
        self.assertNotIn("ext/other#20", prs_seen)
        self.assertIn("org/repo#10", prs_seen)


if __name__ == "__main__":
    unittest.main()
