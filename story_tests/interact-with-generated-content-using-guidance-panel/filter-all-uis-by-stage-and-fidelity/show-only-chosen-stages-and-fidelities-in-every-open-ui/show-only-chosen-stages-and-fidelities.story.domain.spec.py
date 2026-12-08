"""Explore Graph In Files App at the domain tier: the shared scenarios on the session's graph."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

globals().update(replay(load_shared(__file__, "show-only-chosen-stages-and-fidelities"), DomainTier()))
