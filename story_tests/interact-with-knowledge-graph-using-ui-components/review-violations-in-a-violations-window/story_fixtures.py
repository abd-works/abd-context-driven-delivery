"""The fixture every story test of Review Violations In A Violations Window shares, which the story_test runner enters
around each scenario: a folder of chats of its own, so a violation sent to a chat never reaches the person's chats."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from space.kanban.session_board_tiers import ThrowawayChats


@contextmanager
def around_scenario() -> Iterator[None]:
    chats = ThrowawayChats()
    try:
        yield
    finally:
        chats.close()
