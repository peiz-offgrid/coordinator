"""Read pi session files: when the model last responded, its last reply, and compactions.

pi keeps each session as JSON lines in
<session dir>/--<cwd slug>--/<timestamp>_<session id>.jsonl. The session dir is
PI_CODING_AGENT_SESSION_DIR when set, else <agent dir>/sessions, where the agent
dir is PI_CODING_AGENT_DIR or ~/.pi/agent.
"""

from __future__ import annotations

import datetime as dt
import functools
import glob
import json
import os
import subprocess
from pathlib import Path

HOME = Path.home()
TRANSCRIPT_TAIL_BYTES = (2_000_000, 12_000_000)
# An assistant message that ended with one of these is a failed attempt, not a response.
FAILED_STOPS = ("error", "aborted")


def agent_dir() -> Path:
    return Path(os.environ.get("PI_CODING_AGENT_DIR") or HOME / ".pi" / "agent").expanduser()


def sessions_dir() -> Path:
    return Path(os.environ.get("PI_CODING_AGENT_SESSION_DIR") or agent_dir() / "sessions").expanduser()


def parse_time(stamp: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None


@functools.lru_cache(maxsize=1)
def pi_version() -> str:
    try:
        return subprocess.run(["pi", "--version"], capture_output=True, text=True, timeout=20).stdout.strip() or "?"
    except (OSError, subprocess.TimeoutExpired):
        return "?"


def pi_models() -> set[str]:
    """The models `pi --list-models` shows, as provider/id, or an empty set when it fails or prints no table."""
    try:
        out = subprocess.run(["pi", "--list-models"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return set()
    rows = [line.split() for line in out.splitlines()]
    if not rows or rows[0][:2] != ["provider", "model"]:
        return set()
    return {f"{row[0]}/{row[1]}" for row in rows[1:] if len(row) >= 2}


def unknown_model(model: str, known: set[str]) -> str | None:
    """Why pi would not run this --model, or None when it is listed or nothing is known. A model is listed as
    provider/id or as a bare id; a :thinking suffix is ignored."""
    if not known:
        return None
    name = model.rsplit(":", 1)[0] if ":" in model.split("/")[-1] else model
    if name in known or any(m.split("/", 1)[1] == name for m in known):
        return None
    provider = name.split("/", 1)[0] if "/" in name else ""
    same = sorted(m for m in known if m.startswith(provider + "/")) if provider else []
    listed = ", ".join(same) if same else ", ".join(sorted(known))
    return f"pi lists no model {name}. Pass one `pi --list-models` shows: {listed}"


def session_file(session_id: str) -> str | None:
    """The newest session file for this id, in any folder's session directory."""
    if not session_id or any(c in session_id for c in "/*?[]"):
        return None
    paths = glob.glob(str(sessions_dir() / "*" / f"*_{session_id}.jsonl"))
    return max(paths, key=os.path.getmtime) if paths else None


def transcript_of(session_id: str) -> str | None:
    return session_file(session_id)


def lines_from_the_end(path: str):
    """The file's last lines, then a longer tail for a caller that found no match: (lines, holds the whole file)."""
    size = os.path.getsize(path)
    for tail in TRANSCRIPT_TAIL_BYTES:
        with open(path, "rb") as handle:
            handle.seek(max(0, size - tail))
            lines = handle.read().decode("utf-8", "replace").splitlines()
        yield lines, size <= tail
        if size <= tail:
            return


def assistant_message(line: str) -> tuple[dict, dict] | None:
    """(entry, message) for a line holding a completed assistant message, else None."""
    if '"assistant"' not in line:
        return None
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:
        return None
    message = (entry.get("message") or {}) if entry.get("type") == "message" else {}
    if message.get("role") != "assistant" or not entry.get("timestamp"):
        return None
    if message.get("stopReason") in FAILED_STOPS:
        return None
    return entry, message


def last_response(session_id: str, now: dt.datetime | None = None) -> dt.datetime | None:
    """When the model last responded in this session, read from the end of its session file.

    A compaction writes no model response, so it does not move this time. A failed or aborted attempt is not a
    response either.
    """
    path = session_file(session_id)
    if not path:
        return None
    for lines, _ in lines_from_the_end(path):
        for line in reversed(lines):
            found = assistant_message(line)
            if not found:
                continue
            when = parse_time(found[0]["timestamp"])
            if now is None or when <= now:
                return when
    return None


def transcript_marks(session_id: str) -> tuple[str | None, str | None]:
    """The times of the session's last assistant message and of a compaction after it, if there is one."""
    path = session_file(session_id)
    if not path:
        return None, None
    for lines, holds_whole_file in lines_from_the_end(path):
        compacted = None
        for line in reversed(lines):
            if '"compaction"' in line and compacted is None:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    entry = {}
                if entry.get("type") == "compaction":
                    compacted = entry.get("timestamp")
                    continue
            found = assistant_message(line)
            if found:
                return found[0]["timestamp"], compacted
        if holds_whole_file:
            return None, compacted
    return None, None


def message_text(message: dict) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(block.get("text") or "" for block in content or [] if block.get("type") == "text")


def last_reply(session_id: str) -> str:
    """The text of the session's last assistant message that holds text, or ""."""
    path = session_file(session_id)
    if not path:
        return ""
    for lines, _ in lines_from_the_end(path):
        for line in reversed(lines):
            found = assistant_message(line)
            if found and message_text(found[1]).strip():
                return message_text(found[1]).strip()
    return ""
