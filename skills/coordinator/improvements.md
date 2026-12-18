# Compound: friction that repeats

You are the one session that sees friction repeat: the same question twice,
a brief that failed, a tool problem hit again.

Friction with the coordinator, meta-coordinator or fleet-sweep skills or
their scripts goes in the coordinator improvements file from its first
sighting, as the section below says. Every
domain's coordinator adds to that one file, so a second sighting counts
wherever it happens. The finding at the second sighting is a proposal:
build nothing until the user says yes.

For other friction, note the first occurrence in Later, or in Open while
the notes are in one piece. On the second, propose the skill, rule or
script to the user when it is in the domain; otherwise add it to the notes
of the domain that owns it, marked "from <domain>".

## The coordinator improvements file

`<notes_dir>/coordinator-improvements.md` collects friction with the
coordinator, meta-coordinator and fleet-sweep skills and their scripts,
from every domain. Each coordinator and meta-coordinator writes there. The
config's `improvements_owner` names the domain whose coordinator brings
its items to the user. `sweep.py report` counts the items that wait for
a finding.

The first session to add an item creates the file with a title and two
sections, `## Open` and then `## Shipped`. Each item is a `###` heading
and five fields:

```markdown
### The watcher prints "settled <name> idle" right after a delegate starts
Kind: issue
State: open
Evidence:
- 2026-03-06 · search · `settled query-cache idle` 20 s after `delegate_start.py`, while `hc ls` showed it working.
- 2026-03-09 · billing · the same line within a minute of starting `refund-copy`.
Change: in `fleet_watch.py`, ignore idle for a delegate until its first working state.
How we will know: no `settled … idle` line within a minute of a start, in two weeks of watcher logs.
```

- `Kind:` `issue` when something failed, `opportunity` when something
  could work better.
- `Evidence:` one line per sighting, `- YYYY-MM-DD · <domain> · <what
  happened>`, naming the session, PR or log that shows it.
- `Change:` the change you propose, and `How we will know:` what shows
  that it worked, where to read it and for how long. Write both with the
  first sighting, so the finding is ready at the second.
- `State:` starts with one of these words. The sweep reads them.
  - `open`: collecting evidence.
  - `finding recorded <date>`: the user has it, in the inbox or in your reply.
  - `approved <date>` with the user's words: building. The item names
    the PR or handle.
  - `declined <date>` with the user's words. The item stays in Open, so
    a later sighting lands under it. It goes back to the user only when
    their words say when, such as "if it happens again".
  - `shipped <PR link>`: under `## Shipped`.
  - `reopened <date>, the fix did not hold (<PR link>)`: back in Open.

The loop:

1. Read the whole file before adding. When an item describes what you
   saw, in any wording, add an evidence line under it. Otherwise add an
   item to Open with `State: open`.
2. An item in Open at two or more sightings with `State: open` or
   `reopened` waits for a finding. The coordinator of the
   `improvements_owner` domain records it in its inbox as a finding, or, without the inbox or its tools, in its reply and in Later:
   the problem, the evidence, the change and how we will know. With no
   owner set, the session that adds the second sighting records it, and
   a coordinator whose sweep prints the count records the items still
   waiting. Read the item again first, and record it only while its
   State still starts `open` or `reopened`. Then set
   `State: finding recorded <date>`, in the same turn.
3. Build nothing until the user says yes. Their yes makes the change an
   item of the owner's, built like any other.
4. When its PR merges, move the item under `## Shipped` with
   `State: shipped <PR link>`.
5. A sighting of a shipped item moves it back to Open, with the new
   evidence line and `State: reopened <date>, the fix did not hold (<PR
   link>)`. It then waits for a finding at once.
