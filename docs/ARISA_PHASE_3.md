# Phase 3 — Voice, personality and companion experience

Arisa AI v0.4.0 develops milestones 25–34 on the existing Python, React and Electron application. The assistant remains friendly and supportive. Its styles avoid romantic, possessive and exclusive language.

## Milestone coverage

| Milestone | Implementation |
| --- | --- |
| 25. Real-time natural voice | Adaptive endpoint detection feeds the existing transcription and streamed reply playback pipeline. |
| 26. Voice activity detection | Sustained speech detection, a measured room noise floor and bounded silence hangover. |
| 27. Noise suppression | Browser noise suppression and echo cancellation with a gentle high-pass filter and compression for recording. Recording falls back to the browser stream if filtering is unavailable. |
| 28. Turn-taking | Existing interruption keywords remain available. Optional spoken interruptions capture longer utterances and resume the conversation after a confident transcription. |
| 29. Voice delivery | Bounded rate and pitch presets for Edge TTS, speed and stability presets for ElevenLabs, and system voice fallback profiles. |
| 30. Personality | Balanced, concise, friendly and teacher styles are stored in SQLite and applied to text and voice. |
| 31. Expressions | Contextual variants for focused, listening, relieved, encouraging, reflective and uncertain states reuse existing artwork. |
| 32. Animation | Character movement, aura and voice bars follow a smoothed audio envelope. Reduced-motion preferences are respected. |
| 33. Reactions | Contextual response cues influence expression and delivery alongside the existing conversation emotion state. |
| 34. Unified experience | Workspace text and voice share a conversation ID and reload saved history when returning to text. |

## Use and limitations

Choose a conversation style in Settings. In Voice, enable **Allow spoken interruptions** to interrupt with a longer utterance. When enabled, detected speech is sent for transcription. The default remains keyword-only interruption. Playback similarity and transcription confidence reduce accidental interruptions, but speakers and microphones can still cause echo.

Voice still uses uploaded audio for transcription after a pause. It does not provide continuous partial transcription. Provider voice controls vary, and live microphone quality, latency, echo and speech delivery require testing on the target Windows device. The new expression variants reuse the existing 15 images and do not include new artwork. No database migration is required.

## Verification

Run `node --test tests/voice_phase3.test.js` for the frontend helpers and `python -m unittest discover -s backend/tests -p test_voice_delivery.py` for delivery and style tests. The existing Brain, memory, emotion and voice tests cover application regressions. Run `npm run desktop:dist` to build the Windows installer with the native audio tests.
