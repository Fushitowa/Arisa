# Native audio engine

Python remains responsible for conversations, Groq, SQLite, skills, documents, permissions and voice orchestration. The optional C++17 library provides a bounded PCM buffer, RMS and peak measurements, and an optional lightweight filter. Vosk still performs wake recognition locally.

## Build on Windows

Install CMake 3.20 or later and Visual Studio 2022 with the Desktop development with C++ workload. Use an x64 Developer PowerShell from the project root.

```powershell
cmake -S native -B build/native -A x64
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
cmake --install build/native --config Release --prefix backend/native_bin
Push-Location backend
.venv/Scripts/python.exe -m unittest discover -s tests
Pop-Location
backend/.venv/Scripts/python.exe scripts/benchmark_native_audio.py
```

Build with the same architecture as Python. The Python bridge uses the standard library's ctypes and does not require a Python extension build. The DLL is loaded from `backend/native_bin`. Electron's backend resource packaging includes that directory. Running `npm run desktop:dist` builds, tests and installs the native library before packaging the application. CMake and a C++ compiler must be available for this release command. Generated build files and binaries are ignored by Git.

If the library is missing or cannot load, the wake listener continues using the original PCM bytes. By default the listener uses the existing copy-only path because native round trips add overhead to that operation. Set `ARISA_NATIVE_AUDIO=1` to exercise the native path, or `ARISA_NATIVE_AUDIO_FILTER=1` to enable the experimental DC blocker and low-level attenuation. Set `ARISA_NATIVE_AUDIO=0` to disable native processing even when filtering is requested. Evaluate wake accuracy with your microphone before enabling the filter. Restart the listener after changing these variables.

## Interface and ownership

`include/arisa_audio.h` defines the C ABI. Version 1 accepts signed little-endian PCM16, mono, 16 kHz. Each handle owns its bounded ring buffer and filter history. Write either accepts the complete frame or returns an error. Read returns whole samples. The caller owns all input and output buffers and must stop calls before destroying the handle. The Python wrapper serializes calls and destruction, splits oversized frames, and closes the handle on failure. Native calls are internally synchronized.

The normal browser recorder produces compressed audio. Its Groq upload path is unchanged, since this engine does not decode WebM, Ogg or MP4. Native processing therefore does not reduce cloud transcription or model response latency. The optional filter is not a speech enhancement model and may reduce recognition accuracy on some microphones.

## Extending the engine

Add a focused C++ source and a versioned C interface for each new module, then bind it in a Python wrapper with explicit ownership and error handling. Add CTest and Python tests before enabling it in the application. Keep permission decisions and orchestration in Python.

Local inference can be evaluated through a separate optional [llama.cpp](https://github.com/ggml-org/llama.cpp) adapter using compatible GGUF models. No model runtime or weights are bundled. See its [build documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) for platform options. Vision and Windows integrations remain in Python until a measured workload justifies a native implementation. Any future screenshot processing must retain the existing user permission flow. Benchmark representative workloads including conversion and call overhead before switching defaults.
