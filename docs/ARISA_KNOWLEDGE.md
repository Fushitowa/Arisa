# Arisa project knowledge

## Purpose

Arisa AI is Ken's personal Windows AI assistant. It combines text and voice conversations, persistent local memory, tasks, document reading, optional desktop interaction and an expressive character interface. The project is developed incrementally. Preserve working behavior and explain limitations when suggesting changes.

This file is the maintained source for the AI context export. Update it when behavior, architecture, limitations or setup change. The export adds the current package version, discovered skills, API routes and Git history automatically.

## Recent release highlights

- v0.4.6 hides the small screen window during screenshot capture and adds a tiny Arisa avatar that follows listening, thinking, and speaking states.

- v0.4.5 adds a small desktop screen view and spoken screen descriptions. Direct voice requests capture one image after the saved voice screen permission is enabled, then stream the vision response through the existing speech queue. The local wake listener recognizes a limited set of screen commands. Manual screenshot review uses the small window and speaks the approved analysis.

- v0.4.4 fixes desktop screenshot capture when no active window is reported. Screenshot approval uses the reviewed image even if focus changes. Window interaction still requires a fresh window observation.

- v0.4.3 adds explicitly enabled, one-shot screenshot analysis for direct voice screen questions and keeps an active voice session alive while the Electron window is minimized or hidden to the tray. Screenshot analysis is opt-in, occurs only for a direct screen request, and does not run continuously. The local wake listener pauses while the conversation microphone is active and resumes during idle periods.

- v0.4.2 recognizes natural screen questions such as “Can you see my screen?” and routes them through the existing computer observation flow when enabled.

- v0.4.1 adds screen perception to the reviewed screenshot flow. It reports active-window details, display dimensions, accessible UIA elements and model-extracted visible text. Screenshot analysis requires both saved screenshot permission and per-preview approval. See `docs/ARISA_SCREEN_PERCEPTION.md`.

- v0.4.0 improves voice endpoint detection and filtered recording, adds optional spoken interruptions and emotion-aware speech delivery, and shares conversation styles and workspace history between text and voice. Character variants reuse existing artwork and animation follows the audio envelope. See `docs/ARISA_PHASE_3.md`.

- v0.3.0 introduces the Milestone 13 Arisa Brain request preparation layer for chat and voice. It coordinates existing model settings, context, history and chat document excerpts. Later Phase 2 milestones remain pending.

- v0.2.9 improves computer tool-loop observation, action reporting, window-focus verification, cancellation and cooperative deadlines. Live Windows interaction still requires manual verification.

- v0.2.8 adds the optional C++ audio engine, ctypes bridge, native tests and benchmark. The Windows release command builds and tests the library before packaging it.
- v0.2.7 introduced new character expressions and voice reactions. The preceding logo update refreshed Arisa's branding.
- v0.2.5 addressed a voice request issue. v0.2.4 added separate chat and voice model selectors. v0.2.3 refined the skill system. v0.2.2 introduced emotional behavior. v0.2.1 improved transcription speed. The Git history below records earlier changes.

## Application architecture

- The React and Vite frontend lives in `src/`. `App.jsx` manages the workspace and settings, `VoiceMode.jsx` handles conversation recording and playback, and `ArisaCharacter.jsx` displays expressions and audio-reactive movement. Styles and the dark purple palette live in the CSS files.
- Electron's Windows shell is in `electron/main.cjs`. It launches the local Python API and a separate wake listener, manages the tray and coordinates microphone use.
- The FastAPI application in `backend/main.py` owns chat, Groq requests, voice endpoints, model settings, conversations, memories, tasks and document handling. SQLite stores application data locally. `backend/skill_loader.py` discovers prompt skills and validates their metadata.
- `backend/brain/` prepares structured chat and voice turns using existing application services. It preserves separate voice formatting and history limits, and includes recent document excerpts for text chat. Existing generation, tool execution and streaming remain in the application. See `docs/ARISA_BRAIN.md`.
- `backend/screen_perception.py` shapes accessible UI text and parses model-provided screen OCR and summaries. `backend/computer_use.py` captures the selected monitor and reads foreground-window metadata. The review modal keeps its per-capture approval flow; direct voice screen analysis is a separate explicit opt-in and captures one image only after a matching user request.
- `backend/personality.py` stores the selected conversation style in existing settings. `backend/voice_delivery.py` supplies bounded speech delivery presets. `src/voice/` contains speech detection, expression selection and voice settings helpers.
- `backend/computer_use.py` implements Windows application interaction. Computer interaction and screenshot sharing are separate opt-ins. Desktop actions are limited by the application and users can cancel tasks.
- Computer tool loops use task-local observations and return a fresh text observation after supported actions when available. A matching focused window can be verified directly. Other observations do not by themselves establish that the requested outcome occurred. The loop has a cooperative 120-second deadline and checks cancellation between operations. In-flight Windows operations may finish before stopping.
- `backend/wake_listener.py` uses Vosk and sounddevice for local wake recognition. It supports the three wake phrases and a limited set of direct screen commands addressed to Arisa. Recognition depends on the local Vosk model and microphone. The listener pauses when the conversation microphone is in use. An active Electron voice session remains running while the window is minimized or hidden to the tray.
- `native/` contains a C++17 audio library and CMake tests. `backend/native_audio.py` uses ctypes to access its bounded PCM buffer, RMS and peak measurements and optional filter. The native path is opt-in and falls back to the original PCM path when unavailable. The browser's compressed audio is sent to Groq unchanged.

## Conversation and voice

- Groq provides the configured chat models and Whisper transcription. Chat and voice can use separate models selected in Settings. Arisa can try other configured models after eligible service failures.
- Default configured chat model IDs include `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`, `minimaxai/minimax-m2.7` and `meta-models/muse-spark-open`. Availability depends on the configured account. The default transcription model is `whisper-large-v3-turbo`.
- The model usage display estimates remaining daily tokens from locally recorded successful requests. It cannot see usage from other applications sharing the Groq account. Provider quotas still apply.
- Speech uses the configured provider. Edge TTS is the default and ElevenLabs is optional. The app can fall back to a device voice when speech generation fails.
- Conversation tone can respond to clear appreciation, frustration, sadness, apologies and disrespect. Emotional state is temporary and scoped to a conversation. Jokes and fictional dialogue should be interpreted in context. Arisa remains helpful and respectful.
- Character portraits are in `public/characters/arisa/expressions`. Source sheets and archived expressions are under `assets/`. The interface selects still expressions from conversation and speech cues, with audio-reactive movement.

## Memory, tasks and documents

- SQLite stores chats, messages, memories, tasks, document text, model settings and usage. Creator identity is stored separately from editable personal memories.
- Uploaded PDF, TXT and Markdown files are read with size limits. Text-based PDFs are supported. Scanned PDFs may have no extractable text.
- Skills provide contextual instructions. Their actual actions are implemented by registered Python tools. A skill document alone does not create a new capability.
- Supported desktop apps include Spotify, Brave, VLC, Chrome, Steam, Discord, VS Code, Calculator, Notepad and File Explorer. TikTok opens in the default browser. Desktop behavior depends on visible windows and Windows accessibility support.

## Native audio details

- The native C interface is in `native/include/arisa_audio.h` and the implementation is in `native/audio/audio_engine.cpp`. ABI version 1 accepts 16 kHz mono signed little-endian PCM16.
- The normal wake path remains copy-only by default. Set `ARISA_NATIVE_AUDIO=1` to exercise the native path, or `ARISA_NATIVE_AUDIO_FILTER=1` to enable the experimental filter. Setting `ARISA_NATIVE_AUDIO=0` disables it. Restart the listener after changing variables.
- Filtering can affect recognition accuracy. Test with a real microphone before making it a default. Native audio does not decode WebM, Ogg or MP4 and does not accelerate cloud model responses.
- Local llama.cpp inference, native vision and native Windows modules are possible future extensions. No local model runtime or weights are bundled.

## Setup and verification

- Install Node.js and Python, run `npm install`, create `backend/.venv`, then install `backend/requirements.txt` in that environment. Configure the local environment file using `backend/.env.example` without sharing credentials.
- Run `npm run desktop` for the desktop app. For separate development servers, run the FastAPI backend and `npm run dev` from the project root.
- Windows release builds need CMake and a C++ compiler. `npm run desktop:dist` builds and tests the native library, builds the frontend and creates an NSIS installer under `release/`.
- Run Python tests from `backend/` with `.venv/Scripts/python.exe -m unittest discover -s tests`. Native tests use CTest. `scripts/benchmark_native_audio.py` compares measured frame processing costs.
- Tests can simulate Groq and audio. Live provider behavior and microphone recognition require separate real-device checks. Keep credentials, personal chats, database contents and screenshots out of shared AI context.

## Guidance for an AI helping with Arisa

Use this context as a starting point and inspect the current source before proposing changes. Preserve Python orchestration, the existing UI and permission choices. Separate implemented features from future ideas. Suggest changes that fit the current architecture and include concrete tests. Do not assume access to the user's machine, live services or private data. Ask for missing evidence when needed.
