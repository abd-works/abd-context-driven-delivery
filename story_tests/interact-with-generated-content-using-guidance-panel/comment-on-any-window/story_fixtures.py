"""The fixtures Comment On Any Window's story test enters around each scenario, inside those of story_tests/."""

from __future__ import annotations

from contextlib import AbstractContextManager, closing

from space.kanban.session_board_tiers import ThrowawayChats


def around_scenario() -> AbstractContextManager[ThrowawayChats]:
    """Each scenario's chats in a folder of their own, named while it runs and let go once it ends, so a scenario never
    reads the person's chats nor the chats an earlier scenario checked in."""
    return closing(ThrowawayChats())
