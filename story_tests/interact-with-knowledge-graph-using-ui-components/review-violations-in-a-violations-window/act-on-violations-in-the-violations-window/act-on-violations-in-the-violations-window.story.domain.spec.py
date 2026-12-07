"""Act On Violations In The Violations Window at the domain tier: the shared scenarios on Ticket, Session, and the Validate action
themselves."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

globals().update(replay(load_shared(__file__, "act-on-violations-in-the-violations-window"), DomainTier()))
