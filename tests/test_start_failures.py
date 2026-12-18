"""A delegate's --model must be one pi lists, and a delegate that fails in its first seconds is closed, not recorded."""
import json
import sys
import unittest

from helpers import COORD_SCRIPTS, Sandbox

sys.path.insert(0, str(COORD_SCRIPTS))
import pi_sessions  # noqa: E402

KNOWN = {"openai-codex/gpt-6.2-sol", "openai-codex/gpt-6-luna", "deepseek/deepseek-flash"}


class TestUnknownModel(unittest.TestCase):
    def test_listed_models_pass_with_or_without_provider_and_thinking(self):
        for model in ("openai-codex/gpt-6.2-sol", "gpt-6.2-sol", "openai-codex/gpt-6.2-sol:low", "deepseek-flash"):
            self.assertIsNone(pi_sessions.unknown_model(model, KNOWN), model)

    def test_an_unlisted_model_names_the_provider_s_listed_ones(self):
        why = pi_sessions.unknown_model("openai-codex/gpt-6.2-luna", KNOWN)
        self.assertIn("pi lists no model openai-codex/gpt-6.2-luna", why)
        self.assertIn("openai-codex/gpt-6-luna, openai-codex/gpt-6.2-sol", why)
        self.assertNotIn("deepseek", why)

    def test_nothing_known_checks_nothing(self):
        self.assertIsNone(pi_sessions.unknown_model("whatever/model", set()))


class TestPiModels(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()

    def tearDown(self):
        self.sb.cleanup()

    def test_reads_the_table(self):
        self.sb.write_stub("pi", (
            "echo 'provider      model          context'\n"
            "echo 'deepseek      deepseek-flash 1M'\n"
            "echo 'openai-codex  gpt-6.2-sol    500K'\n"
        ))
        script = ("import sys; sys.path.insert(0, %r); import pi_sessions, json; "
                  "print(json.dumps(sorted(pi_sessions.pi_models())))" % str(COORD_SCRIPTS))
        import subprocess
        out = subprocess.run([sys.executable, "-c", script], env=self.sb.env(), capture_output=True, text=True)
        self.assertEqual(json.loads(out.stdout), ["deepseek/deepseek-flash", "openai-codex/gpt-6.2-sol"])


if __name__ == "__main__":
    unittest.main()
