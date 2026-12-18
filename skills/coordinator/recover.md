# Unblock, recover or end a delegate

`<scripts>` below is this skill's `scripts/` folder.

## Unblock and recover

- A question you may answer:
  `delegate_cap.py --to <name> --send "<answer>"`. The send waits for a
  draft the user is typing there, and refuses a blocked terminal.
- Gone, missing from `hc ls` after a crash or a closed tab, and not one you
  closed yourself: start the same session again with
  `<scripts>/delegate_start.py <name> --task "<task>" --cwd <worktree> --resume <session id> [--model <model>] [--thinking <level>]`,
  taking each value from the handle in its item. Pass `--thinking` when the handle
  names one, and `--model` when it names one, so a session that stopped before
  its first turn still keeps its model. Then send "Continue from your
  brief." with `delegate_cap.py --to <name> --send`. After two failed
  starts, stop and bring the user the terminal text.
- Drifting: handle it as settled.md's "Finish a task" says. When it is mid-change, stop its
  turn first with `hc interrupt <name>`.
- To stop a process another session started, such as a runaway build, ask
  that session's coordinator. When it cannot wait, list the group with
  `ps -g <pgid>`, then give the user `kill -TERM -<pgid>` to run.

## End a quiet delegate

A delegate whose task is unfinished and that has given no response for a
day is ended, and resumed when a review, an answer or a check result
arrives for it. An idle session holds about half a gigabyte of memory, and
its prompt cache expires long before a day passes.

`<scripts>/delegate_end.py --list-idle` lists yours, each with the command
that ends it. Run it at Start and when the watcher prints its `rule ·` line
about quiet delegates. Ending stops the session and removes its terminal and
tab. The worktree, branch, item in Open, pi session file and inbox items stay,
and `fleet_status.py` lists the delegate as ended. The command refuses a
delegate whose inbox holds questions, tasks or open findings, or whose
`REPORT.md` lists entries under "Findings", and lists each. It also
refuses a `REPORT.md` that cannot be read, and a delegate without
`fleet.brief` that shares its folder when no report of its own is found.
Relay each to
the user, leave a note for the owner of a finding outside your domain, or
close the ones the notes already settle, then pass `--relayed`. Write
"ended <date>" in its item. A domain in the config's `keep_running` list never has its
delegates ended.

`delegate_end.py --resume <name>` starts the same session in a new terminal
and tab with the same name and label. The watcher prints that command beside
an event for an ended delegate's PR. Then send the delegate what arrived
with `delegate_cap.py --to <name> --send "<text>"`. Its terminal address
is new: update the handle in its item.
