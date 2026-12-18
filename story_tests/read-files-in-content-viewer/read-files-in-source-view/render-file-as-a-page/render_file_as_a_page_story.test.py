from __future__ import annotations

from pathlib import Path

from expects import equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import CHECKOUT_FLOW_IN_SRC_CHECKOUT, README_FILE, README_TEXT, seed_checkout_flow
from space.kanban.story_test import refusal_of
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, given, pending, scenario, story, then, when

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# The example's notes/session.json: a session record kept in the project, outside its .sessions folder.
STRAY_SESSION_FILE = "notes/session.json"
# Scenarios only the page draws, run by the browser story test beside this one and the page's own spec.
DRAWN_BY_THE_PAGE = "only the page draws it: render-file-as-a-page.story.ui_e2e_spec.py and panel/apps/guidance_panel/content-viewer/file-rendering.spec.ts run it"

# Epic: Read Files In Source View
# Orders: 0.14.0.2

# Story: Render File As A Page
# Actor: Person
with story("Render File As A Page"):
    with scenario("Render a markdown file as the page it describes"):
        with given("checkout-flow's session holds *README.md*, which starts *# Checkout*"):
            open_board_project(self)
            seed_checkout_flow(self)
            self.project.seed_file(README_FILE, README_TEXT)
        with when("the Person views *README.md*"):
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=README_FILE))
        with then("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *Checkout* rendered as a heading, not as *# Checkout*"):
            # The session answers the markdown the page renders; render-file-as-a-page.story.ui_e2e_spec.py sees the heading.
            expect((self.opened["language"], self.opened["text"])).to(equal(("markdown", README_TEXT)))
        with and_("its Rendered toggle is pressed and its Source toggle is not"):
            # Only the page draws the toggles: render-file-as-a-page.story.ui_e2e_spec.py checks them.
            pass
        with and_("a link to a file that is not there keeps the Files app where it is, *README.md* the one open file"):
            # Only the page follows a link: render-file-as-a-page.story.ui_e2e_spec.py checks it.
            pass
    with scenario("Render each format the page can draw"):
        pending(DRAWN_BY_THE_PAGE)
        with given("checkout-flow's session holds <file>, reading <text>"):
            raise NotImplementedError
        with when("the Person views <file>"):
            raise NotImplementedError
        with then("the Files app shows <rendered>, with Source a press away"):
            raise NotImplementedError
    with scenario("Walk a generated UX mockup in its frame"):
        pending(DRAWN_BY_THE_PAGE)
        with given("checkout-flow's session holds *ordering.html*, a mockup the UX mockup fidelity wrote, with its Catalog, Cart and Cart - Saved screens, its Browse button going to the Cart, and its story module *stories/place_order.js* beside it, whose story lists the Product *Tiny Tales*"):
            raise NotImplementedError
        with when("the Person views *ordering.html*"):
            raise NotImplementedError
        with then("the Files app shows the mockup with its Site Map Explorer listing *catalog*, *cart* and *cart-saved*"):
            raise NotImplementedError
        with when("the Person presses *Browse <all>*"):
            raise NotImplementedError
        with then("the mockup shows the Cart screen"):
            raise NotImplementedError
        with when("the Person zooms the mockup in"):
            raise NotImplementedError
        with then("the mockup shows at 110%"):
            raise NotImplementedError
        with when("the Person plays the next story step"):
            raise NotImplementedError
        with then("the Catalog's Products list *Tiny Tales*"):
            raise NotImplementedError
        with but_("nothing the mockup runs reaches the Files app"):
            raise NotImplementedError
    with scenario("Show text in angle brackets that is no HTML tag"):
        pending(DRAWN_BY_THE_PAGE)
        with given("checkout-flow's session holds *domain-model.md*, with the heading *#### Cart <<Aggregate Root>> <<Entity>>* and the line *+ carts: Collection<Cart>*"):
            raise NotImplementedError
        with when("the Person views *domain-model.md*"):
            raise NotImplementedError
        with then("the Files app shows the heading *Cart <<Aggregate Root>> <<Entity>>* and the line *carts: Collection<Cart>*, as the file writes them"):
            raise NotImplementedError
        with but_("HTML the file holds in lower case, such as *<details>*, is still drawn as HTML"):
            raise NotImplementedError
    with scenario("Show a file's front matter as its facts, under no heading"):
        pending(DRAWN_BY_THE_PAGE)
        with given("*story-map.md* starts with the front matter *fidelity: [discovery]*, *artifact: [story-map]*, *format: md* between two *---* rules, then *# Story Map - Bookshop*"):
            raise NotImplementedError
        with when("the Person views *story-map.md*"):
            raise NotImplementedError
        with then("the Files app shows the three lines of front matter small above the page"):
            raise NotImplementedError
        with and_("the page's only heading reads *Story Map - Bookshop*"):
            raise NotImplementedError
    with scenario("Underline a scenario's domain terms and examples"):
        pending(DRAWN_BY_THE_PAGE)
        with given("a scenario file's step reads *\\*Given\\* the Bookshop sells ++Book++ ++Tiny Tales++*"):
            raise NotImplementedError
        with when("the Person views it"):
            raise NotImplementedError
        with then("the Files app shows *Book* and *Tiny Tales* underlined, and prints no plus sign"):
            raise NotImplementedError
    with scenario("Keep the levels of an indented tree"):
        pending(DRAWN_BY_THE_PAGE)
        with given("*bookshop-bdd-realization.md* reads *a shipment*, under it *that has been created for a paid order*, and under that a fenced call graph of two lines"):
            raise NotImplementedError
        with when("the Person views it"):
            raise NotImplementedError
        with then("the Files app shows *that has been created for a paid order* indented two spaces under *a shipment*"):
            raise NotImplementedError
        with and_("the call graph as a block indented four spaces, each of its lines on a line of its own"):
            raise NotImplementedError
    with scenario("Serve a page's files only from the project its session works in"):
        with given("a request to the Files server names *C:/Windows* as its project, a folder no session works in"):
            open_board_project(self)
            # The example's C:/Windows: a folder of its own, holding no sessions and no clone.
            self.unworked = Path(SPEC_FOLDERS.made(prefix="unworked-"))
        with when("it asks where an HTML page's files are served from"):
            self.refused = refusal_of(lambda: setattr(self, "served", Sessions.of_project(self.unworked).open_session.page_files_folder()))
        with then("it is refused, and no file of *C:/Windows* is served"):
            expect((type(self.refused).__name__, getattr(self, "served", None))).to(equal(("NoSessionWorksInError", None)))
    with scenario("Serve no page files for a session kept outside the project's .sessions folder"):
        with given("a request to the Files server names as its session *notes/session.json*, a session.json kept in the project but outside its .sessions folder"):
            open_board_project(self)
            seed_checkout_flow(self)
            self.project.seed_file(STRAY_SESSION_FILE, '{"name": "notes"}')
        with when("it asks where an HTML page's files are served from"):
            self.refused = refusal_of(lambda: setattr(self, "served", Sessions.of_project(self.project.root).with_file(STRAY_SESSION_FILE).page_files_folder()))
        with then("it is refused, saying no session *notes/session.json* is found"):
            expect((type(self.refused).__name__, getattr(self.refused, "session", None))).to(equal(("SessionNotFoundError", STRAY_SESSION_FILE)))
        with and_("no file of the project is served"):
            expect(getattr(self, "served", None)).to(equal(None))
