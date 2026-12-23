"""Milestone 13 request preparation and endpoint regression tests."""

import asyncio
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from brain import ArisaBrain, BrainRequest, BrainServices


class BrainTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("CREATE TABLE documents (filename TEXT, content TEXT, created_at TEXT)")
        self.conn.execute("INSERT INTO documents VALUES ('notes.txt', 'Document text', '2026')")
        self.brain = ArisaBrain(BrainServices(
            model_settings=lambda conn: {"chat_model": "chat-model", "voice_model": "voice-model"},
            chat_context=lambda conn, text, emotion: "chat context",
            voice_context=lambda conn, text, emotion: "voice context",
            desktop_context=lambda: "desktop context",
        ))
        self.history = [{"role": "user", "content": str(i)} for i in range(4)]

    def tearDown(self):
        self.conn.close()

    def test_chat_prepares_history_and_document_references(self):
        request = BrainRequest("chat", "hello", self.history, {}, 2, "tool context", True)
        turn = self.brain.prepare(self.conn, request)
        turn.append_context("action result")
        self.brain.add_references(self.conn, request, turn)
        self.assertEqual(turn.model, "chat-model")
        self.assertEqual([m["content"] for m in turn.messages()[1:]], ["2", "3", "hello"])
        for text in ("chat context", "desktop context", "tool context", "action result", "notes.txt", "remember"):
            self.assertIn(text, turn.system_context)

    def test_voice_preserves_voice_context_without_chat_documents(self):
        request = BrainRequest("voice", "hello", self.history, {}, 0)
        turn = self.brain.prepare(self.conn, request)
        self.brain.add_references(self.conn, request, turn)
        self.assertEqual(turn.model, "voice-model")
        self.assertEqual(len(turn.messages()), 2)
        self.assertIn("voice context", turn.system_context)
        self.assertNotIn("notes.txt", turn.system_context)

    def test_invalid_request_is_rejected(self):
        for request in (BrainRequest("other", "hello", [], {}, 1), BrainRequest("chat", "hello", [], {}, -1)):
            with self.assertRaises(ValueError):
                self.brain.prepare(self.conn, request)


class BrainEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bootstrap = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {
            "DATABASE_PATH": str(Path(cls.bootstrap.name) / "bootstrap.sqlite3"),
            "ARISA_ENV_FILE": str(Path(cls.bootstrap.name) / "absent.env"),
            "GROQ_API_KEY": "test-key-only",
        }):
            import main
        cls.backend = main

    @classmethod
    def tearDownClass(cls):
        cls.bootstrap.cleanup()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database = patch.object(self.backend, "DB_PATH", Path(self.directory.name) / "test.sqlite3")
        self.database.start()
        self.key = patch.dict(os.environ, {"GROQ_API_KEY": "test-key-only"})
        self.key.start()
        self.backend.initialize()

    def tearDown(self):
        self.key.stop()
        self.database.stop()
        self.directory.cleanup()

    def test_chat_uses_brain_and_persists_history(self):
        with patch.object(self.backend, "create_assistant_reply", return_value=("reply", False)) as reply:
            first = self.backend.chat(self.backend.ChatRequest(message="Remember that I like purple"))
            self.backend.chat(self.backend.ChatRequest(message="What color?", conversation_id=first["conversation_id"]))
        messages = reply.call_args.kwargs["messages"]
        self.assertIn("purple", messages[0]["content"])
        self.assertEqual(messages[-3:], [
            {"role": "user", "content": "Remember that I like purple"},
            {"role": "assistant", "content": "reply"},
            {"role": "user", "content": "What color?"},
        ])

    def test_voice_prepares_spoken_reply_without_live_services(self):
        with patch("groq.Groq"), patch.object(self.backend, "_transcribe_upload", AsyncMock(return_value="Hello")), \
                patch.object(self.backend, "create_assistant_reply", return_value=("Hi", False)) as reply:
            result = asyncio.run(self.backend.voice_chat(
                file=None, conversation_id=None, desktop_mode=False, computer_use=False,
                screen_vision=False, task_id=None, stream_response=False, x_arisa_computer_token=None,
            ))
        self.assertEqual(result["arisa_reply"], "Hi")
        self.assertIn("voice mode", reply.call_args.kwargs["messages"][0]["content"])

    def test_streaming_voice_receives_prepared_turn(self):
        async def fake_stream(*args, **kwargs):
            self.assertIn("voice mode", kwargs["messages"][0]["content"])
            self.assertEqual(kwargs["messages"][-1]["content"], "Hello")
            yield 'event: done\ndata: {}\n\n'

        async def run():
            response = await self.backend.voice_chat(
                file=None, conversation_id=None, desktop_mode=False, computer_use=False,
                screen_vision=False, task_id=None, stream_response=True, x_arisa_computer_token=None,
            )
            return [frame async for frame in response.body_iterator]

        with patch("groq.AsyncGroq"), patch.object(self.backend, "_transcribe_upload", AsyncMock(return_value="Hello")), \
                patch.object(self.backend, "_stream_voice_reply", fake_stream):
            frames = asyncio.run(run())
        self.assertEqual(frames, ['event: done\ndata: {}\n\n'])

    def test_personality_style_is_shared_by_chat_and_voice(self):
        self.backend.set_personality(self.backend.PersonalityRequest(style="concise"))
        with self.backend.db() as conn:
            chat = self.backend.chat_system_context(conn, "Hello", {"state": "neutral"})
            voice = self.backend.voice_system_context(conn, "Hello", {"state": "neutral"})
        self.assertIn("Keep routine replies brief", chat)
        self.assertIn("Keep routine replies brief", voice)
        self.assertEqual(self.backend.get_personality()["style"], "concise")


if __name__ == "__main__":
    unittest.main()
