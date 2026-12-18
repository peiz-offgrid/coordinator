"""Screen text pi shows, for the tests of waiting screens and the prompt box."""

PI_TRUST_SCREEN = (
    "\n  Trust project folder?\n  /home/user/work/repo\n\n"
    "  This allows pi to load .pi settings and resources, install missing project packages, and execute project\n"
    "  extensions.\n\n  → Trust\n    Trust once\n    Don't trust\n"
)
RULE = "─" * 80
PI_WORKING_SCREEN = (
    " Read /home/user/work/repo/.scratch/BRIEF.md and do what it says.\n\n ⠋ Working...\n\n"
    f"{RULE}\n\n{RULE}\ncontext 1.8%/500k • anthropic/claude-sonnet-5-5 • thinking: high\n"
)


def pi_screen(draft: str = "", above: str = " Done.\n") -> str:
    """A pi screen at rest, with draft in its prompt box."""
    return f"{above}\n{RULE}\n{draft}\n{RULE}\ncontext 3.0%/500k • anthropic/claude-sonnet-5-5 • thinking: high\n"
