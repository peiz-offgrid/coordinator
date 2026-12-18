# Watch

`<scripts>` below is this skill's `scripts/` folder.


- One watcher for the whole fleet. Arm it with the `coordinator_watch` tool,
  which the coordinator-watch pi extension adds: action `arm`, domain
  `<domain>`. Never start `fleet_watch.py` from bash: its exit could not
  wake you, so it refuses to start. The extension runs
  `<scripts>/fleet_watch.py --domain <domain>` beside your session, and each
  time it exits with lines for you, they arrive as a follow-up message that
  starts your next turn. Lines that arrive while you are in a turn wait
  until it ends; the extension then drops each `settled` line the delegate
  no longer matches, such as one for a delegate you ended and started
  again, and sends the rest headed "While you were busy". Skip any of those
  your last turn already handled. It then arms the watcher again itself. `status`
  says whether it runs, and `disarm` stops it. A session resumed or reloaded
  while armed is armed again. By default it names only your domain.

  On each poll it finds your delegates, as the cap check does, and the open
  PRs from your GitHub account that your notes name, as
  `fleet_status.py` does. A delegate you start is watched within 5 seconds
  and a PR you write in the notes within 90, with no re-arm. To leave a
  delegate or PR out on purpose, such as a noisy PR, use the list form
  instead. Name each delegate and PR to watch in the tool's `agents` and
  `prs` lists, as `<name>` and `<repo path>#<number>`, and leave out
  `domain`. To change a list-form watcher's list, stop it, then arm it
  again. A new watcher also stops any other on the same state file, but
  that one's exit then wakes you with `stopped`.

  A watcher armed with a list before `--domain` existed stops with
  `old state`, which says how to switch. A delegate or PR listed beside
  `--domain` is watched in that run. From the next run, `--domain` alone
  watches only what the domain finds: its delegates and the PRs its notes
  name. A listed delegate outside the domain, or a listed PR the notes do
  not name, then leaves the watch with no line, so write each listed PR in
  the notes first.

  It polls herdr-core every 5 seconds and GitHub every 90, and exits once
  something needs you, printing one line per event. Its `--help` lists the
  lines. Urgent events wake you within 15 seconds of being seen: a new ask,
  a delegate that finished a turn (`settled … idle|done`), a blocked,
  errored or gone delegate, an `unknown` one whose terminal has reported no
  status for 5 minutes, or 15 while it starts (no turn yet, its agent
  running), a merged or closed PR, failed checks, a merge conflict,
  requested changes, a `--pr` that GitHub cannot find, and `main red`. A
  `checks success` line needs a finished check on the PR's own code:
  `pull_request_target` runs alone, which are all a PR has right after a
  push or while it conflicts with its base, leave its checks pending. Other events wait until 10
  minutes after the last wake-up. A `review` line prints only once GitHub
  reports the new review decision on two polls in a row, about 90 seconds
  after the first, so a one-poll blip prints nothing.

  Handle every line. The extension has already armed it again unless its
  message says nothing is watching: then arm it again once the cause is
  handled. A line that
  starts `rule ·` is a standing rule with its command: follow it.
  notes-trim.md says what each rule about the notes asks. When one says these
  skills are behind their upstream, tell the user in your next reply, with
  the commands it gives, and leave the pull to them.
  Ignore `alive` and `stopped`. `no fleet` says hc is not on PATH, so no
  delegate is watched, only pull requests and the notes. `owner gone`
  means it lost sight of your terminal: arm it again. After `parent gone`
  or `blind`, which mean it lost sight of your pi process, herdr-core, your
  notes or GitHub, the extension arms it again after a minute; tell the
  user when `blind` repeats. `blind` for
  GitHub means GitHub was reachable but a query kept failing: for 15 minutes
  for an auth, bad query or missing repo error, and for 60 minutes for an
  HTTP 5xx, rate limit or `gh` timeout error. The watcher waits out a
  network loss without printing anything, however long it lasts.
  `no agent <name>` means no live agent has that name: correct the name, or
  drop a delegate that is gone, then arm it again. `no notes <domain>`
  means `--domain` found no notes file with an Open section: fix the domain
  or the notes file. Its state file, `<state_dir>/watch/<domain>.json`, holds the
  last snapshot, so anything that changed while it was not running fires on
  re-arm. One started from bash cannot wake you, so it refuses to start and
  messages your terminal. Wait with this watcher alone, with no `hc wait`
  per delegate, `sleep` loop or scheduled check-in.
