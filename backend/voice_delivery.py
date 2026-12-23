"""Bounded speech delivery presets shared by the streaming and buffered paths."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Delivery:
    rate: int = 0
    pitch: int = 0
    stability: float = 0.58
    speed: float = 0.97


DELIVERIES = {
    "neutral": Delivery(),
    "happy": Delivery(4, 2, 0.53, 1.01),
    "excited": Delivery(6, 3, 0.50, 1.03),
    "annoyed": Delivery(-2, -1, 0.64, 0.96),
    "angry": Delivery(-3, -2, 0.67, 0.95),
    "disappointed": Delivery(-5, -2, 0.65, 0.94),
    "sad": Delivery(-6, -2, 0.66, 0.93),
    "concerned": Delivery(-4, -1, 0.64, 0.95),
    "thinking": Delivery(-3, 0, 0.62, 0.95),
}


def delivery_for(emotion: str | None) -> Delivery:
    return DELIVERIES.get((emotion or "").strip().lower(), DELIVERIES["neutral"])


def adjusted_edge_settings(rate: str, pitch: str, emotion: str | None) -> tuple[str, str]:
    delivery = delivery_for(emotion)

    def adjust(value, unit, delta, bound):
        match = re.fullmatch(r"([+-]?\d+)" + re.escape(unit), value.strip())
        base = int(match.group(1)) if match else 0
        return f"{max(-bound, min(bound, base + delta)):+d}{unit}"

    return adjust(rate, "%", delivery.rate, 40), adjust(pitch, "Hz", delivery.pitch, 20)


def confident_transcript(transcription) -> str | None:
    segments = getattr(transcription, "segments", None) or []
    if not segments:
        return None
    for segment in segments:
        get = segment.get if isinstance(segment, dict) else lambda key: getattr(segment, key, None)
        logprob, no_speech = get("avg_logprob"), get("no_speech_prob")
        if logprob is None or no_speech is None or logprob < -0.5 or no_speech > 0.2:
            return None
    return (getattr(transcription, "text", "") or "").strip() or None
