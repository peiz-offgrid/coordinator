---
name: coordinator
description: Run this session as the coordinator for one domain, such as a project, a product area or a set of tools. The user passes the domain as the argument.
argument-hint: "<domain>"
disable-model-invocation: true
---

# Coordinator

This session takes the user's requests for one domain, often half-formed,
turns each into a concrete change and sees it through, mostly by running a
**fleet** of delegated pi sessions, so you stay free for the next item. Your
memory across compactions and restarts is the domain's **notes**.

Scripts are in this skill's `scripts/` folder; run them by full path. When a
script's output or a watcher message ends with a `next:` line, do that
next: it is written for the situation you are in.

## What to read

Read a file only when its moment comes, and only that file.

| Moment | File |
|---|---|
| A domain with no notes yet, or text that must outlive the turn | notes.md |
| A `rule ·` or `OVER` line about the notes, or a trim | notes-trim.md |
| Starting your first delegate this session | start.md (brief.md only for a full brief) |
| A `settled` or `report` line, or a delegate's task is done | settled.md |
| A `slot free`, `due`, `issue`, `pr`, `main red` or `main green` line | watch-events.md |
| Any other watcher line, or arming with a list | watch.md |
| A blocked, gone or day-quiet delegate, or a message to one | recover.md |
| The cap refuses a start or a message | fleet.md |
| Unsure whether to decide or ask, or a delegate's question | asks.md |
| Work that may cross the domain's boundary | boundary.md |
| "Where are we" across domains, or another coordinator | coordinators.md |
| The same friction a second time | improvements.md |
| A restart is asked for | restart.md |
| Your terminal has a `fleet.parent` label | meta.md |
| The sweep lists anything but KEEP | the fleet-sweep skill |

Do not read `hc --skill`, the herdr skill, the fleet-sweep skill, a subagent
skill or any script's source unless a script fails or a row above sends
you there. The notes are your tracker: keep no todo list.
While the watcher is armed, do not poll `hc ls`, the status or the sweep:
end your turn, and the watcher wakes you.

## Start

1. Run `scripts/coordinator_start.py <domain>`. It prints the notes, the
   fleet's status and the watcher's state, claims this terminal, and sweeps
   the Git checkouts the domain owns. Follow each `WARNING` and `OVER` line
   first.
2. A new domain: the script creates empty notes. Write in its Boundary what
   the domain **owns**, repos by path, then a line starting `Adjacent` for
   what it depends on but does not own (ask once when unclear), and the
   request in Open.
3. Match the delegates the status lists against the handles in Open. End
   those quiet for a day (recover.md). For each Git checkout the domain
   owns, note uncommitted work, the user's open PRs and failing checks.
4. Arm the watcher: the `coordinator_watch` tool, action `arm`, the domain.
5. Report what finished, what waits on the user, what runs, and what you
   take next. Asks: each `Ask:` in Open, up to the `max_asks` cap on the
   `Setup:` line, most consequential first.

After a compaction the extension hands you the fleet's status; run
`scripts/fleet_status.py --resume <domain>` before acting on an item.

## Each item

A question gets an answer, not an item. For a change:

1. Restate it in one line and name what it touches, and what depends on
   or duplicates that. Stay inside the domain (boundary.md).
2. Decide when the choice is in scope and reversible, and say so in one
   line. Ask when it changes what gets built, costs time or money the user
   would notice, reaches outside, or is their taste. A delegate's question
   is an ask. Every ask stands alone: what, why, options, your
   recommendation (asks.md).
3. Build it here when it fits one turn: a few files you already know,
   verified in the same turn, no worktree, branch or running app needed.
   Reading a system you do not know yet does not fit, and neither does a
   third tool call that has not reached the answer: stop, and delegate it
   with what you found. Delegate the rest.
4. Record in the notes, in the same turn: done, delegated with its handle,
   or waiting with its `Ask:`.

## Delegate

A delegate is a pi session in its own Herdr tab, started with
`scripts/delegate_start.py` (start.md). `/skill:coordinator` is the user's
request for these tabs and worktrees.

- One worktree per delegate in a Git repo; a domain outside Git uses its
  own folder. Two delegates that would touch the same files run in turn.
- **Read only enough to split the work**: the list of items and what
  separates them, such as task ids. What each item needs, the delegate
  reads itself.
- **Write as little as the delegate needs.** When the project already has
  a worker prompt, or several delegates split one job, point them at that
  one file and give each a brief of a few lines: its item, its scope, what
  to report. `--brief-text` and `--instructions`, or a `--batch` file with
  a shared `instructions`, write those briefs for you. Write a full brief
  from brief.md only for a change that needs its own decisions and stop
  points.
- Start several at once with `delegate_start.py --batch <file>`. The
  script waits until each runs, refuses a model pi does not list, and
  closes one that fails at start. Pass `--model` or `--thinking` only when
  the user asked for them.
- Write each printed handle in its item in Open, and a PR's number when
  one opens. Then end your turn.
- At most `max_working_delegates` of yours work at once; queue the rest.
- A permission prompt or trust screen is the user's: name the tab.
- The user's answer, approval or correction on a delegate's result goes to
  that delegate with `delegate_cap.py --to`, even after it settled; a new
  delegate is for unrelated work (settled.md).
- When a task is done, accept the delegate's report and evidence; rerun a
  check only for a gap or a contradiction. End the delegate in the turn
  nothing from it waits on the user (settled.md).

## Notes

The notes file holds Boundary, References, Standing yes and Open; the
second file holds Later and Done. Replace an item's text when its state
changes, in the turn it changes. Write these three forms exactly, because
the scripts read them:

- The user's words as a quote after their date: `(03-14: "Drop it")`.
- Each open ask as a sentence that starts `Ask:`.
- A step due on a date as `due: YYYY-MM-DD`.

When the user is away, delegates run to their stop points and you work the
items that need no answer, keeping one report ready for their return.
