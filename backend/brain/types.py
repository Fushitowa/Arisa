"""Data exchanged between the Brain and conversation endpoints."""

from dataclasses import dataclass, field
from typing import Any, Literal, Sequence


@dataclass(frozen=True)
class BrainRequest:
    mode: Literal["chat", "voice"]
    text: str
    history: Sequence[Any]
    emotion: dict
    history_limit: int
    computer_context: str = ""
    memory_saved: bool = False


@dataclass
class PreparedTurn:
    model: str
    system_context: str
    history: list[dict] = field(default_factory=list)
    user_text: str = ""

    def append_context(self, text: str) -> None:
        if text:
            self.system_context += "\n\n" + text

    def messages(self) -> list[dict]:
        return [
            {"role": "system", "content": self.system_context},
            *self.history,
            {"role": "user", "content": self.user_text},
        ]
