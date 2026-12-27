# Arisa AI project context

Current application version: **0.4.6**. This file is generated from the project knowledge and checkout. Paste it into an AI conversation for project context.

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

## Current skill catalog

- **computer-use** — Safely interact with visible Windows applications using screen observations and constrained controls when the user requests a desktop task.
- **desktop-app-launcher** — Open supported desktop apps or gracefully close their visible windows on a clear user request.
- **screen-perception** — Inspect the foreground Windows application and, with separate consent, analyze a requested screenshot.
- **spotify-controller** — Control Spotify only through its visible interface and only for requested playback tasks.
- **text-editor** — Write user-requested text in the registered Notepad application.
- **web-browser** — Handle user-requested searches and navigation in supported Windows browsers.

## Current API routes

- `POST /api/computer/screenshot-preview`
- `POST /api/computer/screenshot-share`
- `GET /api/health`
- `GET /api/models`
- `PUT /api/model-settings`
- `GET /api/personality`
- `PUT /api/personality`
- `GET /api/model-usage`
- `POST /api/computer/cancel`
- `POST /api/chat`
- `GET /api/chats`
- `GET /api/chats/{conversation_id}`
- `DELETE /api/chats/{conversation_id}`
- `GET /api/memories`
- `POST /api/memories`
- `PATCH /api/memories/{item_id}`
- `GET /api/creator`
- `DELETE /api/memories/{item_id}`
- `GET /api/tasks`
- `POST /api/tasks`
- `PATCH /api/tasks/{item_id}`
- `DELETE /api/tasks/{item_id}`
- `GET /api/documents`
- `POST /api/documents`
- `DELETE /api/documents/{item_id}`
- `POST /api/arisa/interrupt-keyword`
- `POST /api/arisa/voice-screen-command`
- `POST /api/arisa/voice`
- `POST /api/arisa/tts`
- `GET /api/arisa/tts/stream`

## Git change history

First-parent Git history, grouped by the package version at each commit. Commit subjects describe recorded changes.

### Package version 0.4.5

- 2026-12-27 `ece81eab` — add spoken screen analysis and compact screen popup in v0.4.5

### Package version 0.4.3

- 2026-12-26 `7c1ae252` — add on-demand screen vision and background voice sessions in v0.4.3

### Package version 0.4.2

- 2026-12-26 `051e52c8` — route natural screen questions to observation tools

### Package version 0.4.1

- 2026-12-26 `7bd1298f` — add screen perception and approved visual analysis

### Package version 0.4.0

- 2026-12-23 `7e430b1c` —  implement Phase 3 voice and personality upgrades

### Package version 0.3.0

- 2026-12-23 `7c42b63a` — introduce Arisa Brain architecture

### Package version 0.2.9

- 2026-12-23 `26ed27ad` — release Arisa AI v0.2.9 with improved computer-use engine and cancellation

### Package version 0.2.8

- 2026-12-23 `77349dc8` —  improve computer-use task execution, observation, and cancellation
- 2026-12-23 `0082d4b8` —  add Arisa AI 2027 development roadmap
- 2026-12-23 `6e4cbbc2` — add auto-updating Arisa AI context documents and version history

### Package version 0.2.7

- 2026-12-23 `299271e6` — add optional C++ native audio engine for v0.2.8
- 2026-12-23 `794a52c6` — introduce new Arisa expressions and voice reactions

### Package version 0.2.6

- 2026-12-23 `54b7fb65` — arisa logo update

### Package version 0.2.5

- 2026-12-04 `1aa99459` — Fixed The voice request

### Package version 0.2.4

- 2026-12-04 `898677fe` — added Chat model and Voice model selectors in Settings

### Package version 0.2.3

- 2026-12-04 `ca182203` — Skill System Refinement

### Package version 0.2.2

- 2026-12-04 `49908da7` — 0.2.2 Arisa Mad Epression Added

### Package version 0.2.1

- 2026-12-04 `b791d511` — 0.2.1 transcribe little bit faster

### Package version 0.2.0

- 2026-11-28 `3fe76813` — readme
- 2026-11-25 `8a71f1a0` — readme
- 2026-11-25 `c39c1616` — readme
- 2026-11-22 `f7bfbd80` — readme
- 2026-11-12 `71b4a30e` — Fix voice streaming and repair computer permission controls
- 2026-11-12 `3ca0463b` — add opt-in computer interaction and screen perception

### Package version 0.1.29

- 2026-11-11 `c44cf091` — vary app-control replies and polish voice UI (v0.1.29)

### Package version 0.1.27

- 2026-11-10 `c4450b01` — Fix skill.md error
- 2026-11-10 `6d45d853` — Add desktop application controller skill

### Package version 0.1.26

- 2026-11-10 `b298151d` — Fix wake listener audio handling and Windows startup status

### Package version 0.1.25

- 2026-11-10 `da25c243` — Add voice activation settings and listener diagnostics

### Package version 0.1.23

- 2026-11-10 `8f50a7af` — expand Arisa’s story and reorganize README
- 2026-11-10 `617ea5bb` — add local wake phrase activation

### Package version 0.1.22

- 2026-11-10 `638787e1` — docs: credit Ken (Fushitowa) as Arisa AI’s sole developer
- 2026-11-10 `98557f7a` — Add the personal story behind Arisa AI
- 2026-11-10 `bffaa30b` — Add the personal story behind Arisa AI
- 2026-11-10 `fbd8df58` — Add keyword-controlled voice interruption for Arisa

### Package version 0.1.21

- 2026-11-10 `aebb3af1` — Improve response completion and smooth voice playback

### Package version 0.1.20

- 2026-11-10 `9b0e573b` — Improve voice response speed and support detailed explanations
- 2026-11-09 `31c20c79` — add live Philippine date and time context

### Package version 0.1.19

- 2026-11-09 `400017a1` — top stuck playback and reduce response latency

### Package version 0.1.18

- 2026-11-09 `c589c542` — replace reaction set with 20 polished expressions

### Package version 0.1.17

- 2026-11-09 `90a6292d` — 0.1.17

### Package version 0.1.16

- 2026-11-09 `bd7c80fa` — New Logo
- 2026-11-09 `5a38c725` — Add natural-language desktop app launch intents
- 2026-11-09 `e00b50a5` — Improve Arisa startup and voice response speed
- 2026-11-09 `7d7366d0` — Improve Arisa voice quality and response speed
- 2026-11-07 `7b3094a1` — Improve Arisa’s voice naturalness and streaming TTS

### Package version 0.1.15

- 2026-11-07 `53721fef` — Improve noisy-room listening and response timing

### Package version 0.1.14

- 2026-11-07 `dddb5139` — Improve voice response speed with streamed TTS

### Package version 0.1.0

- 2026-10-23 `c89167c6` — Arisa Appearance
- 2026-10-22 `7a7792c3` —  add Arisa voice desktop app and persistent memory
- 2026-10-21 `f738dba6` — Readme
- 2026-10-21 `17a30b9b` — Renamed into Arisa
- 2026-10-21 `12cb8f4e` — Connect Lizz chat to Groq and fix backend setup
- 2026-10-20 `7996594e` — Adds a responsive React chat interface and FastAPI backend with Groq integration, SQLite conversation history, saved memories, task management, and PDF/text document uploads. Includes local setup instructions and environment configuration
