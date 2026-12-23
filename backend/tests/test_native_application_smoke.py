"""Exercise existing application services with an isolated database and fake Groq."""

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
_bootstrap_dir = tempfile.TemporaryDirectory(prefix="arisa-native-smoke-")
with patch.dict(os.environ, {"DATABASE_PATH": str(Path(_bootstrap_dir.name) / "bootstrap.sqlite3")}):
    import main as backend
from starlette.datastructures import Headers, UploadFile


class ApplicationSmokeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database = patch.object(backend, "DB_PATH", Path(self.directory.name) / "test.sqlite3")
        self.database.start()
        backend.initialize()

    async def asyncTearDown(self):
        self.database.stop()
        self.directory.cleanup()

    async def test_startup_tasks_and_documents(self):
        self.assertTrue(backend.health())
        task = backend.create_task(backend.TaskRequest(title="Test task"))
        self.assertEqual(backend.list_tasks()[0]["id"], task["id"])
        backend.delete_task(task["id"])
        upload = UploadFile(io.BytesIO(b"Sample document"), filename="sample.txt")
        document = await backend.upload_document(upload)
        self.assertEqual(backend.list_documents()[0]["id"], document["id"])
        backend.delete_document(document["id"])

    async def test_compressed_audio_reaches_groq_unchanged(self):
        create = AsyncMock(return_value="  Hello Arisa  ")
        client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=create)))
        upload = UploadFile(io.BytesIO(b"compressed audio"), filename="voice.webm",
                            headers=Headers({"content-type": "audio/webm"}))
        result = await backend._transcribe_upload(upload, client, async_client=True)
        self.assertEqual(result, "Hello Arisa")
        self.assertEqual(create.await_args.kwargs["file"], ("voice.webm", b"compressed audio", "audio/webm"))
