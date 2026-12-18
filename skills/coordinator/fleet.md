# Fleet

Starting, watching and recovering delegates. The fleet runs in the Herdr
app, whose terminals herdr-core keeps alive. `hc` is herdr-core's CLI. The
scripts wrap it: read `hc --skill`, its manual, only when a script fails or
you need a command no script runs. A session in the app has `HC_TERMINAL_ID`, its
terminal address, such as `t7`. Every `hc` command takes an address or a
terminal's name. A delegate is **settled** when `hc ls` shows its status as
`idle`, `done`, `blocked` or `error`.

The scripts find a coordinator by two labels on its terminal, set once at
Start by `<scripts>/coordinator_start.py <domain>`, which runs `coordinator_restart.py claim`: `fleet.role=coordinator`
and `fleet.domain=<domain>`.
They find its delegates by the `fleet.domain` label that `delegate_start.py`
sets, or by a session id in the notes' Open or Later section.
`delegate_start.py` also sets `fleet.task`, `fleet.model` and
`fleet.effort` when it has them, `fleet.brief`, the brief's absolute
path, `fleet.agent=pi`, and `fleet.session`, the pi session id it started
the delegate with. The coordinator-watch pi extension keeps a `pi.session`
label on every pi terminal current, which wins over `fleet.session` after a
`/new`. The watcher and `delegate_end.py` read the `REPORT.md` beside that
brief first.

`<scripts>` below is this skill's `scripts/` folder.

## Cap check

`<scripts>/delegate_cap.py` lists your working delegates and ends with
ALLOWED or REFUSED. `delegate_start.py` runs it for you. Message a
delegate only with `delegate_cap.py --to <name> --send "<text>"`, which
sends when the check allows it, and never with a bare `hc send`. Exit 1
means refused and nothing was sent: queue the start or the message in
Open. A refusal at your own limit lasts until one of your delegates
settles. A refusal at the global limit, or behind other coordinators in
line, lasts until your watcher prints `slot free`. Do not run the check
again before then: never poll it, loop on it, sleep and retry, or schedule
a recheck. `<scripts>/slot_queue.py` prints the line. When
`fleet_status.py` says you wait, plan the work that needs no new delegate,
and do not run the cap check until `slot free`. The holders line is for
reading. Only the user or the meta-coordinator reorders the line or asks
another domain to stop a delegate. After an allowed step, run the check for the next queued
step at once. When you drop the last queued step, run `<scripts>/slot_queue.py --leave`. Exit 2 means the check could
not run, or with `--send` that the message was allowed and `hc send` did
not deliver it: the output says NOT SENT and why. Fix what it prints, such
as a notes file with no `## Open` section, and run it again. When the
delegate's terminal is blocked on a dialog, the dialog is the user's: name
the tab and do not send again.
