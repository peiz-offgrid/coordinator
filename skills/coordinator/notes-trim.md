# Notes: what --resume prints, size limits, trimming

`<scripts>` below is this skill's `scripts/` folder.

## What `--resume` prints

`<scripts>/fleet_status.py --resume <domain>` is how a coordinator loads its notes at
a start, after compaction and after a restart. A notes file within its
limit, 20 KB, keeps that output under 30,000 characters, the size at which
a tool result can lose its middle. A long status table, or Later items that
hold an `Ask:`, can still push it over. Its first line is then a `WARNING`
that names the notes file: read that file in parts. Each part of the output
says what it is.

A notes file in one piece still holds Later and Done. For it, `--resume`
prints Boundary, Standing yes and Open. Over its limit, it prints only each
section's size: read Boundary and Standing yes yourself, and search Open for
each delegate and ask you handle. Split it into two files as the trim steps
below say.

## Size limits and the rule lines

The notes are in two files once the notes file has no `## Done` section
and the second file exists. A file in one piece keeps its older limits.

| Part | Two files | One piece |
|---|---|---|
| What you read at each start | The whole notes file, 20 KB | Everything outside Done, 40 KB |
| Done | 100 KB | 20 KB |

`notes_limit_kb` and `done_limit_kb` in the config change these limits.
`<scripts>/backlog_check.py <domain>` prints each section's size.

The fleet watcher prints a `rule ·` line for each of these, with its
command:

- Done is over its limit: run `<scripts>/backlog_check.py <domain> --cut-done`.
  It deletes the oldest lines of Done until Done is at most half its limit.
  When Git tracks the file, it deletes only lines the last commit holds, so
  Git keeps them. Otherwise it first saves them to `<notes_dir>/trims/`.
- The notes file is over its limit: take the trim steps below.
- `--resume` hides older Later items, at most once every 7 days: bring the
  user those items as one question, keep or drop each. Delete the dropped
  ones, and give each kept one a short first line that names what wakes it.
- A file under the older name is a separate file: see "The older name".

## Trim the notes

1. Save the text as it is now. When Git tracks the notes, commit both files
   if they have changes, and keep the hash of the last commit. Otherwise
   copy each file to `<notes_dir>/trims/`, with the date in its name.
2. When the notes file is in one piece, split it. Create the second file
   with two sections, `## Later` and then `## Done`. Move the text of the
   notes file's Done section under the second file's `## Done`, and delete
   that section from the notes file. Add a References line that links the
   second file.
3. Sort Open. Take each finished item out, leaving one line for it in Done.
   Move each item with nothing in flight to Later, with a first line that
   names what wakes it. Move each product, design or architecture decision
   to the project's record, leaving one line and the link in its item. Cut
   each item that stays to its state now. Keep the user's words where they
   are the decision, each `Ask:` sentence, each dated step and each handle.
   Move what is still open in any other section into Open or Later, and
   delete that section.
4. When Done is over its limit, run
   `<scripts>/backlog_check.py <domain> --cut-done`. Outside Git, it prints
   the path of the copy it saved.
5. Keep a ledger file beside your work as you cut. List each item you
   dropped with the reason, and each quote of the user's with where it
   went. Words of theirs that govern later work go to Standing yes or the
   project's record. Words about one open item stay in that item. Words
   about finished work are dropped and listed.
6. Write `Trimmed <date>. Earlier text: <commit hash or saved copies>.` as
   the line under the notes file's title.
7. Run `<scripts>/backlog_check.py <domain> --since <hash> --ledger <file>`,
   or `--before <saved notes file> --before <saved second file>` in place of
   `--since <hash>`. Handle each line it prints:
   - The ledger clears a `LOST` line for the user's words when it quotes
     exactly those words with the reason they are dropped, and one for a
     sentence that held an open ask when it repeats the sentence with the
     reason, such as that the user answered.
   - A Standing yes entry ends only on the user's words. Standing yes also
     holds limits, and a limit dropped by mistake lets you act without
     asking. The ledger clears the entry when its line repeats the entry and
     quotes the user's dated words that end it, as in
     `- Merge on green CI (03-02: "Yes"). Ended: (04-01: "Ask me again")`.
   - Put back every other `LOST` line as it was: a Standing yes entry, a
     live delegate's session and an open PR.
   - Put back what each `CHECK` line names unless it is finished or
     answered.
   - A `CHECK` line for a local path that no longer exists: correct the path
     when the file moved. When it was deleted on purpose, reword the mention
     so it no longer starts with `~/` or a folder at the root, such as "the
     removed worktree `search-query`".
8. Have one subagent that did not write the trim read the ledger against
   the earlier text, and put back what it shows was dropped in error.

The trim is done when the check prints no `LOST` line and no `OVER` line,
the reviewer's findings are handled, and both files are committed in one
`git commit --only`, or saved. When `OVER` still prints and only live items
are left, cut each item to its state now, and leave the detail to the PR,
brief, report or record it links. If the line remains, tell the user the
size.

## Notes too large to read

A delegate trims notes whose part read at each start is over 150 KB, about
37,000 tokens, because reading them would fill your context. The config's
`trim_by_delegate_over_kb` changes this size. Start one delegate for the
trim, with these steps as its brief and the two files as its boundary. It
reads the notes section by section and checks what is live against
`fleet_status.py`, the open PRs and `hc ls`. Then it sends you one list of
"is this still open?" questions. It writes the trimmed text to new files and
leaves the notes themselves to you.

Keep working meanwhile, and replace an item's text instead of adding a
note. Before its result lands, the delegate reads what you changed since
step 1, with `git diff <hash> -- <notes file> <second file>` or `diff`
against the saved copies, and carries each change into its text. You
approve the result and copy it over the notes. Then restart as
[restart.md](restart.md) says, so the old text leaves your context.

## The older name

To move a domain to the new name, run
`git mv <domain>-backlog.md <domain>-notes.md` in `<notes_dir>`, or `mv`
outside Git. A session that started before the rename may still write to
the old name. A symbolic link at the old name, committed with the rename,
sends most of those writes to the notes file. Commit the notes by the new
name.

A tool that writes a temporary file and renames it over the old name, such
as `perl -pi`, replaces the link with a separate file. Its edit is then only
in that file. `--resume` and the watcher then name that stray file. Move what
it holds that the notes file lacks into the notes file, then delete it.
