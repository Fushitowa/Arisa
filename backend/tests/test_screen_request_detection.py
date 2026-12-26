"""Screen question phrasing selects the existing computer observation path."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
_bootstrap_dir = tempfile.TemporaryDirectory(prefix="arisa-screen-request-")
with patch.dict(os.environ, {
    "DATABASE_PATH": str(Path(_bootstrap_dir.name) / "bootstrap.sqlite3"),
    "ARISA_ENV_FILE": str(Path(_bootstrap_dir.name) / "absent.env"),
    "GROQ_API_KEY": "test-key-only",
}):
    import main as backend


class ScreenRequestDetectionTests(unittest.TestCase):
    def test_natural_screen_questions_select_the_observation_loop(self):
        requests = [
            "Can you see my screen? There are red lines here.",
            "Could you read what's on my display?",
            "Would you check what is shown on my screen?",
            "Can Arisa look at my screen?",
        ]
        for message in requests:
            with self.subTest(message=message):
                self.assertTrue(backend.computer_action_is_requested(message))
                self.assertFalse(backend.voice_turn_uses_streaming(
                    message, requested=True, computer_allowed=True,
                ))

    def test_disabling_screen_access_does_not_change_the_permission_gate(self):
        message = "Can you see my screen?"
        self.assertTrue(backend.computer_action_is_requested(message))
        self.assertTrue(backend.voice_turn_uses_streaming(
            message, requested=True, computer_allowed=False,
        ))

    def test_explicitly_declining_observation_is_not_a_screen_request(self):
        self.assertFalse(backend.computer_action_is_requested("Don't look at my screen."))


if __name__ == "__main__":
    unittest.main()
