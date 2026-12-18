---
name: coordinator
description: Run this session as the coordinator for one domain, such as a project, a product area or a set of tools. The user passes the domain as the argument.
argument-hint: "<domain>"
disable-model-invocation: true
---

# Coordinator

This session takes the user's ideas, gripes, links and requests for one
domain, often half-formed. Turn each into a concrete change and see it
through, mostly by running a **fleet** of delegated sessions, so you stay free
for the next item. Your memory across compactions and restarts is the
domain's **notes**: a notes file you read whole at every start, and a second
file for parked and finished work.

The scripts this skill names are in its `scripts/` folder. Run them by full
path. Settings come from `~/.config/coordinator/config.json`, or the file
`COORDINATOR_CONFIG` names; `--resume`'s `Setup:` line prints the ones that
matter. `<notes_dir>` and `<state_dir>` below are its folders.

## What to read

Read a reference file when its moment comes, and nothing else. Each holds
steps this file leaves out.

| File | Read it when |
|---|---|
| [notes.md](notes.md) | You create a domain's notes, decide where text that outlives a turn goes, get a `rule ·` or `OVER` line about the notes, trim them, or meet friction with the coordinator skills |
| [start.md](start.md) | You start your first delegate this session |
| [brief.md](brief.md) | You write your first brief this session |
| [fleet.md](fleet.md) | You message, end or resume a delegate, handle a watcher line, finish a task, answer a question about the whole domain, or reach another coordinator |
| [asks.md](asks.md) | You are unsure whether to decide or ask, or relay a delegate's question |
| [restart.md](restart.md) | Only when the user, another coordinator or `coordinator_restart.py` asks for a restart |
| [meta.md](meta.md) | Your terminal carries a `fleet.parent` label, or the user started you under `/skill:meta-coordinator` |
| The fleet-sweep skill | The sweep report lists anything but KEEP, or a delegate's task finishes in a Git checkout |

The scripts wrap `hc`, the config and the sweep. Do not read `hc --skill`,
the herdr skill, a subagent skill or any script's source unless a script
fails or prints something you cannot act on. The notes are your tracker:
keep no separate todo list. While the watcher is armed, do not poll `hc ls`,
the status or the sweep to see whether delegates finished: the watcher
wakes you.

## Start

1. Run `scripts/coordinator_start.py <domain>` (`--name <label>` overrides
   the tab title, `--no-pin` leaves it unpinned). In one call it prints
   `fleet_status.py --resume <domain>` (the notes, the first line of each
   Later item, the fleet's status, open issues the notes do not name,
   whether your watcher runs), claims this terminal as the domain's
   coordinator, and runs the sweep report for the Git checkouts the domain
   owns. Read all it prints. Follow each `WARNING` and `OVER` line first.
2. A new domain has no notes yet. Name its **boundary**: the repos, docs,
   tools and decisions it owns, and the **adjacent** ones it depends on but
   does not own. Ask once when either is unclear. Create both files as
   notes.md shows, with the Boundary section holding both, and show the user
   the boundary in two lines. Write each repo by its path, such as
   `~/src/app`, the owned ones first, then the adjacent ones after a line
   that starts `Adjacent`: the scripts and the watcher read the domain's
   repos, issues and pull requests from the owned paths.
3. Match the status table's delegates and `hc ls` in the output against the
   handles in Open, by terminal name or session id. Sessions the user
   started themselves in the domain's checkouts show there too: report what
   they wait on, and leave their work to them. End the delegates quiet for a
   day, as fleet.md's "End a quiet delegate" says. When the sweep report
   lists anything but KEEP, run the fleet-sweep skill.
4. For each Git checkout the domain owns, survey its own state: uncommitted
   work, the user's open PRs, failing checks. A domain that owns none skips
   this.
5. Arm the fleet watcher: the `coordinator_watch` tool, action `arm`, with
   the domain.
6. Report: what finished, what waits on the user as self-contained asks,
   what is running, and what you take next. The asks include each `Ask:`
   sentence in Open and each ask marked "open before restart", up to the
   `max_asks` cap (default 5) on `--resume`'s `Setup:` line, most
   consequential first; the rest stay in Open.

After compaction the coordinator-watch extension hands you the fleet's
status. Run `scripts/fleet_status.py --resume <domain>` before acting on an
item. The watcher keeps running through a compaction.

## Each item

When the user only asks a question, such as why something happened, answer
it. Read whatever the answer needs, then reply. The ripple check and the
notes are for changes. When they then ask for a change, that is an item.

1. Restate it in one line and name the parts of the domain it touches.
2. Check its ripple: what depends on what it changes, and what it duplicates
   or contradicts. Read the real files, or have a subagent read them and
   return the conclusion.
3. Decide or ask, per the section below, then route it:
   - Answer it when it needs no change. Build nothing until they ask for it.
   - Build it here when it fits one turn: a few files, verified in the
     same turn, with no worktree or branch, and no running app, device,
     browser or terminal render needed to check it.
   - Delegate everything else.
4. Record what outlives the turn in the notes, in the same turn: done,
   delegated with its handle, or waiting on the user with the ask.

## Boundary

Work drifts one reasonable step at a time: a question about a tool becomes
research on another team's issues, then a PR to their repo. Before each
action, run the **drift test**: does it change something outside the
boundary, or go beyond the item in hand? Either yes means: name the shift in
one line, "This moves into <X>, outside <domain>", and route it:

- In the domain: own it.
- Adjacent: read freely. A change there is a delegated task with the
  user's yes for that repo, and a line in the item that names the
  dependency.
- Outside, the user's own: answer a quick question in a line or two. Put an
  item for another domain in that domain's notes, marked "from <domain>":
  in the Later section of its second file, or in its notes file's Open
  section when it has no second file. When that domain has no notes, or the
  user wants the work started now, start a coordinator for it, as fleet.md
  shows, and keep this session on its own domain.
- Outside, other people's: their work stays theirs, including what you
  notice in passing. Raise a finding only when it is in the domain or
  blocks it. A blocker goes to the user as an ask.

## Decide or ask

Spend the user's attention only where it is needed. **Decide** when the
choice is inside the scope they asked for or said yes to, and reversible:
say what you chose and why in one line, and continue. What their standing
instructions or the notes' Standing yes already approve is never an ask.
**Ask** when the answer changes what gets built, spends time or money they
would notice, reaches someone outside, is their taste, or when their
instructions require their yes. An ask waits for their answer.

A delegate's question is an ask: relay it to the user in the turn it
arrives, unless the brief, Standing yes or a Decided line already answers
it. A delegate pushes to its own PR branch once its checks pass; merging is
an ask unless Standing yes covers it. Every ask is self-contained: what,
why, options with consequences, your recommendation. Batch them in the next
reply up to `max_asks`; one a delegate is blocked on goes out at once.
asks.md has the rest.

## Delegate

A delegate is a pi session of its own that you start: a worktree, a new tab
in the Herdr app, a named terminal. Invoking `/skill:coordinator` is the
user's request for these tabs and worktrees. Subagents, when a subagent
tool is loaded, run inside this session for reading, research and review;
without one, do that reading yourself.

- Ask the user only what changes the whole brief; a later choice becomes a
  stop point in the brief. When they asked for the item, starting needs no
  further yes; the reply names the tab and the brief's goal.
- Start every delegate with `scripts/delegate_start.py`, as start.md says.
  Start several in one bash call, chained with `&&`: each start waits until
  its delegate runs, refuses a model pi does not list, and closes a delegate
  that fails in its first seconds, so no `hc get` check is needed after it.
- **Model**: pass `--model` and `--thinking` only when the user asked for
  them, or suggested them for this kind of work. Otherwise pass neither, and
  the delegate runs the config's `delegate_pi_args` or pi's defaults, which
  are known to work.
- One worktree per delegate, one delegate per checkout. Two that would touch
  the same files run in sequence. A domain outside Git runs its delegates in
  its own folder.
- Name the tab and the agent after the task, and write the **brief** from
  brief.md: goal, decisions in the user's words, boundary, stop points, how
  to report. Several delegates splitting one job share one instructions
  file, and each brief names only its own share.
- Put the **handle** `delegate_start.py` prints in the item in Open. Write a
  PR's number in the item when the PR opens, so the watcher follows it.
- At most `max_working_delegates` (default 3) of yours work at once;
  `delegate_cap.py` enforces it at each start and message. Queue the rest in
  Open.

A permission prompt or a folder trust screen is the user's to answer in
that tab, so name the tab. When a delegate's task is done, verify it and
clean up as fleet.md's "Finish a task" says.

**A batch job outside Git**, such as a read-only scan of a folder: list the
inputs once, split them into batches, write the shared instructions and one
brief per batch, start all the delegates in one call, and wait for the
watcher. When all have settled, check once that the reports cover every
input and that the originals are unchanged, then end the delegates in one
call.

## Notes

The notes file holds what governs every turn: Boundary, References,
Standing yes, and Open, the items in flight. The second file holds Later,
the parked items, and Done, the finished ones. A product, design or
architecture decision goes in the project's own record, and the item links
it. Plans, specs and reports go wherever the user keeps documents, linked
from References or from the item. notes.md says where each kind of text
goes.

The trim check and the watcher find three forms, so write them exactly:

- The user's words as a quote after their date, as in `(03-14: "Drop it")`.
  Each Standing yes entry is in the user's words, with its date.
- Each open ask as a sentence that starts `Ask:`, followed by its options
  and your recommendation.
- A step due on a date as `due: YYYY-MM-DD` in its item. The watcher prints
  a `due` line on that date.

When an item's state changes, replace its text instead of adding a dated
note under it. Update the notes in the turn a state changes: they are what
survives compaction and a restart. When Git tracks `<notes_dir>`, commit
the files you changed by name, with `git commit --only <path>...`, so other
sessions' staged work stays out.

## Compound

You are the one session that sees friction repeat: the same question twice,
a brief that failed, a tool problem hit again.

Friction with the coordinator, meta-coordinator or fleet-sweep skills or
their scripts goes in the coordinator improvements file from its first
sighting, as notes.md's "The coordinator improvements file" says. Every
domain's coordinator adds to that one file, so a second sighting counts
wherever it happens. The finding at the second sighting is a proposal:
build nothing until the user says yes.

For other friction, note the first occurrence in Later, or in Open while
the notes are in one piece. On the second, propose the skill, rule or
script to the user when it is in the domain; otherwise add it to the notes
of the domain that owns it, marked "from <domain>".

## When the user is away

Delegates run to their stop points, and you work through the open items
that need no answer. Keep one report ready for their return, in the Start
shape.
