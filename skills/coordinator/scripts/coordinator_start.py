#!/usr/bin/env python3
"""
Everything a coordinator's Start needs from the scripts, in one call:

  coordinator_start.py <domain> [--name <label>] [--no-pin]

1. fleet_status.py --resume <domain>: the notes, the Later items' first lines,
   the fleet's status, open issues the notes do not name, the watcher.
2. coordinator_restart.py claim <domain>: this terminal becomes the domain's
   coordinator.
3. The fleet-sweep report for the Git checkouts the Boundary owns (the paths
   before its `Adjacent` line), with sizes left out. A domain that owns no
   checkout skips it and says so: there is nothing to sweep.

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

from notes_files import domain_files, section_text  # noqa: E402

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


def part(title: str, command: list[str]) -> int:
    print(f"== {title}", flush=True)
    done = subprocess.run(command)
    print(flush=True)
    return done.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("domain")
    parser.add_argument("--name", help="the tab and Inbox title, as for coordinator_restart.py claim")
    parser.add_argument("--no-pin", action="store_true", help="leave the tab unpinned")
    args = parser.parse_args()

    codes = [part(f"fleet_status.py --resume {args.domain}",
                  [sys.executable, str(HERE / "fleet_status.py"), "--resume", args.domain])]
    claim = [sys.executable, str(HERE / "coordinator_restart.py"), "claim", args.domain,
             *(["--name", args.name] if args.name else []), *(["--no-pin"] if args.no_pin else [])]
    codes.append(part(f"claim {args.domain}", claim))

    checkouts = owned_checkouts(domain_files(args.domain).notes)
    if not checkouts:
        print("== sweep\nskipped: the Boundary owns no Git checkout, so there are no worktrees or branches to sweep.\n")
    elif SWEEP.is_file():
        codes.append(part("sweep.py report " + " ".join(checkouts),
                          [sys.executable, str(SWEEP), "report", *checkouts, "--no-sizes"]))
    else:
        print(f"== sweep\nskipped: no fleet-sweep skill at {SWEEP.parent.parent}\n")

    print(f"next: act on each WARNING and OVER line above, then arm the watcher with the coordinator_watch tool "
          f"(action arm, domain {args.domain}), then report as the skill's Start says.")
    return next((code for code in codes if code), 0)


if __name__ == "__main__":
    sys.exit(main())
