# A delegate settled or reported

`<scripts>` below is this skill's `scripts/` folder.

## Read what it did

- The fleet: `hc ls` lists every live terminal with its status, name and
  parent. `hc get <name>` adds one terminal's labels. With the inbox mod
  installed, `inbox.needs-you` is the count of items its inbox holds for the
  user, `inbox.findings` is the count of its open findings, and
  `inbox.status` is the inbox's one-line summary of the session:
  its top item when it holds one, otherwise what the session is doing. `fleet_status.py` joins your
  delegates to their pull requests and inbox items. Sweep at Start, after
  compaction or a restart, and when the watcher fires.
- A settled delegate: read its `REPORT.md` and its inbox labels first. A
  `report` line counts the entries under the report's "Questions for the
  user", "Issues filed" and "Findings" headings, as in
  `report <name> <path> · 2 questions, 1 issue, 3 findings`. A report
  without those headings gets no counts. A `settled` or `report` line that
  ends with `· <n> findings in its inbox` counts the open findings the
  delegate recorded in its own inbox. `fleet_status.py` lists them. A
  For a
  blocked one, read its terminal: `hc read --lines 120 <name>`. The text
  shows whether it is a permission dialog or a question.
- Account for every entry under the three headings of a settled delegate's
  `REPORT.md`. Handle each entry under "Questions for the user" as
  asks.md's "A delegate's question is an ask" says, and each entry under
  "Issues filed" as an `issue` line. For each entry under "Findings", and
  each finding a `settled` or `report` line counts in the delegate's inbox,
  record a finding in your own inbox when it is in the domain or blocks it
  (without the inbox or its tools, in your reply and in Later).
  Otherwise leave a note for its owner, as boundary.md says.
- Compare a settled delegate's diff with its brief's boundary. On drift,
  handle it as "Finish a task" below says.

## Finish a task

**Verify** finished work before bringing it to the user: the diff stays
inside the brief, the checks ran, shown by a log and its exit status, and no
stop point was crossed. On drift, ask the delegate to revert what lies
outside the brief and brief it again, then verify the revert yourself.
Then give the user the outcome and what waits on them, and leave the tab
open for their review. Accept the delegate's report and the evidence it names:
summarize them, and rerun a check or reread a source only for a gap or a
contradiction, such as a count that does not add up or a claim with no
evidence. Every count, cause and PR state in a reply comes from
a command run that turn, or is marked unverified. Before recommending a fix,
check that something uses the code it targets.

Have a subagent read each screenshot or other image and return a one-line
verdict. Read an image yourself only when the user sent it to this session
as their message. An image you read yourself stays in your context for the
rest of the session, and a few full-size captures can add more than a
million characters to it.

**Clean up** with the fleet-sweep skill, without asking, in the turn a
delegate's task finishes: the turn you merge its work, see it delivered
where the brief says the task ends, or hear the user dismiss or park it. A
push to a PR branch does not finish the task, since review fixes on that PR
stay with the delegate. A new task gets a new delegate, so that each
delegate finishes and the sweep can remove it.
