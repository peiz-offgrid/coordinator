# Notes

A domain's notes are two Markdown files in `<notes_dir>`:

- The notes file, `<domain>-notes.md`, is the entry point. It says what the
  domain owns, links the domain's longer documents, and holds the user's
  standing decisions and the items in flight. You read it whole at every
  start, so it stays small.
- The second file, `<domain>-later.md`, beside it, holds parked items and
  finished work. You search it and do not read it whole.

The scripts read these two names. They also read `<domain>-backlog.md`, the
older name of the notes file, when no file has the new name. Every other
document the notes link can live wherever the project keeps documents.

`<scripts>` below is this skill's `scripts/` folder.

## Where each kind of text goes

| Kind of text | Where it goes | When you read it |
|---|---|---|
| What the domain owns and borders | Notes file, `## Boundary` | Every start |
| Where the domain's longer documents are, including the second file | Notes file, `## References` | Every start |
| A decision of the user's for every later case: an approval, a limit or a refusal, in their words with its date | Notes file, `## Standing yes` | Every start |
| An item in flight | Notes file, `## Open` | Every start |
| A question for the user | The inbox item when there is one, and an `Ask:` sentence in the item in Open | The `Ask:` at every start |
| An idea not started, a problem seen once, work set aside until a date or an event | Second file, `## Later` | Its first line at every start, the rest when you search |
| What finished | Second file, `## Done`, for recent work. Git history for the rest | When you search |
| A product, design or architecture decision | The project's own record, such as an ADR folder, a spec or a docs page. A domain with none keeps one decisions file with its documents, linked from References | When an item or a brief links it |
| A plan, research, evidence or findings | A document where the domain keeps documents, linked from References or from the item | When the item needs it |
| One delegate's task and its result | `BRIEF.md` and `REPORT.md` in its worktree | When it settles |

The notes file holds only Boundary, References, Standing yes and Open, in
that order. The second file holds only Later and Done. Notes in one piece,
an older shape, keep Done at the end of the notes file. Keep coordinator
state in these files, where the scripts read it. A memory extension's
store is out of the scripts' reach.

## Open or Later

- An item is in Open while work on it is in flight: a delegate works on
  it, it is queued to start, the user owes an answer, or it waits on a
  named person, PR or check. Its text is its state now and what to do when
  the wait ends.
- An item is in Later when nothing is in flight. Its first line gives its
  title and what wakes it, such as a date, a merge or the user's yes,
  because that line is all a start shows.
- An `Ask:` and a delegate's handle are only ever in Open.
- A yes the user gave for one night or one plan goes in its item. Standing
  yes holds only what governs every later case.
- A References line says what the document is, where it is, and when to
  read it.

Text leaves the notes for a document of its own in three cases:

- Someone other than you must read it: a delegate, the user or a teammate.
- It outlives the item, as a decision does. The item keeps each decision
  its next step depends on, one line each, and links the record.
- It is a document, such as a plan or findings. An item still over about
  1.5 KB after its decisions have moved is usually one.

## An example

The notes file, `search-notes.md`:

```markdown
# search notes

Search in the storefront app: the query box, ranking and the results page.

## Boundary

Owns `~/src/app` and `~/src/search-index`.

Adjacent: `~/src/design-system`. A change there needs the user's yes.

## References

- Later and Done: `search-later.md`, beside this file. Search it. Do not read it whole.
- Decisions: `~/src/app/docs/adr/`. Read before changing ranking or the query API.
- Spec: `~/src/app/docs/search.md`. Read before writing a brief.

## Standing yes

- Merge a search PR once review is clean and CI is green (03-02: "Yes, merge those").
- The public query API changes only with a yes (03-09: "Ask me first").

## Open

- **One query per keystroke.** Touches `src/search/query.ts`. Decided: drop the
  debounce (03-14: "Drop it"); reasons in ADR 0012. Ask: keep the old endpoint
  for a release, or remove it now? I recommend keeping it, so older clients
  still work. PR #212.
  search-query | t24 | "search [query]" | ~/src/worktrees/app/search-query | search-query | a1b2c3d4 | anthropic/claude-sonnet-5-5 medium; started 03-14 10:02; brief ~/src/worktrees/app/search-query/.scratch/BRIEF.md
- **Typo tolerance.** Queued behind #212, which changes the same file.
- **Index rebuild, PR #198.** Waits on Sam's review. Then rerun the ranking check.
```

The second file, `search-later.md`:

```markdown
## Later

- **Synonyms from the support log.** Wakes on the user's yes (03-11: "maybe later").
- **Re-measure ranking.** Wakes when #198 merges. due: 2026-04-01

## Done

- 03-13: the results page shows the query time, #208 (4e1f9a2).
```

A new domain starts with both files: the notes file with its four sections,
and the second file with `## Later` and `## Done`, each empty.

## Writing an item

- Write the user's words as a quote after its date, as in
  `(03-14: "Drop it")`. Write each open ask as a sentence that starts
  `Ask:`, followed by its options and your recommendation. The trim check
  finds both by these forms, so a trim cannot drop them unnoticed.
- Write the handle `delegate_start.py` prints in the item, and keep it there
  until the task finishes. The cap check counts a working delegate as yours
  by its session id there when its terminal has no `fleet.domain` label.
- Write each PR's number in its item. The watcher follows the open PRs the
  notes name.
- Mark a step due on a date with `due: YYYY-MM-DD`, in Open or Later. The
  watcher prints a `due` line on that date. Take the marker out once the
  step is done, or change the date.
- When an item's state changes, replace its text. Each commit keeps the
  earlier text, so the notes do not repeat an item's history.
- When an item finishes, take it out of Open and add one line for it to
  Done: the date, what changed, its PR or commit, and any hash or parked path
  the sweep printed. First move any decision of the user's that governs
  later work to Standing yes or the project's record, so nobody asks them
  again.
- An item from another domain's coordinator is marked "from <domain>". It
  goes in Later, or in Open while the domain's notes are in one piece.
  Notes in one piece keep parked items in Open too, until a trim splits
  them.

When `<notes_dir>` is in a Git repo that does not ignore it, commit the
notes by file name, with `git commit --only <notes file> <second file>`,
so other sessions' staged work stays out.
