import concurrent.futures
import io
import os
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native_audio import NativeAudioProcessor, library_path
import wake_listener
from types import SimpleNamespace


class NativeAudioTests(unittest.TestCase):
    def test_missing_library_and_disabled_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(NativeAudioProcessor.try_create(path=Path(directory) / "missing.dll"))
        with patch.dict(os.environ, {"ARISA_NATIVE_AUDIO": "0"}):
            self.assertIsNone(NativeAudioProcessor.try_create())

    def test_wake_engine_is_opt_in(self):
        with patch.dict(os.environ, {"ARISA_NATIVE_AUDIO": "auto", "ARISA_NATIVE_AUDIO_FILTER": "0"}):
            self.assertIsNone(NativeAudioProcessor.for_wake_listener())

    @unittest.skipUnless(library_path().is_file(), "Native library not built and installed")
    def test_roundtrip_chunks_stats_and_lifetime(self):
        pcm = struct.pack("<5h", -32768, -12, 0, 1500, 32767)
        native = NativeAudioProcessor.try_create(capacity=2, filter_enabled=False)
        self.assertIsNotNone(native)
        with native:
            self.assertEqual(native.process(pcm), pcm)
            self.assertEqual(native.stats()["total_samples"], 5)
            self.assertEqual(native.stats()["queued_samples"], 0)
            with self.assertRaises(ValueError):
                native.process(b"x")
        native.close()
        with self.assertRaises(RuntimeError):
            native.process(pcm)

    @unittest.skipUnless(library_path().is_file(), "Native library not built and installed")
    def test_filter_and_concurrent_calls(self):
        pcm = struct.pack("<4h", 20, 30, 40, 50)
        native = NativeAudioProcessor.try_create(filter_enabled=True)
        self.assertIsNotNone(native)
        with native:
            self.assertNotEqual(native.process(pcm), pcm)
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                outputs = list(pool.map(native.process, [pcm] * 100))
            self.assertTrue(all(len(output) == len(pcm) for output in outputs))
            self.assertEqual(native.stats()["total_samples"], 404)

    def test_invalid_frame_falls_back(self):
        with patch.object(NativeAudioProcessor, "process", side_effect=ValueError("invalid")):
            processor = object.__new__(NativeAudioProcessor)
            with patch.object(processor, "close") as close:
                with self.assertLogs("native_audio", level="WARNING") as messages:
                    self.assertEqual(processor.process_or_passthrough(b"x"), b"x")
                self.assertIn("Native audio disabled", messages.output[0])
                close.assert_called_once()

    @unittest.skipUnless(library_path().is_file(), "Native library not built and installed")
    def test_wake_listener_passes_pcm_to_recognizer(self):
        frame = struct.pack("<4h", -100, 0, 100, 200)

        class Stream:
            device = 0

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def read(self, _):
                if getattr(self, "read_once", False):
                    raise StopIteration
                self.read_once = True
                return memoryview(frame), False

        class Recognizer:
            def SetWords(self, _):
                pass

            def AcceptWaveform(self, data):
                self.frame = data
                return False

            def PartialResult(self):
                return "{}"

        recognizer = Recognizer()
        sound = SimpleNamespace(RawInputStream=lambda **_: Stream(), query_devices=lambda *_: {"name": "test"})
        with redirect_stdout(io.StringIO()), \
             patch.dict(os.environ, {"ARISA_NATIVE_AUDIO": "1", "ARISA_NATIVE_AUDIO_FILTER": "0"}), \
             patch.object(wake_listener, "ensure_model", return_value=Path("test")), \
             patch.object(wake_listener, "emit_wake_diagnostic") as diagnostic:
            with self.assertRaises(StopIteration):
                wake_listener.run_listener(sound, lambda *_: recognizer, lambda _: object())
        self.assertEqual(recognizer.frame, frame)
        self.assertTrue(diagnostic.call_args.kwargs["native_audio"])
