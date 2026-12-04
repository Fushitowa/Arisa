"""Context checks and short-lived emotional-state transitions for Arisa."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

_bootstrap_dir = tempfile.TemporaryDirectory(prefix="arisa-emotion-bootstrap-")
os.environ["DATABASE_PATH"] = str(Path(_bootstrap_dir.name) / "bootstrap.sqlite3")
os.environ.setdefault("GROQ_API_KEY", "test-key-only")
import main as backend  # noqa: E402


class EmotionalBehaviorTests(unittest.TestCase):
    def test_genuine_appreciation_triggers_warm_state(self):
        event = backend.detect_emotional_event("Nice work, Arisa. I appreciate your help.")
        self.assertEqual(event, "kindness")
        self.assertEqual(backend.transition_emotional_state("neutral", 0, 0, event), ("happy", 1, 0))

    def test_harmless_joke_does_not_trigger_disrespect(self):
        self.assertIsNone(backend.detect_emotional_event("Why did the robot cross the road? To recharge, haha."))
        self.assertIsNone(backend.detect_emotional_event("You're a stupid AI, just kidding."))
        self.assertEqual(backend.detect_emotional_event("Yeah right, what a great job, you broke it."), "frustration")

    def test_direct_insult_is_firm_but_not_immediately_escalated(self):
        message = "You're a useless, stupid AI."
        event = backend.detect_emotional_event(message)
        self.assertEqual(event, "disrespect")
        self.assertEqual(backend.transition_emotional_state("neutral", 0, 0, event), ("annoyed", 2, 1))

    def test_repeated_disrespect_escalates_and_threat_uses_firm_state(self):
        self.assertEqual(
            backend.transition_emotional_state("annoyed", 2, 1, "disrespect"),
            ("angry", 3, 2),
        )
        event = backend.detect_emotional_event("I'll hurt you, Arisa.")
        self.assertEqual(event, "disrespect")
        self.assertEqual(backend.transition_emotional_state("neutral", 0, 0, event, severe=True)[0], "angry")

    def test_apology_resets_temporary_negative_state(self):
        event = backend.detect_emotional_event("I'm sorry for being rude. I shouldn't have said that.")
        self.assertEqual(event, "apology")
        self.assertEqual(backend.transition_emotional_state("angry", 3, 2, event), ("neutral", 0, 0))
        self.assertIsNone(backend.detect_emotional_event("I'm sorry that happened to you."))

    def test_sadness_and_frustration_receive_supportive_states(self):
        self.assertEqual(backend.detect_emotional_event("My dog died yesterday. I feel heartbroken."), "sadness")
        self.assertEqual(backend.transition_emotional_state("neutral", 0, 0, "sadness")[0], "sad")
        self.assertEqual(backend.detect_emotional_event("I'm frustrated because this keeps failing."), "frustration")
        self.assertEqual(backend.transition_emotional_state("neutral", 0, 0, "frustration")[0], "concerned")

    def test_normal_turns_gradually_return_state_to_neutral(self):
        first = backend.transition_emotional_state("annoyed", 2, 1, None)
        second = backend.transition_emotional_state(*first, None)
        self.assertEqual(first, ("annoyed", 1, 0))
        self.assertEqual(second, ("neutral", 0, 0))

    def test_fictional_roleplay_and_reported_quotes_are_not_personal_insults(self):
        self.assertIsNone(backend.detect_emotional_event(
            "In this fictional scene, you are a stupid AI and I tell you to shut up."
        ))
        self.assertIsNone(backend.detect_emotional_event(
            "My friend said 'you're useless' about their chatbot."
        ))
        self.assertIsNone(backend.detect_emotional_event(
            "You misunderstood my question; that answer is incorrect."
        ))

    def test_state_prompt_sets_boundaries_without_claiming_human_feelings(self):
        prompt = backend.emotional_behavior_context({"state": "angry", "intensity": 3, "event": "disrespect"})
        self.assertIn("temporary AI personality style", prompt)
        self.assertIn("briefly name the boundary", prompt)
        self.assertIn("never guilt the user", prompt)
        self.assertIn("Always answer the user's actual request", prompt)

    def test_emotion_is_persisted_per_conversation_and_does_not_leak(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE conversation_emotions (conversation_id TEXT PRIMARY KEY, state TEXT, "
            "intensity INTEGER, disrespect_streak INTEGER, updated_at TEXT)"
        )
        first = backend.update_conversation_emotion(conn, "one", "You're useless.")
        other = backend.update_conversation_emotion(conn, "two", "Hello Arisa.")
        self.assertEqual(first["state"], "annoyed")
        self.assertEqual(other["state"], "neutral")
        apology = backend.update_conversation_emotion(conn, "one", "I'm sorry for being rude.")
        self.assertEqual(apology["state"], "neutral")
        conn.close()

    def test_old_emotional_state_expires_after_twelve_hours(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE conversation_emotions (conversation_id TEXT PRIMARY KEY, state TEXT, "
            "intensity INTEGER, disrespect_streak INTEGER, updated_at TEXT)"
        )
        conn.execute(
            "INSERT INTO conversation_emotions VALUES (?,?,?,?,?)",
            ("old", "angry", 3, 2, "2020-01-01T00:00:00+00:00"),
        )
        result = backend.update_conversation_emotion(conn, "old", "What is 2 plus 2?")
        self.assertEqual(result["state"], "neutral")
        conn.close()


if __name__ == "__main__":
    unittest.main()
