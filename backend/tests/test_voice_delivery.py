"""Offline tests for voice delivery and shared conversation styles."""

import sqlite3
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from personality import style_context
from voice_delivery import adjusted_edge_settings, confident_transcript, delivery_for


class VoiceDeliveryTests(unittest.TestCase):
    def test_delivery_profiles_and_bounds(self):
        self.assertEqual(adjusted_edge_settings("-2%", "-2Hz", "happy"), ("+2%", "+0Hz"))
        self.assertEqual(adjusted_edge_settings("+99%", "-99Hz", "sad"), ("+40%", "-20Hz"))
        self.assertEqual(delivery_for("unknown"), delivery_for("neutral"))

    def test_transcript_requires_confident_speech(self):
        segment = SimpleNamespace(avg_logprob=-0.1, no_speech_prob=0.02)
        self.assertEqual(confident_transcript(SimpleNamespace(text=" Hello ", segments=[segment])), "Hello")
        self.assertIsNone(confident_transcript(SimpleNamespace(text="Hello", segments=[])))
        self.assertIsNone(confident_transcript(SimpleNamespace(text="Hello", segments=[{"avg_logprob": -1, "no_speech_prob": 0}])) )

    def test_style_is_read_from_local_settings(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("CREATE TABLE app_settings (key TEXT, value TEXT)")
            self.assertIn("warm", style_context(conn))
            conn.execute("INSERT INTO app_settings VALUES ('personality_style', 'concise')")
            self.assertIn("brief", style_context(conn))
        finally:
            conn.close()
