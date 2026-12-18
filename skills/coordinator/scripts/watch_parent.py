"""
Whether a watcher's exit can still wake the pi session that started it.

The coordinator-watch pi extension runs the watcher as a child of the pi
process, with COORDINATOR_WATCH_EXTENSION=1 and the session's id in
COORDINATOR_OWNER_SESSION, and turns each exit's lines into a message to the
session. A watcher started any other way, such as from a bash tool call with a
trailing &, has no one to wake.
"""

import os
import subprocess
import sys

COMMAND_TIMEOUT_SECONDS = 60
EXTENSION_ENV = "COORDINATOR_WATCH_EXTENSION"
OWNER_SESSION_ENV = "COORDINATOR_OWNER_SESSION"


def started_by_extension():
    return os.environ.get(EXTENSION_ENV) == "1"


def started_with_trailing_ampersand():
    """Started from a pi bash tool call and not by the extension: its exit wakes no one.

    PI_CODING_AGENT is set in the commands pi's bash tool runs. A watcher run
    by hand in a terminal, outside pi, is allowed: the user reads its lines.
    """
    return not started_by_extension() and os.environ.get("PI_CODING_AGENT") == "true"


def parent_shell_gone():
    """The pi process that started the watcher exited, so its exit would wake no one."""
    return started_by_extension() and os.getppid() == 1


def tell_owner_it_stopped(owner):
    message = ("fleet_watch.py stopped: it was not started by the coordinator-watch extension, so its exit cannot "
               "wake this session. Nothing is watching the fleet. Arm it with the coordinator_watch tool.")
    print(message, file=sys.stderr, flush=True)
    if owner:
        try:
            subprocess.run(["hc", "send", owner, message], capture_output=True, timeout=COMMAND_TIMEOUT_SECONDS)
        except (OSError, subprocess.TimeoutExpired):
            pass
