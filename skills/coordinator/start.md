# Start a delegate

`<scripts>` is this skill's `scripts/` folder. `delegate_start.py` runs the
cap check in [fleet.md](fleet.md) and sets the labels it describes.

1. Worktree, in the user's worktree folder. Without a convention of theirs,
   use `<parent>/worktrees/<repo>/<name>`, where `<parent>` is the folder
   that holds the repo; fleet-sweep looks there for leftover processes:
   `git -C <repo> worktree add <parent>/worktrees/<repo>/<name> -b <branch> <base>`.
   Then install the repo's dependencies in the worktree, the way the repo's
   own docs or lockfile say, so its checks run there: formatter and linter
   plugins resolve from the worktree's own folder, not the main checkout's.
   For a pnpm repo that is `pnpm install --frozen-lockfile --offline`,
   which hardlinks from the pnpm store and costs little disk.
   A domain with no repo skips this; the delegate's folder is the domain's.
   `delegate_start.py` refuses a `--cwd` inside a repo's main checkout, the
   working tree the repo was cloned into, and prints the worktree command. A
   domain that works in a shared main checkout on purpose, such as a dotfiles
   repo or a notes folder inside one, passes `--in-main-checkout`. A linked
   worktree and a folder outside Git need neither.
2. Brief: write it from brief.md into the worktree's `.scratch/BRIEF.md`.
3. Start it:
   `<scripts>/delegate_start.py <name> --task "<task>" --cwd <worktree> --brief <brief path> [--model <provider/model>] [--thinking <off|minimal|low|medium|high|xhigh|max>]`.
   It runs the cap check, starts pi in a new terminal named `<name>` with
   `--session-id <id>` and the brief as its first message, and opens the tab
   "<domain> [<task>]". The terminal is your child, so the app lists the
   delegate under you, and it keeps running when your session ends. What it
   adds to the brief is in brief.md. Choose the model and thinking level for
   each task in this order. Use the ones the user asked for. Otherwise use
   the ones the user suggested for that kind of work. When the user named
   neither, pick from the brief: the cheapest model that will do this task
   well, from those `pi --list-models` shows. A brief that settles what to
   build and how to check it needs less than one that leaves design,
   ambiguous requirements or a hard diagnosis to the delegate. Without
   `--model` the delegate runs pi's default model, and without `--thinking`
   pi's default thinking level. Say in one line why you chose the model, in
   the reply that names the tab. Every delegate also gets the config's
   `delegate_pi_args`, such as `["--thinking", "medium"]`, and the
   environment variables in the config's `delegate_env`.
4. Write the handle the script prints in the task's item in Open. It holds
   the name, terminal address, tab label, worktree, branch, session id and
   model.
5. Confirm it started: `hc get <name>` shows `working`. When it does not
   within a minute, read the terminal with `hc read <name>`. A dialog is the
   user's: name the tab. Start the next delegate only after this one shows
   `working`, so the next cap check counts it. When a new delegate stops on
   pi's "Trust project folder?" screen, which pi shows for a folder with
   project resources such as `.pi/extensions` and no saved decision,
   `delegate_start.py` types nothing, prints the tab and the screen, and
   exits 3. It still prints the handle: write it in Open, and tell the
   user which tab waits on them.
