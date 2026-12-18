"""Tests for which screens stop pi before it starts, and which session a terminal's agent runs."""
from __future__ import annotations

import unittest

from tests.helpers import add_script_paths, make_terminal
from tests.screens import PI_TRUST_SCREEN, PI_WORKING_SCREEN

add_script_paths()
import delegate_start  # noqa: E402
import fleet  # noqa: E402


class TestWaitingScreens(unittest.TestCase):
    def test_the_pi_trust_screen_is_named_and_a_working_screen_is_not(self):
        self.assertEqual(delegate_start.waiting_screen("pi", PI_TRUST_SCREEN), "Trust project folder?")
        self.assertEqual(delegate_start.waiting_screen("pi", PI_WORKING_SCREEN), "")

    def test_brief_lines_on_screen_are_not_a_waiting_screen_but_the_real_screen_still_is(self):
        brief = ("# Brief\n\nA brief that quotes the trust screen: This allows pi to load .pi settings and resources, "
                 "install missing project packages, and execute project extensions.\n")
        printed_brief = (" read .scratch/BRIEF.md\n"
                         " A brief that quotes the trust screen: This allows pi to load .pi settings and resources, "
                         "install missing project packages, and execute project extensions.\n")
        self.assertNotEqual(delegate_start.waiting_screen("pi", printed_brief), "")
        self.assertEqual(delegate_start.waiting_screen("pi", printed_brief, [brief]), "")
        self.assertEqual(delegate_start.waiting_screen("pi", PI_TRUST_SCREEN, [brief]), "Trust project folder?")

    def test_the_pi_session_label_names_the_session_over_the_fleet_session_label(self):
        terminal = make_terminal("t2", "d1", "demo", "working")
        terminal["labels"]["fleet.session"] = "started-session"
        self.assertEqual(fleet.as_agent(terminal)["session"], "started-session")
        terminal["labels"]["pi.session"] = "current-session"
        self.assertEqual(fleet.as_agent(terminal)["session"], "current-session")

    def test_every_agent_is_pi(self):
        terminal = make_terminal("t2", "d1", "demo", "working")
        terminal["foreground"] = {"pid": 1001, "argv": ["-zsh"]}
        self.assertEqual(fleet.program_of(terminal), "pi")


if __name__ == "__main__":
    unittest.main()
