"""A dated change to a card that the prompt queue's file overwrites, kept so a card's history can be read."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

DONE = "done"
REOPENED = "reopened"
INTERRUPTED = "interrupted"
SENT_BACK = "sent_back"
QUEUE_EVENT_KINDS = (DONE, REOPENED, INTERRUPTED, SENT_BACK)


@dataclass
class QueueEvent:
    """One dated change to a card that the queue's file overwrites: done, reopened, interrupted or sent back, with who made it and the person's words when there are any."""

    card: str
    kind: str
    at: str
    by: str
    words: str = ""

    @staticmethod
    def now(card: str, kind: str, by: str, words: str = "") -> QueueEvent:
        """The change kind made to card at this moment, by whom, with the person's words when it carries any."""
        return QueueEvent(card, kind, datetime.now(timezone.utc).isoformat(), by, words)

    @staticmethod
    def from_json(data: dict) -> QueueEvent:
        return QueueEvent(**data)

    def as_json(self) -> dict:
        return asdict(self)
