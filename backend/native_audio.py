"""Optional PCM16 native engine. The caller retains ownership of input/output bytes."""

from __future__ import annotations

import ctypes as ct
import logging
import os
import sys
import threading
from pathlib import Path

log = logging.getLogger(__name__)
ABI_VERSION = 1


class AudioStats(ct.Structure):
    _fields_ = [
        ("total_samples", ct.c_uint64),
        ("last_rms", ct.c_double),
        ("last_peak", ct.c_int32),
        ("queued_samples", ct.c_uint32),
    ]


def library_path() -> Path:
    name = "arisa_native.dll" if sys.platform == "win32" else (
        "libarisa_native.dylib" if sys.platform == "darwin" else "libarisa_native.so"
    )
    return Path(__file__).resolve().parent / "native_bin" / name


def _load_library(path: Path):
    lib = ct.CDLL(str(path))
    signatures = {
        "arisa_native_abi_version": ([], ct.c_uint32),
        "arisa_audio_create": ([ct.c_uint32, ct.c_int32], ct.c_void_p),
        "arisa_audio_destroy": ([ct.c_void_p], None),
        "arisa_audio_write": ([ct.c_void_p, ct.c_void_p, ct.c_uint32], ct.c_int32),
        "arisa_audio_read": ([ct.c_void_p, ct.c_void_p, ct.c_uint32], ct.c_int32),
        "arisa_audio_get_stats": ([ct.c_void_p, ct.POINTER(AudioStats)], ct.c_int32),
    }
    for name, (arguments, result) in signatures.items():
        function = getattr(lib, name)
        function.argtypes = arguments
        function.restype = result
    if lib.arisa_native_abi_version() != ABI_VERSION:
        raise ValueError("Unsupported native audio ABI")
    return lib


class NativeAudioProcessor:
    """Serializes handle lifetime and transfers bounded mono 16 kHz PCM16 frames."""

    def __init__(self, lib, capacity: int, filter_enabled: bool):
        if not 1 <= capacity <= 16_000_000:
            raise ValueError("Invalid audio buffer capacity")
        self._lib = lib
        self._capacity = capacity
        self._lock = threading.Lock()
        self._handle = lib.arisa_audio_create(capacity, int(filter_enabled))
        if not self._handle:
            raise RuntimeError("Could not allocate native audio engine")

    @classmethod
    def try_create(cls, *, path=None, capacity=16000, filter_enabled=None):
        if os.getenv("ARISA_NATIVE_AUDIO", "1") == "0":
            return None
        if filter_enabled is None:
            filter_enabled = os.getenv("ARISA_NATIVE_AUDIO_FILTER", "0") == "1"
        try:
            return cls(_load_library(Path(path) if path else library_path()), capacity, filter_enabled)
        except (OSError, AttributeError, ValueError, RuntimeError) as exc:
            log.debug("Native audio unavailable: %s", exc)
            return None

    @classmethod
    def for_wake_listener(cls):
        # The existing path only copies PCM. Avoid extra work unless requested.
        enabled = os.getenv("ARISA_NATIVE_AUDIO", "auto")
        filtering = os.getenv("ARISA_NATIVE_AUDIO_FILTER", "0") == "1"
        if enabled == "0" or (enabled != "1" and not filtering):
            return None
        return cls.try_create(filter_enabled=filtering)

    def process(self, pcm: bytes) -> bytes:
        if len(pcm) % 2:
            raise ValueError("PCM16 frames must contain whole samples")
        with self._lock:
            if not self._handle:
                raise RuntimeError("Native audio engine is closed")
            output = bytearray()
            step = self._capacity * 2
            for offset in range(0, len(pcm), step):
                chunk = pcm[offset:offset + step]
                status = self._lib.arisa_audio_write(self._handle, ct.c_char_p(chunk), len(chunk))
                if status != 0:
                    raise RuntimeError(f"Native audio write failed ({status})")
                buffer = ct.create_string_buffer(len(chunk))
                count = self._lib.arisa_audio_read(self._handle, buffer, len(chunk))
                if count != len(chunk):
                    raise RuntimeError(f"Native audio read returned {count}")
                output.extend(buffer.raw)
            return bytes(output)

    @property
    def available(self) -> bool:
        with self._lock:
            return bool(self._handle)

    def process_or_passthrough(self, pcm: bytes) -> bytes:
        try:
            return self.process(pcm)
        except (ValueError, RuntimeError) as exc:
            log.warning("Native audio disabled for this session: %s", exc)
            self.close()
            return pcm

    def stats(self) -> dict:
        with self._lock:
            if not self._handle:
                raise RuntimeError("Native audio engine is closed")
            stats = AudioStats()
            status = self._lib.arisa_audio_get_stats(self._handle, ct.byref(stats))
            if status:
                raise RuntimeError(f"Native audio stats failed ({status})")
            return {name: getattr(stats, name) for name, _ in stats._fields_}

    def close(self):
        with self._lock:
            if self._handle:
                self._lib.arisa_audio_destroy(self._handle)
                self._handle = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
