from __future__ import annotations

from expects import contain, equal, expect

from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_of
from space.kanban.board import Board
from space.kanban.board_app import STORY_UI_APP
from space.kanban.editor_apps_examples import PRACTICE_ROWS, SEARCH_ORDERS, row_shown
from space.kanban.knowledge_graph_examples import BILLING_REPORT, CHECKOUT_FLOW, epics_shown
from space.kanban.session_board_examples import SessionsProject
from story_test import and_, but_, given, pending, scenario, story, then, when

# Epic: Interact With Generated Content Using Guidance Panel
# Sub-epic: Open UIs And Keep CDD Running
# Map: ../../../../.context/story-map.md
# Scenarios: open_any_ui_story.test.md
# The knowledge graph a ticket's graph widget opens, and the board's practice rows, on the sessions and the board
# themselves (SessionsProject, a throwaway project whose git is mocked). The whiteboard scenarios are what the File
# Explorer lists and opens, so their proof is the page's: open-any-ui.story.ui_e2e_spec.py beside this file, and
# panel/apps/guidance_panel/shared/files/file-bar.spec.ts and files-page.spec.ts; what the session answers for them is
# proven by harness/whiteboard/whiteboard_spec.py and space/session/practices/practice_session_output_spec.py.
# Model: harness/.context/editor-apps/.context/editor-apps-model.md.

with story("Open Any UI"):
    with scenario("Open a whiteboard's board in Claude"):
        pending("The File Explorer decides it: open-any-ui.story.ui_e2e_spec.py and files-page.spec.ts")
        with given("the {session} session of {project} holds `{whiteboard}`, and the file keeps its board's address"):
            raise NotImplementedError
        with and_("the diagram chip ◇ is selected"):
            raise NotImplementedError
        with when("the file bar lists the Stories story map's files"):
            raise NotImplementedError
        with then("the File Explorer lists the file {whiteboard}, as it lists any other file"):
            raise NotImplementedError
        with when("the Person presses story-map.whiteboard"):
            raise NotImplementedError
        with then("{board} opens in Claude's artifact panel"):
            raise NotImplementedError
        with but_("the text of {whiteboard} does not open"):
            raise NotImplementedError

    with scenario("A whiteboard not on a board yet"):
        pending("The File Explorer decides it: file-bar.spec.ts")
        with given("`.context/story-map.whiteboard` was never published, so no address is kept for it"):
            raise NotImplementedError
        with when("the file bar lists the Stories story map's files"):
            raise NotImplementedError
        with then("the File Explorer lists story-map.md and story-map.drawio"):
            raise NotImplementedError
        with but_("not story-map.whiteboard, since it has no board to open"):
            raise NotImplementedError

    with scenario("Open the board from every session file"):
        pending("The File Explorer decides it: open-any-ui.story.ui_e2e_spec.py and files-page.spec.ts")
        with given("the board's address is kept for `.context/story-map.whiteboard`"):
            raise NotImplementedError
        with when("the Files app lists every file under the session's root"):
            raise NotImplementedError
        with then("the File Explorer lists the file story-map.whiteboard there too"):
            raise NotImplementedError
        with when("the Person presses it"):
            raise NotImplementedError
        with then("the story map's board opens in Claude's artifact panel"):
            raise NotImplementedError

    with scenario("The story-map row's editor widget opens the Story UI editor on the ticket's stories"):
        # The Story UI's Ticket scope narrows the map to the stories the session links by path (OpenedStoryMap.in_scope,
        # story_ui/toolbar.tsx), which no story test reaches yet; the row's widget naming the Story UI is proven by the
        # outline below.
        pending("The Story UI's Ticket scope is the page's; no tier of this story reaches it yet")
        with given("++checkout-flow++'s session names Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar"):
            raise NotImplementedError
        with and_("its ++Stories story map++ row shows .context/story-map.md"):
            raise NotImplementedError
        with when("the Person opens the Story UI editor from the ++Stories story map++ row's editor widget"):
            raise NotImplementedError
        with then("the Story UI editor opens on .context/story-map.md"):
            raise NotImplementedError
        with and_("it shows Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar under Integrate Practice Content Editor Apps In Chat Bar"):
            raise NotImplementedError
        with and_("it shows no other story of the map"):
            raise NotImplementedError

    with scenario("The person turns the ticket's scope off to see the whole map"):
        pending("The Story UI's Ticket scope is the page's; no tier of this story reaches it yet")
        with given("the Story UI editor is open on ++checkout-flow++'s story map, showing the ticket's stories"):
            raise NotImplementedError
        with when("the Person turns Ticket scope off"):
            raise NotImplementedError
        with then("the Story UI editor shows every story of the map"):
            raise NotImplementedError
        with and_("a session that names no story shows the whole map with no Ticket scope toggle"):
            raise NotImplementedError

    with scenario("Only the Stories story-map row carries the editor widget"):
        with given("++checkout-flow++'s card is open on the board"):
            self.project = SessionsProject(mocks_git=True)
            CHECKOUT_FLOW.seed_into(self.project)
        with when("the Person looks at the ++${practice row}++ row"):
            board = Board.load(self.project.root)
            self.editors = {row.name: row_shown(board, row).editor for row in PRACTICE_ROWS}
        with then("the row shows ${editor widget}"):
            expect(self.editors).to(equal({row.name: STORY_UI_APP if row.has_editor else None for row in PRACTICE_ROWS}))

    with scenario("A backlog item without a session has no editor widget"):
        with given("++search-orders++ is in the Backlog"):
            self.project = SessionsProject(mocks_git=True)
            self.project.seed_backlog_file(SEARCH_ORDERS)
        with but_("++search-orders++ has no session yet"):
            self.item = Board.load(self.project.root).reads.backlog_item_called(SEARCH_ORDERS.heading)
        with when("the Person looks at ++search-orders++ on the board"):
            self.shown = data_of(self.item)
        with then("++search-orders++ shows no practice rows and no editor widget"):
            expect(sorted({"progress", "editor"} & set(self.shown))).to(equal([]))

    with scenario("The ticket's graph widget shows the ticket's areas of the graph"):
        with given("++checkout-flow++'s primary area of change is the epic Move Work Forward From Chat Bar"):
            self.project = SessionsProject(mocks_git=True)
            CHECKOUT_FLOW.seed_into(self.project)
        with and_("++billing-report++, another ticket on the same board, works on the epic Report Billing of the same story map"):
            BILLING_REPORT.seed_into(self.project)
        with when("the Person opens the knowledge graph from ++checkout-flow++'s graph widget"):
            self.graph = Board.load(self.project.root).placement.ticket(CHECKOUT_FLOW.name).session.graph
            self.graph.load_practice_roots(ToolCall(project=self.project.root))
        with then("the Graph app's Stories tree shows the epic Move Work Forward From Chat Bar"):
            expect(epics_shown(self.graph)).to(contain(CHECKOUT_FLOW.epic))
        with and_("it shows no node of Report Billing, which is outside ++checkout-flow++'s areas"):
            expect(epics_shown(self.graph)).to(equal([CHECKOUT_FLOW.epic]))

    with scenario("Another ticket's graph widget shows that ticket's areas of the graph"):
        with given("the knowledge graph is open on ++checkout-flow++'s areas"):
            self.project = SessionsProject(mocks_git=True)
            CHECKOUT_FLOW.seed_into(self.project)
            BILLING_REPORT.seed_into(self.project)
            Board.load(self.project.root).placement.ticket(CHECKOUT_FLOW.name).session.graph.load_practice_roots(ToolCall(project=self.project.root))
        with when("the Person opens the knowledge graph from ++billing-report++'s graph widget"):
            self.graph = Board.load(self.project.root).placement.ticket(BILLING_REPORT.name).session.graph
            self.graph.load_practice_roots(ToolCall(project=self.project.root))
        with then("the Graph app's Stories tree shows the epic Report Billing"):
            expect(epics_shown(self.graph)).to(contain(BILLING_REPORT.epic))
        with and_("it shows no node of Move Work Forward From Chat Bar, which is outside ++billing-report++'s areas"):
            expect(epics_shown(self.graph)).to(equal([BILLING_REPORT.epic]))

    with scenario("The explorer plays the active ticket's stories on their design canvas screens"):
        pending("The story explorer is drawn by Python on the UX practice's design canvas; no tier of this story reaches it yet")
        with given("++checkout-flow++ is the active ticket"):
            raise NotImplementedError
        with and_("its story map shows Screen frames, with Activate Ticket on the CDD Kanban design canvas screen"):
            raise NotImplementedError
        with when("the Person explores ++checkout-flow++'s stories from its story map"):
            raise NotImplementedError
        with then("the story explorer opens below the story map on Activate Ticket"):
            raise NotImplementedError
        with and_("its frame shows the CDD Kanban design canvas screen"):
            raise NotImplementedError

    with scenario("Another ticket's explorer plays that ticket's stories"):
        pending("The story explorer is drawn by Python on the UX practice's design canvas; no tier of this story reaches it yet")
        with given("the story explorer is open on ++checkout-flow++'s Activate Ticket"):
            raise NotImplementedError
        with when("the Person makes ++billing-report++ the active ticket"):
            raise NotImplementedError
        with then("the story explorer closes"):
            raise NotImplementedError
        with and_("++billing-report++'s story map shows in its place"):
            raise NotImplementedError
