"""Coordinate existing intelligence services without owning model execution."""

from dataclasses import dataclass
from typing import Callable

from .context import recent_document_context
from .types import BrainRequest, PreparedTurn


@dataclass(frozen=True)
class BrainServices:
    model_settings: Callable
    chat_context: Callable
    voice_context: Callable
    desktop_context: Callable


class ArisaBrain:
    def __init__(self, services: BrainServices):
        self.services = services

    def prepare(self, conn, request: BrainRequest) -> PreparedTurn:
        if request.mode not in ("chat", "voice"):
            raise ValueError("Unsupported conversation mode")
        if request.history_limit < 0:
            raise ValueError("History limit must be nonnegative")
        model = self.services.model_settings(conn)[f"{request.mode}_model"]
        context_builder = self.services.chat_context if request.mode == "chat" else self.services.voice_context
        context = context_builder(conn, request.text, request.emotion)
        context += "\n\n" + self.services.desktop_context()
        if request.computer_context:
            context += "\n\n" + request.computer_context
        history = request.history[-request.history_limit:] if request.history_limit else []
        return PreparedTurn(
            model=model,
            system_context=context,
            history=[{"role": row["role"], "content": row["content"]} for row in history],
            user_text=request.text,
        )

    def add_references(self, conn, request: BrainRequest, turn: PreparedTurn) -> None:
        """Add saved-memory acknowledgements and existing chat document excerpts."""
        if request.memory_saved:
            turn.append_context(
                "The user explicitly asked you to remember a detail in this message; "
                "it has now been saved. Acknowledge that briefly."
            )
        if request.mode == "chat":
            turn.append_context(recent_document_context(conn))
