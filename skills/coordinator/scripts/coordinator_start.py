#!/usr/bin/env python3
"""
Everything a coordinator's Start needs from the scripts, in one call:

  coordinator_start.py <domain> [--name <label>] [--no-pin]

1. coordinator_restart.py claim <domain>: this terminal becomes the domain's
   coordinator.
2. fleet_status.py --resume <domain>: the notes, the Later items' first lines,
   the fleet's status, open issues the notes do not name, the watcher.
3. The fleet-sweep report for the Git checkouts the Boundary owns (the paths
   before its `Adjacent` line), with sizes left out. A domain that owns no
   checkout skips it and says so: there is nothing to sweep.

A domain with no notes yet gets them first: the notes file with empty
Boundary, References, Standing yes and Open sections, and the second file
with Later and Done, so the rest runs in the same call. The last line then
says to fill in the Boundary and the request.

Each part prints under its own heading, and the last line says what is left
for the session to do. The exit status is the first non-zero one of the
parts, or 0.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(os.path.abspath(sys.argv[0])).parent if sys.argv and sys.argv[0] else Path(__file__).parent
if not (HERE / "fleet.py").is_file():
    HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from assignments import validate_safe_id  # noqa: E402
from notes_files import NOTES_DIR, NOTES_SUFFIX, domain_files, section_text  # noqa: E402

SWEEP = HERE.parent.parent / "fleet-sweep" / "scripts" / "sweep.py"


def owned_checkouts(notes: Path) -> list[str]:
    """The Git checkouts the Boundary names before its Adjacent line, by their top folder."""
    if not notes.is_file():
        return []
    owned = re.split(r"(?m)^\s*(?:[-*]\s*)?\**Adjacent", section_text(notes.read_text(), "## Boundary"), maxsplit=1)[0]
    found = []
    for path in re.findall(r"(?<![\w.])(?:~|/)[\w./-]+", owned):
        folder = os.path.realpath(os.path.expanduser(path.rstrip("./")))
        if not Path(folder).is_dir() or folder in found:
            continue
        top = subprocess.run(["git", "-C", folder, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if top.returncode == 0 and top.stdout.strip() == folder:
            found.append(folder)
    return found


def create_notes(domain: str, notes: Path, later: Path) -> None:
    """The two files a new domain starts with, as notes.md's example shows, with nothing filled in."""
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text(f"# {domain} notes\n\n## Boundary\n\n## References\n\n"
                     f"- Later and Done: `{later.name}`, beside this file. Search it. Do not read it whole.\n\n"
                     "## Standing yes\n\n## Open\n")
    if not later.exists():
        later.write_text("## Later\n\n## Done\n")


def part(title: str, command: list[str]) -> int:
    """Run one part and print what it prints, less its own next: lines: the last line of this script says what
    comes next for all of them."""
    print(f"== {title}", flush=True)
    done = subprocess.run(command, capture_output=True, text=True)
    kept = [line for line in done.stdout.splitlines() if not line.startswith("next: ")]
    print("\n".join(kept).rstrip())
    if done.stderr.strip():
        print(done.stderr.rstrip())
    print(flush=True)
    return done.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("domain")
    parser.add_argument("--name", help="the tab and Inbox title, as for coordinator_restart.py claim")
    parser.add_argument("--no-pin", action="store_true", help="leave the tab unpinned")
    args = parser.parse_args()
    try:
        validate_safe_id(args.domain, "domain")
    except ValueError as error:
        parser.error(str(error))
    files = domain_files(args.domain)
    new = not files.notes.is_file()
    if new:
        create_notes(args.domain, NOTES_DIR / f"{args.domain}{NOTES_SUFFIX}", files.later)
        files = domain_files(args.domain)
        print(f"== new domain\ncreated {files.notes} and {files.later.name} beside it, with empty sections.\n")

    # Claim first, so the status below already finds this terminal as the domain's coordinator.
    claim = [sys.executable, str(HERE / "coordinator_restart.py"), "claim", args.domain,
             *(["--name", args.name] if args.name else []), *(["--no-pin"] if args.no_pin else [])]
    codes = [part(f"claim {args.domain}", claim)]
    codes.append(part(f"fleet_status.py --resume {args.domain}",
                      [sys.executable, str(HERE / "fleet_status.py"), "--resume", args.domain]))

    checkouts = owned_checkouts(files.notes)
    if not checkouts:
        print("== sweep\nskipped: the Boundary owns no Git checkout, so there are no worktrees or branches to sweep.\n")
    elif SWEEP.is_file():
        codes.append(part("sweep.py report " + " ".join(checkouts),
                          [sys.executable, str(SWEEP), "report", *checkouts, "--no-sizes"]))
    else:
        print(f"== sweep\nskipped: no fleet-sweep skill at {SWEEP.parent.parent}\n")

    if new:
        print(f"next: write the Boundary in {files.notes}: what the domain owns, repos by path, then a line starting "
              f"`Adjacent` for what it depends on; put the user's request in Open; then arm the watcher with the "
              f"coordinator_watch tool (action arm, domain {args.domain}). Read notes.md only to write more than this.")
    else:
        print(f"next: act on each WARNING and OVER line above, then arm the watcher with the coordinator_watch tool "
              f"(action arm, domain {args.domain}), then report as the skill's Start says.")
    return next((code for code in codes if code), 0)


if __name__ == "__main__":
    sys.exit(main())
