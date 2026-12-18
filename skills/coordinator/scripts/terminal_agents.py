"""What a herdr-core terminal is as a fleet agent: the agent record the coordinator scripts read, which pi session
it runs, and how long it has been quiet."""

from __future__ import annotations

import datetime as dt
import os

from background_tasks import only_waiting, still_running
from fleet_sessions import session_of
from pi_sessions import last_response
from terminal_fields import label_count, session_in_arguments, status_since

AGENT_PROGRAM = "pi"
PI = "pi"
AGENT_COMMANDS = (PI,)
AGENT_NAMES = {PI: "pi"}
# The pi session a terminal runs now. The coordinator-watch pi extension sets it at each session start, so it
# follows /new, /resume and /fork. delegate_start.py sets fleet.session to the id it starts a delegate with.
PI_SESSION_LABEL = "pi.session"


def as_agent(terminal: dict) -> dict:
    """One agent, from a terminal as `hc get` prints it."""
    labels = terminal.get("labels") or {}
    foreground = terminal.get("foreground") or {}
    status = terminal.get("status") or {}
    has_own_tab = bool(labels.get("herdr.tab"))
    return dict(
        address=terminal["address"],
        name=terminal.get("name"),
        status=status.get("state"),
        status_since=status_since(terminal),
        still_running=still_running(terminal),
        only_waiting=only_waiting(terminal),
        turn=terminal.get("turn"),
        cwd=foreground.get("cwd") or terminal.get("cwd") or "",
        parent=terminal.get("parent"),
        session=session_of_terminal(terminal),
        program=program_of(terminal),
        agent_in_foreground=agent_started_from_its_shell(terminal),
        role=labels.get("fleet.role"),
        domain=labels.get("fleet.domain"),
        fleet_parent=labels.get("fleet.parent"),
        inbox_title=labels.get("inbox.title"),
        task=labels.get("fleet.task"),
        brief=labels.get("fleet.brief"),
        model=labels.get("fleet.model"),
        effort=labels.get("fleet.effort"),
        runtime="herdr",
        tab_label=(labels.get("where") or "").split(" / ", 1)[-1] if has_own_tab else "",
        space=labels.get("herdr.space"),
        tab=labels.get("herdr.tab"),
        inbox_asks=label_count(labels, "inbox.needs-you"),
        inbox_findings=label_count(labels, "inbox.findings"),
        inbox_status=labels.get("inbox.status") or "",
    )


def session_of_terminal(terminal: dict) -> str:
    """The pi session the terminal's agent runs: the pi.session label the extension keeps current comes first, then
    the fleet.session label delegate_start.py set. pi hides its arguments from herdr-core, so they come last."""
    labels = terminal.get("labels") or {}
    foreground = terminal.get("foreground") or {}
    return (labels.get(PI_SESSION_LABEL) or labels.get("fleet.session") or labels.get("inbox.session")
            or session_in_arguments(foreground.get("argv") or []))


def runs_an_agent(listed_terminal: dict) -> bool:
    """A terminal as `hc ls` lists it: its foreground program is pi, or reports a status."""
    return listed_terminal.get("agent") == AGENT_PROGRAM or listed_terminal.get("status") is not None


SETTLED_STATUSES = ("idle", "done", "blocked", "error")


def quiet_since(agent: dict, now: dt.datetime) -> dt.datetime | None:
    """When the delegate last responded: from its pi session file, or when no file is found, when herdr-core last
    saw its status change while settled. None when unknown."""
    responded = last_response(session_of(agent), now)
    if responded is None and agent.get("status") in SETTLED_STATUSES:
        return agent.get("status_since")
    return responded


def foreground_command(terminal: dict) -> str:
    argv = (terminal.get("foreground") or {}).get("argv") or []
    return os.path.basename(argv[0]) if argv else ""


def program_of(terminal: dict) -> str:
    """The agent program: pi is the only one these scripts start."""
    return PI


def agent_started_from_its_shell(terminal: dict) -> bool:
    """`hc ls` lists such a terminal by its shell, with no status; `hc get` shows the agent in the foreground."""
    return foreground_command(terminal) in AGENT_COMMANDS
