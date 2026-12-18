from __future__ import annotations

from expects import equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import CHECKOUT_FLOW_IN_SRC_CHECKOUT, ORDER_FILE, PLACE_LINES, seed_checkout_flow
from story_test import and_, given, pending, scenario, story, then, when

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Scenarios only the page shows, run by the browser story test beside this one.
SHOWN_BY_THE_PAGE = "only the page shows it: view-file-in-source-view.story.ui_e2e_spec.py runs it"
# Scenarios the page alone draws, which no browser story test runs yet.
DRAWN_BY_THE_PAGE_ONLY = "only the page draws it, in panel/apps/guidance_panel/content-viewer; no Python operation decides it"
# Scenarios whose session answer is proved by the session's own specs, and whose page by the browser story test.
SESSION_SPECS_AND_PAGE = "the session's answer is proved by space/session/session_graph_spec.py and space/session/files/file_manager_spec.py, the page by view-file-in-source-view.story.ui_e2e_spec.py"

# Epic: Read Files In Source View
# Orders: 0.14.0.1

# Story: View File In Source View
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("View File In Source View"):
    with scenario("Show a code file in the viewer with its lines numbered"):
        with given("checkout-flow's session holds *order.py*"):
            open_board_project(self)
            seed_checkout_flow(self)
        with when("the Person views *order.py*"):
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))
        with then("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* in the source view as Python, with line 12 reading *def place(self, cart: Cart) -> Order:*"):
            expect((self.opened["language"], self.opened["text"].splitlines()[11])).to(equal(("python", PLACE_LINES[0])))
        with and_("the source view is read-only"):
            # Only the page draws the source view read-only (content-viewer/file-source-view.tsx); no Python answer decides it.
            pass
        with and_("the Person can Add Comment To File Selection from there"):
            # Add Comment To File Selection's own story test proves the comment; only the page offers it here.
            pass
    with scenario("Show the source before its folds"):
        pending(SHOWN_BY_THE_PAGE)
        with given("checkout-flow's session has no saved graph"):
            raise NotImplementedError
        with when("the Person views *board.py*"):
            raise NotImplementedError
        with then("the source view shows *board.py* within 3 seconds, its source asked for before its folds"):
            raise NotImplementedError
        with and_("it says it is reading the folds of *board.py* from the session's graph until they arrive, then folds the file"):
            raise NotImplementedError
    with scenario("Switch a rendered file to its source and back"):
        pending(SHOWN_BY_THE_PAGE)
        with given("the Files app shows *README.md* rendered"):
            raise NotImplementedError
        with when("the Person presses Source"):
            raise NotImplementedError
        with then("the source view shows *README.md*'s text, its first line reading *# Checkout*, with Wrap lines beside the toggle"):
            raise NotImplementedError
        with when("the Person presses Rendered"):
            raise NotImplementedError
        with then("the Files app shows *Checkout* as a heading again"):
            raise NotImplementedError
    with scenario("Open a rendered file as source at a violation's lines"):
        pending(DRAWN_BY_THE_PAGE_ONLY)
        with given("the violations panel lists a broken rule on line 31 of *.context/story-map.md*"):
            raise NotImplementedError
        with when("the Person opens that violation"):
            raise NotImplementedError
        with then("*story-map.md* opens in the source view with line 31 marked, and Rendered a press away"):
            raise NotImplementedError
    with scenario("Show only the source view for a file with no rendered form"):
        pending(SHOWN_BY_THE_PAGE)
        with given("checkout-flow's session holds *order.py*"):
            raise NotImplementedError
        with when("the Person views *order.py*"):
            raise NotImplementedError
        with then("the Files app shows it in the source view, with no Rendered or Source toggle"):
            raise NotImplementedError
    with scenario("A file from an older server lane opens without callouts"):
        pending(DRAWN_BY_THE_PAGE_ONLY)
        with given("checkout-flow's session holds *order.py*, and the cdd server the page reaches answers *order.py* with its text but without callouts, steps or violations"):
            raise NotImplementedError
        with when("the Person views *order.py*"):
            raise NotImplementedError
        with then("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* in the source view, with no callout and no broken rule"):
            raise NotImplementedError
        with and_("a server answer that is no file at all, such as the text of a call it cannot run, is shown and told as *order.py* not opening, and the page keeps working"):
            raise NotImplementedError
    with scenario("Say so when a listed file is gone"):
        pending(SESSION_SPECS_AND_PAGE)
        with given("the file bar lists *src/order.py*, and *order.py* was deleted on disk since the page listed it"):
            raise NotImplementedError
        with when("the Person views *order.py*"):
            raise NotImplementedError
        with then("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) says *src/order.py* did not open because nothing is at that path, naming the path and the project it was read from"):
            raise NotImplementedError
        with and_("shows no editor for it, so nothing can be saved over it"):
            raise NotImplementedError
    with scenario("Refuse a file longer than the viewer shows"):
        pending(SESSION_SPECS_AND_PAGE)
        with given("the file bar lists *src/big.py*, which has 90,000 lines"):
            raise NotImplementedError
        with when("the Person views *big.py*"):
            raise NotImplementedError
        with then("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) says *src/big.py* did not open, naming its lines and the most the viewer shows"):
            raise NotImplementedError
        with and_("the next file the Person views opens as before"):
            raise NotImplementedError
    with scenario("Show another project's code file, not the checkout's"):
        pending(SHOWN_BY_THE_PAGE)
        with given("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) is opened on ++another project++, whose checkout-flow session holds *space/kanban/ticket.py*, as the CDD checkout also does"):
            raise NotImplementedError
        with when("the Person views *ticket.py*"):
            raise NotImplementedError
        with then("the source view shows that project's *ticket.py*, its first line reading *class Ticket:*, not the CDD checkout's"):
            raise NotImplementedError
