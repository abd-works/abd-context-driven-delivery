"""Read Violations In The Violations Window at the server tier: the shared scenarios through the cdd tools ticket.report,
ticket.violations, fidelity-progress.accept_violation and fidelity-progress.reopen_violation, file-comments.add_about and file-comments.send, and the validate.validate prompt, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

LEFT_OUT = {
}

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "open-validation-report/open-a-fidelity-s-latest-report",
    "open-validation-report/show-every-fidelity-s-violations-at-once",
]

globals().update(replay(load_shared(__file__, "read-violations-in-the-violations-window"), ServerTier(), LEFT_OUT, only=WIRING))
