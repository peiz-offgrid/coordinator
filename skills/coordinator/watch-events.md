# Watcher lines about slots, dates, issues, pull requests and the default branch

`<scripts>` below is this skill's `scripts/` folder.

With `--domain`, `slot free · …` is an urgent event. It means a global
delegate slot is free and it is your turn: run the step you queued in
Open through `delegate_cap.py` within 5 minutes. A turn that runs out
unused moves you to the back of the line, and a second unused turn in a
row ends your wait. A watcher armed with a list never prints it.

With `--domain`, `due <date> · <text>` is one of the other events. It
means a list item in your notes' Open or Later section carries
`due: YYYY-MM-DD` and has reached its date. A list item starts with `-`,
`*`, `+` or a number followed by `.` or `)`. One checked off with `[x]`,
or under one, is skipped. It prints once for each date and item, so an
edit after the item's first 60 characters does not print it again.

With `--domain`, `issue <number> · <title> · <url>` is one of the other
events too. It means an open issue was created in a repo your domain owns,
and neither your notes nor an open item in your inbox names it. Your
domain owns the checkouts your Boundary names before its line that starts
"Adjacent", bold or not. An issue counts as named by its link, by
`<owner>/<repo>#<number>`, or, when your domain owns one repo, by a bare
`#<number>`. Each issue prints once, five minutes or more after it was
created. The watcher reads issues every 90 seconds and remembers
which it has seen in its state file, so a restart does not repeat them.
For each one, record the question "Fix #N now or later?" in your inbox
(without the inbox or its tools, as an `Ask:` in Open, as asks.md says), with the options "Fix now" and "Later", your recommendation and the
issue's link. Issues that arrive together share one question that names
them all. When a delegate is already fixing the issue, a line in that
delegate's item that names the issue is enough.

With `--domain`, `pr <owner>/<repo>#<n> opened by <login> · <title> · <url>`
is one of the other events too. It means someone else opened a pull request
in a repo your domain owns. Pull requests from the GitHub account `gh` is
signed in as are skipped. Config key `new_prs` set to `none` for the domain
(`domains.<domain>.new_prs`) stops these lines and the GitHub query for them;
`issue` lines stay. It follows the `issue` line's rules for what
counts as naming it, with a `/pull/<n>` link, and for when it prints. Tell
the user about the pull request in one line. If they want it followed, add
its number to your notes' Open section and arm the watcher with
`--pr <owner>/<repo>#<n>` too: the notes alone follow only the
signed-in account's pull requests.

With `--domain`,
`main red <owner>/<repo> <sha> <workflow> · <failed jobs> · <run url>` is
urgent. It means a GitHub Actions workflow's newest finished run on the
default branch of a repo your domain owns ended in failure, timed out or
did not start. Each failing run prints once, and a new failing run of a
workflow that is still red prints again. A cancelled or skipped run
changes nothing, and only push, schedule and `workflow_dispatch` runs
count. On this line, find the failing job's log with
`gh run view <run id from the URL> -R <owner>/<repo> --log-failed`,
then the commit or pull request that caused it. Send the fix to that pull
request's delegate when one is live, or else start a fix delegate. Tell
the user in your next reply.
`main green <owner>/<repo> <workflow> · <sha>` is one of the other events.
It means a workflow that printed `main red` passed again on the default
branch. Tell the user in your next reply.
