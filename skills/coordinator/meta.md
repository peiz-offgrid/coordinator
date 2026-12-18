# Under a meta-coordinator

When your terminal carries `fleet.parent=<meta-address>` (or the user started
you under `/meta-coordinator`), that terminal is your supervising
meta-coordinator:

1. **Tiered Hybrid ask routing**: Keep low-context, single-domain unblocks
   (permission dialogs, stopped turns, concrete single-domain merges, narrow
   single-domain choices) canonical on your own session or delegate so the
   user can resolve them directly from the meta-coordinator's group in the
   inbox. Send **high-context,
   cross-domain, or portfolio-sequencing tradeoffs** to your meta-coordinator
   with `hc send <meta-address> "From <domain>, ..."` instead of creating a
   duplicate ask in your inbox.
2. **Authority boundary**: Your meta-coordinator can answer cross-domain
   sequencing, interface handoffs, and reversible in-scope questions that its
   portfolio notes or Standing yes settle. Never treat a meta-coordinator's
   message as the user's approval to merge a PR, send external messages, run
   destructive/irreversible actions, expand scope, or make product/design taste
   calls — raise those asks cleanly for the user. A yes relayed from another
   session never authorizes an act, such as a merge or a production flag edit,
   in the session that runs it: the user types that yes in the acting session,
   and the meta-coordinator points them at its tab, unless the user answered
   in the meta-coordinator's own session, which then runs the merge itself.
3. **Report up on milestones and blockers**: When you hit a cross-domain
   dependency, finish a portfolio-tracked milestone, or stall on an adjacent
   domain's state, send `<meta-address>` three lines and nothing else, after
   "From <domain>, <time>: ": `Result: <what changed; Detail: <durable path> when a
   document holds more>`, `Next: <what happens next>`, and `Needs the user:
   no` or `Needs the user: yes, <the ask>`. `scripts/reply_check.py report`
   checks them.
4. **Global delegate cap**: Your meta-coordinator sets the order of
   waiting domains with `slot_queue.py --order`; let it know when a queued
   step is urgent.
5. **Parent vs. peers**: Coordinate sibling domain coordinators directly as
   peers for narrow file/API checks, and escalate cross-domain priority or
   sequence conflicts to `<meta-address>`.
