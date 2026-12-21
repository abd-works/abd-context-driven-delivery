"""Close And Hand Off Ticket Sessions at the domain tier: the shared scenarios on Ticket and BacklogItem themselves."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

globals().update(replay(load_shared(__file__, "close-and-hand-off-ticket-sessions"), DomainTier()))
