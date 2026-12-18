"""Read a pi terminal's screen: its prompt box and its project-trust screen. Also decide whether a reply ends with
the restart handoff phrase."""
from __future__ import annotations

import re

READY = "ready for restart"
QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
DISQUALIFYING_IN_CLAUSE = re.compile(
    r"(?:\b(?:not|never|yet|almost|nearly|hardly|barely|will|would|should|cannot|"
    r"before|until|unless|if|whether|when|once|"
    r"reply|replies|replied|replying|say|says|saying|said|print|prints|printed)"
    r"|\w+n't|\w+'ll)\b",
    re.IGNORECASE,
)
DISQUALIFYING_ADJACENT = re.compile(r"\b(?:no|with|line|phrase|string)\s*$", re.IGNORECASE)
# pi's footer under the prompt box is at most this many lines.
FOOTER_LINES = 4

# Only pi's startup project-trust screen, "Trust project folder?", shows these. It waits for the user before the
# session loads the folder's .pi resources.
TRUST_SCREEN_MARKERS = (
    "trust project folder?",
    "install missing project packages, and execute project extensions",
    "this allows pi to load .pi settings and resources",
)


def shows_trust_screen(screen: str) -> bool:
    """pi's "Trust project folder?" screen, which waits for the user before a session starts."""
    lowered = " ".join(screen.lower().split())
    return any(marker in lowered for marker in TRUST_SCREEN_MARKERS)


def trust_screen_message(address: str, tab: str | None) -> str:
    return (f"terminal {address} (tab {tab}) waits on pi's \"Trust project folder?\" screen. "
            "Nothing was typed: the user answers it in that tab, and the session starts after that")


def is_rule_line(line: str) -> bool:
    return line.strip().startswith("─" * 10)


def find_prompt_box(lines: list[str]) -> tuple[int, int] | None:
    """Line indices (top_rule, bottom_rule) of pi's prompt box: the last two rule lines, with only the footer under
    the second."""
    rules = [index for index, line in enumerate(lines) if is_rule_line(line)]
    if len(rules) < 2:
        return None
    top, bottom = rules[-2], rules[-1]
    footer = [line for line in lines[bottom + 1:] if line.strip()]
    if len(footer) > FOOTER_LINES:
        return None
    return top, bottom


def prompt_box_content(screen: str) -> str | None:
    """The text inside pi's rule-framed prompt box, or None when no prompt box is on screen."""
    lines = screen.rstrip("\n").splitlines()
    box = find_prompt_box(lines)
    if box is None:
        return None
    top, bottom = box
    content = [line.replace("\xa0", " ").strip() for line in lines[top + 1:bottom]]
    return "\n".join(line for line in content if line)


def ends_with_ready(reply: str) -> bool:
    normalized = reply.translate(QUOTE_MAP)
    # Paragraphs are separated by blank lines; a single line break inside one is a soft wrap.
    paragraphs = [" ".join(part.split()) for part in re.split(r"\n\s*\n", normalized) if part.strip()]
    if not paragraphs:
        return False
    last = paragraphs[-1].rstrip(" .!\"'`*_")
    if not last.lower().endswith(READY):
        return False
    raw_before = last[:-len(READY)]
    if raw_before and raw_before[-1].isalnum():
        return False
    clause = re.split(r"[.!?;]", raw_before)[-1]
    if DISQUALIFYING_IN_CLAUSE.search(clause):
        return False
    return not DISQUALIFYING_ADJACENT.search(clause.rstrip(" \"':,*_"))
