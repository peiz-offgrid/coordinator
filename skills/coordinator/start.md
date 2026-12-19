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
2. Brief: for work several delegates share, or that a project's worker
   prompt already describes, pass `--brief-text "<its item, scope, what to
   report>"` with `--instructions <that file>` instead of writing a file:
   the script writes a short brief under `<notes_dir>/briefs/<name>/`.
   Otherwise write a full brief from brief.md into the worktree's
   `.scratch/BRIEF.md`.
3. Start it:
   `<scripts>/delegate_start.py <name> --task "<task>" --cwd <worktree> --brief <brief path> [--model <provider/model>] [--thinking <off|minimal|low|medium|high|xhigh|max>]`.
   It runs the cap check, starts pi in a new terminal named `<name>` with
   `--session-id <id>` and the brief as its first message, and opens the tab
   "<domain> [<task>]". The terminal is your child, so the app lists the
   delegate under you, and it keeps running when your session ends. What it
   adds to the brief is in brief.md. Pass `--model` and `--thinking` only
   for what the user asked for or suggested for this kind of work; without
   them the delegate runs the config's `delegate_pi_args`, such as
   `["--model", "openai-codex/gpt-6.2-sol", "--thinking", "low"]`, or else
   pi's defaults. A `--model` must be one `pi --list-models` shows: the
   script refuses any other before it starts anything. Every delegate also
   gets the environment variables in the config's `delegate_env`.
4. Write the handle the script prints in the task's item in Open. It holds
   the name, terminal address, tab label, worktree, branch, session id and
   model.
5. The script waits until the delegate runs. When pi fails in its first
   seconds, such as on a model its provider refuses, the script closes the
   terminal, records nothing, prints pi's error and exits 4: fix the cause
   and start it again. To start several, write a JSON list of
   `{"name", "task", "cwd", "brief"}` objects, with `brief_text` in place of
   `brief` for a short one (optionally `model`, `thinking`,
   `in_main_checkout`), or `{"instructions": "<shared file>", "delegates":
   [...]}`, and run `<scripts>/delegate_start.py --batch <file>`:
   they start in parallel, each cap check counts the ones before it, and
   one `next:` line ends the output. When a new delegate
   stops on pi's "Trust project folder?" screen, which pi shows for a folder
   with project resources such as `.pi/extensions` and no saved decision,
   `delegate_start.py` types nothing, prints the tab and the screen, and
   exits 3. It still prints the handle: write it in Open, and tell the
   user which tab waits on them.
