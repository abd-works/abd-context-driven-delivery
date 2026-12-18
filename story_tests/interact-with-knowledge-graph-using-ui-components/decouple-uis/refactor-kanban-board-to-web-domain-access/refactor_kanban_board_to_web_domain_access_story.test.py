from __future__ import annotations

from expects import equal, expect

from space.kanban.board import Board
from space.kanban.knowledge_graph_examples import CHECKOUT_FLOW
from space.kanban.session_board_examples import SessionsProject
from story_test import and_, background, but_, given, pending, scenario, story, then, when

IMPLEMENTATION = "Implementation"
# The page's TypeScript runs what only the board's page shows: its calls through the generated clients, and what it
# draws when the cdd server does not answer.
RUN_BY_THE_PAGE = "the page's TypeScript runs it: space/kanban/app/src/session-board/web-domain-access.spec.ts"

# Epic: Decouple UIs
# Orders: 0.10.4.7

# Story: Refactor Kanban Board To Web Domain Access
# Actor: Board App
# Kind: technical
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md:591-593` | Requested (2026-11-12, non-functional, "like above but for kanban board"): the CDD Kanban follows cdd_architecture and lern_domain_driven; its backend is the MCP-generated domain objects through the TypeScript adapter, not calls of its own |
# | | `space/kanban/app/src/kanban/board/board-api.ts` | Observed: *BoardApi* is the board's own call layer, posting to `/api/...` paths it names itself |
# | | `space/kanban/app/packages/session-board/app.ts:41-60` | Observed: hand-written routes `/api/update`, `/api/claude/open`, `/api/build` beside the generated ones |
# | | `harness/.context/grill-answers.md` (Board server's own routes) | Decided (2026-11-12): `claude/open` becomes `chat.open` on *Chat* in harness/chat, and Update reuses `app.install` of the Kanban app; the board's server keeps no route of its own |
# | | `panel/apps/guidance_panel/knowledge-graph/graph/GraphClient.ts:1-6` | Observed: the Graph app's finished shape (`GraphApi implements CddApi`, the server mounting the generated routes) |
with story("Refactor Kanban Board To Web Domain Access"):
    with scenario("Every board call reaches the domain through its generated adapter"):
        pending(RUN_BY_THE_PAGE)
        with given("the cdd_architecture pattern has generated the adapters for ++Board++, ++Ticket++, ++FidelityProgress++ and ++BacklogItem++"):
            raise NotImplementedError
        with when("the Agent refactors the CDD Kanban"):
            raise NotImplementedError
        with then("every call the CDD Kanban makes to the CDD domain goes through that object's generated client"):
            raise NotImplementedError
        with and_("the board's server mounts only the generated routes for the domain"):
            raise NotImplementedError
        with and_("the CDD Kanban keeps no route or call of its own to the domain's tools"):
            raise NotImplementedError
    with scenario("A move the agent makes shows on the board without a copy kept in the page"):
        with given("the CDD Kanban shows ++checkout-flow++ in Implementation In progress"):
            self.project = SessionsProject(mocks_git=True)
            CHECKOUT_FLOW.seed_into(self.project)
            Board.load(self.project.root).placement.ticket(CHECKOUT_FLOW.name).move_to(IMPLEMENTATION)
        with when("the Agent moves ++checkout-flow++ to Implementation Done through the ticket's tools"):
            Board.load(self.project.root).placement.ticket(CHECKOUT_FLOW.name).move_to(IMPLEMENTATION, done=True)
        with then("the CDD Kanban shows ++checkout-flow++ in Implementation Done on its next read of the board"):
            shown = Board.load(self.project.root).show().placement.ticket(CHECKOUT_FLOW.name)
            expect((shown.column.name, shown.is_done)).to(equal((IMPLEMENTATION, True)))
    with scenario("A board whose cdd server is down says so instead of drawing old state"):
        pending(RUN_BY_THE_PAGE)
        with given("the CDD Kanban is open"):
            raise NotImplementedError
        with but_("the cdd server is not answering"):
            raise NotImplementedError
        with when("the CDD Kanban reads the board"):
            raise NotImplementedError
        with then("the CDD Kanban says the cdd server is not answering and how to start it"):
            raise NotImplementedError
        with and_("it shows no column as current"):
            raise NotImplementedError
