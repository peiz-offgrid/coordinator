# Restart

The user restarts a coordinator to load a changed skill or extension with
`/reload`, then `/new`, then `/skill:coordinator <domain>`. To load a new pi
version as well, the session exits and a new one starts in the same
terminal. Either way this session's conversation is gone, so the notes are
all that carries over.

`scripts/coordinator_restart.py` does the second kind, and starts or stops
a coordinator: `ask` sends these steps, and `restart <domain>` types `/quit`
into the session that replied ready and starts a new one. Its `--help` has
the rest.

## Before the restart

When the user, another coordinator or that command asks for a restart, take
these steps, then reply with the line the ask names, "ready for /new" or
"ready for restart". `coordinator_restart.py` reads that reply from your pi
session file, so end your reply with it.

1. Close each open ask whose answer the notes already record, citing that
   line.
2. Bring the notes file's Open section up to date in place: each open item's
   state, each delegate's handle, and each open ask as an `Ask:` sentence
   with its options. Add no section for the handoff. Commit the notes when
   Git tracks them.
3. Disarm the fleet watcher with the `coordinator_watch` tool, and stop each
   scheduled check-in, background task and subagent. A watcher-check line
   that arrives after you reply ready needs no action.

## After the restart

The new session runs Start, as SKILL.md says. Its report raises each open
ask again.
