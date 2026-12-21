from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Move Work Forward On Session Board
# Sub-epic: Show Tickets On Board
# Map: ../../../../.context/story-map.md#s-board-app----display-board
# Model: ../../../../.context/kanban-model.md
# Realizations: ../../../../.context/session-board-scenario-realization.md

# Story: Display Board
# Actor: Board App
#
# Acceptance criteria:
# - Draw Board Columns: Backlog, Discovery, Specification, Implementation, and Complete, in that order, with In progress and Done inside each stage. Observed: `board-columns-view.tsx`.
# - Refresh Board After Tool Calls: after a cdd tool call finishes, the board, an open tile, and an open report show the state they are in then. Observed.
# - Announce Ticket Changes: a toast shows when a ticket moves, including from In progress to Done and to the Backlog, or a fidelity is done. Observed.
with story("Display Board"):
    pass
