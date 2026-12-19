#!/usr/bin/env python3
"""
Start a delegate in its own Herdr app tab, listed under its coordinator.

  delegate_start.py <name> --task "<task>" --cwd <worktree> --brief <path> [--model <pi model>] [--thinking <level>]
  delegate_start.py <name> --task "<task>" --cwd <worktree> --resume <session id> [--model <pi model>] [--thinking <level>]
  delegate_start.py <name> --task "<task>" --cwd <folder> --brief-text "<a few lines>" [--instructions <shared file>]
  delegate_start.py --batch <file.json>

--brief-text writes a short brief for you, to <notes_dir>/briefs/<name>/BRIEF.md
(with a time suffix when that folder is taken), headed by the task and, with
--instructions, by a line telling the delegate to read that shared file
first. Use it when the delegates share one instructions file, or the project
already has a worker prompt, so each brief only names its share.

--batch starts several new delegates at once. The file is a JSON list of
objects with the keys name, task, cwd, and brief or brief_text, and
optionally instructions, model, thinking and in_main_checkout; or an object
{"instructions": <shared file>, "delegates": [...]} whose instructions every
delegate without its own gets. Each start runs as above, in parallel; their
cap checks and launches take turns, so each check counts the ones before
it. It prints each start's output, then one line per delegate, and exits
with the highest exit status among them.

Run it from the coordinator's terminal, after the worktree and the brief
exist. It runs the cap check, then starts pi in a new herdr-core terminal
whose first message is "Read <brief> and do what it says." When
the brief lacks any of the report headings "## Questions for the user",
"## Issues filed" and "## Findings", it first adds to the brief file. A brief
with its own "Report" heading gets only brief.md's list of the missing
headings and its lead sentence, at the end of that section. Any other brief
gets brief.md's Report section appended, with your terminal's address in it and without
the entries for headings the brief already has. A code block or HTML comment
the brief leaves open is closed before anything is added after it.

A new delegate's --cwd may not be inside a repo's main checkout, the working
tree a repo was cloned into: create a linked worktree for it. A domain that
works in a shared main checkout on purpose, such as a dotfiles repo, passes
--in-main-checkout. A linked worktree and a folder outside Git need neither.

A delegate runs `pi --session-id <id>` with the config's delegate_pi_args,
`--model <pattern>` when --model is given (such as anthropic/claude-sonnet-5-5,
or provider/id:thinking) and pi's default model otherwise, and `--thinking`
when --thinking is given. The session id is made here and written on its
terminal as fleet.session, with fleet.agent=pi.

When a new delegate's pi stops on its "Trust project folder?" screen, which
waits for the user before it starts, nothing is typed: the script prints the
tab and the screen and exits 3. The user answers it in that tab. pi shows it
only for a folder with project resources such as .pi/extensions or
.pi/settings.json and no saved trust decision. Screen lines that are part of
the brief or the instructions file are ignored, since the agent may print them
once it runs. A --resume start reads no screen: the session redraws its
earlier transcript, which can quote that screen.

With --resume it starts that existing session again and sends nothing: use it
for a delegate whose terminal is gone, with the session id from its backlog
handle. A delegate ended with delegate_end.py comes back with
`delegate_end.py --resume <name>`. The terminal is this coordinator's child,
so the app lists the delegate under it, and it keeps running when the
coordinator's session ends. The Coordinator layout's sidebar names its tab
"<domain> [<task>]", and its
terminal carries fleet.domain=<domain>, which is how delegate_cap.py,
fleet_status.py and fleet_watch.py find it. It also carries
fleet.brief=<the brief's absolute path>, so fleet_watch.py and
delegate_end.py read the REPORT.md beside the brief. --resume sets it again
from the ended record, when there is one.

<name> is the terminal's name: 1 to 32 of a-z, 0-9, - and _. Use it with
`hc send`, `hc read`, `hc get` and the other scripts.

It prints the delegate's handle. Write that line in the task's item in
your notes' Open section.

Exit status: 0 started, 1 refused by the cap check, 2 the start could not run,
3 started, but the agent waits on a screen the user must answer.
"""

from __future__ import annotations

import argparse
import fcntl
import datetime as dt
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assignments  # noqa: E402
import config  # noqa: E402
import fleet  # noqa: E402
import live_without_status  # noqa: E402
from brief_additions import add_report_section  # noqa: E402
from fleet import CheckError  # noqa: E402
from notes_files import NOTES_DIR  # noqa: E402
from restart_screen import TRUST_SCREEN_MARKERS  # noqa: E402

WAITS_ON_THE_USER = 3
PI_TRUST_SCREEN = "Trust project folder?"
# Text that only pi's blocking startup screens show, mapped to each screen's title.
WAITING_SCREENS = {fleet.PI: {marker: PI_TRUST_SCREEN for marker in TRUST_SCREEN_MARKERS}}
LINE_DECORATION = " \t\xa0│┃└├╰─•·›❯⎿>"
TRUNCATION_MARKS = " \t\xa0…"


def collapsed(text: str) -> str:
    return " ".join(text.lower().split())


def screen_without_quoted_text(screen: str, quoted: list[str]) -> str:
    """The screen's lines that are not part of a quoted text, such as the brief the agent read and printed.

    A line counts as part of a quoted text when, without its leading decoration and trailing truncation mark, it
    appears in that text, ignoring case and whitespace. A blocking screen's option line, such as "2. Trust all and
    continue", stays unless a quoted text holds it whole, number included.
    """
    sources = [collapsed(text) for text in quoted if text]
    kept = []
    for line in screen.splitlines():
        content = collapsed(line.lstrip(LINE_DECORATION).rstrip(TRUNCATION_MARKS))
        if content and not any(content in source for source in sources):
            kept.append(line)
    return "\n".join(kept)


def waiting_screen(agent: str, screen: str, quoted: list[str] | None = None) -> str:
    """The title of the screen that stops pi before it starts and waits for the user, or ""."""
    shown = collapsed(screen_without_quoted_text(screen, quoted or []))
    return next((title for text, title in WAITING_SCREENS[agent].items() if text.lower() in shown), "")


def text_of(path: str | None) -> str:
    try:
        return Path(path).read_text() if path else ""
    except OSError:
        return ""


def main_checkout(cwd: str) -> bool:
    """cwd is in a repo's main working tree, not in a linked worktree."""
    git_dir = fleet.git(cwd, "rev-parse", "--path-format=absolute", "--git-dir")
    common_dir = fleet.git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    in_work_tree = fleet.git(cwd, "rev-parse", "--is-inside-work-tree") == "true"
    return in_work_tree and bool(git_dir) and git_dir == common_dir


def keep_scratch_out_of_git(cwd: str) -> bool:
    """Make Git ignore the .scratch folder that holds a delegate's brief and report. True when it changed.

    The rule goes in the repo's info/exclude, which is not committed.
    """
    if fleet.git(cwd, "rev-parse", "--git-dir") is None or fleet.git(cwd, "check-ignore", "-q", ".scratch/BRIEF.md") is not None:
        return False
    common = fleet.git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    exclude = Path(common) / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_text() if exclude.is_file() else ""
    exclude.write_text(existing + ("" if existing.endswith("\n") or not existing else "\n") + ".scratch/\n")
    return True


FAILED_AT_START = 4
# Set for the starts --batch runs, which print no next: line of their own.
BATCHED = os.environ.get("COORDINATOR_BATCHED") == "1"


def start_lock():
    """Held from the cap check until the delegate's terminal runs, so parallel starts count each other."""
    folder = assignments.delegates_dir()
    folder.mkdir(parents=True, exist_ok=True)
    handle = open(folder / ".start.lock", "w")
    fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def write_brief(name: str, task: str, text: str, instructions: str | None) -> str:
    """Write a short brief under <notes_dir>/briefs/<name>/, or a fresh folder beside it when that one is taken,
    since a report left in it would read as this delegate's."""
    folder = NOTES_DIR / "briefs" / name
    if folder.exists() and any(folder.iterdir()):
        folder = folder.with_name(f"{name}-{dt.datetime.now().strftime('%y%m%d-%H%M%S')}")
    folder.mkdir(parents=True, exist_ok=True)
    lead = f"Read {instructions} first and follow it. This brief names your share.\n\n" if instructions else ""
    path = folder / "BRIEF.md"
    path.write_text(f"# Brief: {task}\n\n{lead}{text.strip()}\n")
    return str(path)


def run_batch(path: str) -> int:
    try:
        loaded = json.loads(Path(path).expanduser().read_text())
        shared = None
        if isinstance(loaded, dict):
            shared, loaded = loaded.get("instructions"), loaded.get("delegates")
        entries = loaded
        if not isinstance(entries, list) or not entries:
            raise ValueError("it holds no list of delegates")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"an entry is not an object: {entry}")
            missing = [key for key in ("name", "task", "cwd") if not entry.get(key)]
            if not (entry.get("brief") or entry.get("brief_text")):
                missing.append("brief or brief_text")
            if missing:
                raise ValueError(f"an entry lacks {', '.join(missing)}: {entry}")
            if shared and entry.get("brief_text") and not entry.get("instructions"):
                entry["instructions"] = shared
    except (OSError, ValueError) as error:
        print(f"delegate_start: could not read the batch {path}: {error}", file=sys.stderr)
        return 2
    names = [entry["name"] for entry in entries]
    if len(set(names)) != len(names):
        print("delegate_start: the batch names a delegate twice", file=sys.stderr)
        return 2
    children = []
    for entry in entries:
        argv = [sys.executable, os.path.abspath(sys.argv[0]), entry["name"], "--task", entry["task"],
                "--cwd", entry["cwd"],
                *(["--brief", entry["brief"]] if entry.get("brief") else ["--brief-text", entry["brief_text"]]),
                *(["--instructions", entry["instructions"]] if entry.get("brief_text") and entry.get("instructions")
                  else []),
                *(["--model", entry["model"]] if entry.get("model") else []),
                *(["--thinking", entry["thinking"]] if entry.get("thinking") else []),
                *(["--in-main-checkout"] if entry.get("in_main_checkout") else [])]
        children.append((entry["name"], subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                         text=True, env={**os.environ, "COORDINATOR_BATCHED": "1"})))
    results = []
    for name, child in children:
        output, _ = child.communicate()
        results.append((name, child.returncode))
        print(f"== {name} (exit {child.returncode})\n{output.rstrip()}\n")
    meaning = {0: "started", WAITS_ON_THE_USER: "waits on the user's trust screen", FAILED_AT_START: "failed at start"}
    for name, code in results:
        print(f"{name}: {meaning.get(code, f'not started (exit {code})')}")
    started = [name for name, code in results if code in (0, WAITS_ON_THE_USER)]
    if started:
        print(f"next: write the handle of {', '.join(started)} in Open, fix and start again any that did not start, "
              "name the tabs in your reply, and end your turn: the watcher wakes you.")
    else:
        print("next: fix the cause each start printed, then start them again.")
    return max(code for _, code in results)
SECONDS_TO_WATCH_FOR_FAILURE = float(os.environ.get("COORDINATOR_FAILURE_WATCH_SECONDS", "15"))


def failed_at_start(address: str, session: str) -> str | None:
    """pi's error message when the new delegate fails in its first seconds, such as on a model its provider
    refuses; None once it has answered or the time is up. "" for an error with no message."""
    deadline = time.time() + SECONDS_TO_WATCH_FOR_FAILURE
    while time.time() < deadline:
        try:
            terminal = fleet.terminal_or_none(address)
        except (CheckError, ValueError):
            terminal = {}
        if terminal is None:
            return "its terminal ended"
        status = (terminal or {}).get("status")
        state = status.get("state") if isinstance(status, dict) else status
        if state == "error":
            return str(status.get("msg") or "") if isinstance(status, dict) else ""
        if fleet.last_response(session, dt.datetime.now(dt.timezone.utc)) is not None:
            return None
        time.sleep(1)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", nargs="?", help="the delegate's terminal name")
    parser.add_argument("--task", help='a few words for the tab, as in "retry button"')
    parser.add_argument("--cwd", help="the delegate's worktree, or the domain's folder when it has no repo")
    parser.add_argument("--batch", metavar="FILE", help="start the delegates this JSON list names, in parallel")
    parser.add_argument("--brief", help="path to the brief the delegate reads first")
    parser.add_argument("--brief-text", help="a short brief to write for it, instead of --brief")
    parser.add_argument("--instructions", help="with --brief-text: a shared file the delegate reads first")
    parser.add_argument("--model", help="a pi model pattern, such as anthropic/claude-sonnet-5-5, for a new delegate "
                                        "or a resumed one that finished no turn yet; without it, pi's default")
    parser.add_argument("--thinking", "--effort", dest="thinking", choices=fleet.PI_THINKING_LEVELS,
                        help="pi's thinking level; pass again with --resume when set at start")
    parser.add_argument("--resume", metavar="SESSION", help="start this existing session again instead of a new one")
    parser.add_argument("--in-main-checkout", action="store_true",
                        help="allow a --cwd inside a repo's main checkout, for a domain that works there on purpose")
    args = parser.parse_args()
    if args.batch:
        if args.name or args.resume:
            parser.error("--batch takes its delegates from the file, with no name or --resume")
        return run_batch(args.batch)
    if not (args.name and args.task and args.cwd):
        parser.error("a start needs <name>, --task and --cwd, or --batch <file>")
    if args.brief and args.brief_text:
        parser.error("pass --brief or --brief-text, not both")
    if args.instructions and not args.brief_text:
        parser.error("--instructions goes with --brief-text")
    if args.resume and (args.brief or args.brief_text):
        parser.error("--resume takes an existing session, not a brief")
    if not args.resume and not (args.brief or args.brief_text):
        parser.error("for a new delegate pass --brief or --brief-text; for an existing one pass --resume <session id>")

    try:
        herd = fleet.Fleet()
        domain = assignments.validate_safe_id(herd.own_domain(), "domain")
        coordinator = herd.coordinator_of(domain)
        cwd = os.path.realpath(os.path.expanduser(args.cwd))
        if args.brief_text:
            if args.instructions and not os.path.isfile(os.path.expanduser(args.instructions)):
                raise CheckError(f"no instructions file at {args.instructions}")
            if fleet.find_agent(herd.agents, args.name):
                raise CheckError(f"a live agent is already named {args.name}")
            instructions = os.path.realpath(os.path.expanduser(args.instructions)) if args.instructions else None
            args.brief = write_brief(args.name, args.task, args.brief_text, instructions)
        brief = os.path.realpath(os.path.expanduser(args.brief)) if args.brief else None
        if not os.path.isdir(cwd):
            raise CheckError(f"no folder at {cwd}")
        if brief and not os.path.isfile(brief):
            raise CheckError(f"no brief at {brief}")
        if not args.resume and not args.in_main_checkout and main_checkout(cwd):
            raise CheckError(
                f"{cwd} is inside a repo's main checkout. A delegate works in a linked worktree of its own: create "
                f"one with `git -C {cwd} worktree add <parent>/worktrees/<repo>/<name> -b <branch> <base>` and pass "
                "it as --cwd. A domain that works in this shared checkout on purpose passes --in-main-checkout")
        if keep_scratch_out_of_git(cwd):
            print(f"Git did not ignore .scratch/ in {cwd}, so it was added to the repo's info/exclude")
        if fleet.find_agent(herd.agents, args.name):
            raise CheckError(f"a live agent is already named {args.name}")
        if args.resume and any(fleet.session_of(a) == args.resume for a in herd.agents):
            raise CheckError(f"session {args.resume} is already running")
        if args.resume and not fleet.transcript_of(args.resume):
            raise CheckError(f"no transcript for session {args.resume}")
        effective = config.effective_config(domain)
        if args.model:
            why = fleet.unknown_model(args.model, fleet.pi_models())
            if why:
                raise CheckError(why)
        if not coordinator.get("space"):
            raise CheckError(f"terminal {coordinator['address']} has no herdr.space label, so the new tab has no space to open in")

        lock = start_lock()
        cap_flags = ["--resuming", args.name] if args.resume else ["--starting", args.name]
        cap = subprocess.run([sys.executable, str(Path(__file__).with_name("delegate_cap.py")), *cap_flags],
                             capture_output=True, text=True)
        print(cap.stdout + cap.stderr, end="")
        if cap.returncode != 0:
            return cap.returncode

        if brief and add_report_section(brief, coordinator["address"]):
            print(f"The brief lacked report headings, so they were added from brief.md's Report section to {brief}")

        tab_label = f"{domain} [{args.task}]"
        instr_path, _ = config.load_instructions(domain, cfg=effective)
        first_message = None if args.resume else (
            f"Read {brief} and do what it says."
            + (f" Also follow the user's instructions in {instr_path}." if instr_path else "")
        )
        session = args.resume or str(uuid.uuid4())
        ended_record = fleet.ended_record_path(session)
        existing_assignment = assignments.find_assignment(session=session) if args.resume else None
        if args.resume and ended_record.is_file():
            saved = json.loads(ended_record.read_text())
        else:
            saved = existing_assignment or {}
        chosen_model = args.model or saved.get("model")
        chosen_effort = args.thinking or saved.get("effort")
        prior = fleet.last_response(session, dt.datetime.now(dt.timezone.utc)) if args.resume else None
        # pi restores a session's own model; a chosen one is passed only to a session that never responded.
        program = fleet.pi_command(session, tab_label, effective["delegate_pi_args"],
                                   model=chosen_model if (not args.resume or prior is None) else None,
                                   thinking=chosen_effort, first_message=first_message)
        labels = {"fleet.domain": domain, "fleet.task": args.task, "fleet.parent": coordinator["address"],
                  "fleet.agent": fleet.PI, "fleet.session": session}
        brief_label = brief or saved.get("brief")
        if brief_label:
            labels["fleet.brief"] = brief_label
        if chosen_model:
            labels["fleet.model"] = chosen_model
        if chosen_effort:
            labels["fleet.effort"] = chosen_effort
        quoted = [text_of(brief), text_of(instr_path)]
        started, handle = fleet.start_delegate(
            args.name, cwd, tab_label, labels,
            config.with_delegate_env(program, env=effective["delegate_env"]), coordinator,
            waiting_screen=None if args.resume else lambda screen: waiting_screen(fleet.PI, screen, quoted),
        )
        lock.close()
        address = started["address"]
        if not (started["running"] or live_without_status.process_alive(address)):
            raise CheckError(f"no agent showed in terminal {address} within {fleet.SECONDS_TO_WAIT_FOR_AGENT} "
                             f"seconds. It shows:\n{fleet.terminal_text(address)}\n"
                             f"Remove a finished terminal with `hc rm {address}` before trying again")
        failed = failed_at_start(address, session) if not started["waiting_on"] else None
        if failed is not None:
            try:
                fleet.end_terminal(address)
            except CheckError:
                pass
            print(f"delegate_start: {args.name} failed right after it started: {failed or 'pi shows an error'}. "
                  f"Its terminal {address} was closed and nothing was recorded. Fix the cause, such as the model, and "
                  "start it again.", file=sys.stderr)
            return FAILED_AT_START
        try:
            assignments.save_assignment({
                "name": args.name,
                "domain": domain,
                "session": session,
                "cwd": cwd,
                "runtime": "herdr",
                "program": fleet.PI,
                "task": args.task,
                "brief": brief_label,
                "model": chosen_model,
                "effort": chosen_effort,
                "tab_label": tab_label,
                "handle": handle,
            })
        except (OSError, ValueError) as error:
            raise CheckError(
                f"started {args.name} in terminal {address} (session {session}), "
                f"but could not save assignment record: {error}"
            ) from error
        if ended_record.exists():
            ended_record.unlink()
    except (CheckError, OSError, KeyError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"delegate_start: could not start: {type(error).__name__}: {error}", file=sys.stderr)
        return 2

    _, branch, commit, _ = fleet.repo_of(cwd, {})
    started_at = dt.datetime.now(dt.timezone.utc).strftime("%m-%d %H:%MZ")
    model_and_effort = " ".join(filter(None, [chosen_model, chosen_effort]))
    resume_tail = f"{model_and_effort + '; ' if model_and_effort else ''}resumed {started_at}"
    print(f"started {args.name} as terminal {address}, tab \"{tab_label}\". Handle:")
    print(f"  - {args.name} | {address} | \"{tab_label}\" | {cwd} | {branch or commit or 'no repo'} | {session} | "
          + (resume_tail if args.resume else f"{model_and_effort}; started {started_at}; brief {brief}"))
    if started["waiting_on"]:
        agent_name = fleet.AGENT_NAMES[fleet.PI]
        print(f"{args.name} waits on {agent_name}'s \"{started['waiting_on']}\" screen in tab \"{tab_label}\" "
              f"(terminal {address}). Nothing was typed: the user answers it there, and {agent_name} then reads the "
              "brief.")
        if not BATCHED:
            print(f"next: write the handle in its item in Open, and tell the user tab \"{tab_label}\" waits on them.")
        return WAITS_ON_THE_USER
    if not started["running"]:
        print(live_without_status.note(address, fleet.PI))
    if args.resume:
        print(f"Nothing was sent.\nnext: send it the work with "
              f"{fleet.SCRIPTS}/delegate_cap.py --to {args.name} --send \"<what arrived>\"")
    elif not BATCHED:
        print("next: write the handle in its item in Open, name the tab in your reply, and end your turn: the watcher "
              "wakes you when it settles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
