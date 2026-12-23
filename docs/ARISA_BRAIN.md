# Arisa Brain

## Scope

Arisa Brain is the shared request preparation layer introduced in v0.3.0 for Phase 2 Milestone 13. It connects existing services and does not replace the FastAPI endpoints, SQLite storage or Groq client.

## Request flow

1. The chat or voice endpoint resolves the conversation and its emotional state. Voice transcription happens before preparation.
2. `ArisaBrain.prepare` selects the configured chat or voice model, builds the appropriate system context and bounds the history.
3. The endpoint handles any existing direct desktop action and appends its result. `add_references` adds explicit memory acknowledgement and, for text chat, the existing recent document excerpts.
4. The endpoint sends `PreparedTurn.messages()` to the existing generation or streaming service and retains responsibility for persistence and the API response.

## Modules

- `backend/brain/types.py` defines the request and prepared turn data structures.
- `backend/brain/coordinator.py` coordinates the existing model settings, context builders and reference preparation through `BrainServices`.
- `backend/brain/context.py` retrieves bounded text excerpts from recent uploaded documents.
- `backend/main.py` connects the services and continues to own model execution, tool handling and response persistence.

## Extending the Brain

Add new services through `BrainServices` and keep endpoint-specific lifecycle work in the endpoints. Preserve the chat and voice response shapes and test both streaming and nonstreaming paths when changing preparation. Use isolated SQLite databases and mocked providers in tests.

The current implementation uses existing keyword-based memory retrieval and configured model selection. Voice does not automatically include the chat document excerpts. Intent recognition, task-based routing, semantic memory, projects and richer document and vision handling belong to later Phase 2 milestones. No database migration is required for Milestone 13.
