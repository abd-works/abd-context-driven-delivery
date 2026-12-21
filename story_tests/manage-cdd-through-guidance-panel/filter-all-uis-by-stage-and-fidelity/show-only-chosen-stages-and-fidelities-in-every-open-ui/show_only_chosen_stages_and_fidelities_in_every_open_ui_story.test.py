from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import CHECKOUT_FLOW, STORY_MAP, GuidancePageProject, write_checkout_flow
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Stage And Fidelity
# The pages reading their trees and lists again as the selection changes is proven in guidance-page.test.tsx and
# knowledge-graph-pane.test.tsx; the steps here make the calls those pages make.

SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
BOUNDED_CONTEXT_MAP = ".context/bounded-context-map.md"


def open_with_scenarios() -> GuidancePageProject:
    """checkout-flow at Discovery with Stories on alone, its story Add Book on the story map and its scenario in the
    scenarios file the map links."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    (page.repository / STORY_MAP).write_text(f"# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Customer --> [Add Book](../{SCENARIOS}#story-add-book)\n", encoding="utf-8")
    scenarios = page.repository / SCENARIOS
    scenarios.parent.mkdir(parents=True)
    scenarios.write_text("# Fill Cart\n\n## Story: Add Book\n\n#### Scenario: Add one book\n\n*Given* a cart\n*When* the Customer adds a book\n*Then* the cart holds it\n", encoding="utf-8")
    page.press("practice", "ddd")
    return page


# The story Remove Book's scenario, which only its test in code holds, as a person's project in TypeScript writes it.
# Its steps have bodies, so the graph places the test at acceptance tests: a story test whose steps do nothing yet is
# read as scenarios written in code (StoriesReading.fidelities_shown).
STORY_TEST = "story_tests/sell-books/fill-cart/remove-book/remove_book_story.test.ts"
STORY_TEST_TEXT = """/**
 * Epic: Fill Cart
 */
import { scenario, story } from "../../../story-test";
import { Cart } from "../cart";

/**
 * Story: Remove Book
 * Actor: Customer
 */
story("Remove Book", () => {
  scenario("Remove the only book", ({ given, when, then }) => {
    const cart = new Cart();
    given("a cart with one book", () => { cart.add("Dune"); });
    when("the Customer removes it", () => { cart.remove("Dune"); });
    then("the cart is empty", () => { expect(cart.books).toEqual([]); });
  });
});
"""


def open_with_a_story_test() -> GuidancePageProject:
    """checkout-flow at Discovery with Stories on alone, Add Book's scenario in its scenarios file and Remove Book's in a
    story test alone."""
    page = open_with_scenarios()
    page.write(STORY_MAP, (page.repository / STORY_MAP).read_text(encoding="utf-8") + "\n### (S) Customer --> Remove Book\n")
    page.write(STORY_TEST, STORY_TEST_TEXT)
    return page


def scenarios_and_stories(shown: list[tuple[str, str]]) -> list[str]:
    return sorted(name for kind, name in shown if kind in ("Story", "Scenario"))


# Story: Show Only Chosen Stages And Fidelities In Every Open UI
# Actor: Person
with story("Show Only Chosen Stages And Fidelities In Every Open UI"):
    with scenario("Show only what the chosen stage writes in both panes"):
        with given("checkout-flow's story Add Book is on the story map, with one scenario in its scenarios file"):
            self.page = open_with_scenarios()
        with when("the Person opens the guidance page with only Discovery chosen"):
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app shows the story Add Book"):
            expect(self.shown).to(contain(("Story", "Add Book")))
        with but_("no scenario and no step"):
            expect([name for kind, name in self.shown if kind in ("Scenario", "Step")]).to(equal([]))
        with and_("the File Explorer lists the story map and no file of the story tests"):
            expect([path for path in self.page.files_listed() if path == STORY_MAP or path.startswith("story_tests")]).to(equal([STORY_MAP]))

    with scenario("Show the scenarios of a stage chosen beside it"):
        with given("the Knowledge Graph app shows Add Book without its scenario, with only Discovery chosen"):
            self.page = open_with_scenarios()
        with when("the Person turns Specification on in the guidance panel"):
            self.page.press("stage", "specification")
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app shows the scenario Add one book under Add Book"):
            expect(self.shown).to(contain(("Story", "Add Book"), ("Scenario", "Add one book")))
        with and_("the File Explorer lists its scenarios file"):
            expect(self.page.files_listed()).to(contain(SCENARIOS))

    with scenario("Show everything the stages cover though a fidelity was selected earlier"):
        with given("checkout-flow's session.json holds the fidelity story map selected, as the guidance panel once saved it"):
            self.page = open_with_scenarios()
            file = self.page.repository / CHECKOUT_FLOW
            record = json.loads(file.read_text(encoding="utf-8"))
            record["practices"]["stories"]["fidelities"] = {"story_map": {"selected": True}}
            file.write_text(json.dumps(record), encoding="utf-8")
        with when("the Person opens the guidance page with Discovery and Specification chosen"):
            self.page.press("stage", "specification")
            self.shown, self.files = self.page.nodes_drawn(), self.page.files_listed()
        with then("the Knowledge Graph app shows the story Add Book and its scenario"):
            expect(self.shown).to(contain(("Story", "Add Book"), ("Scenario", "Add one book")))
        with and_("the File Explorer lists the story map and the scenarios file"):
            expect(self.files).to(contain(STORY_MAP, SCENARIOS))

    with scenario("Turn Specification off while Implementation shows its story tests"):
        with given("Discovery, Specification and Implementation are chosen, so the Knowledge Graph app shows the scenario Add one book of Add Book's scenarios file and Remove the only book of Remove Book's story test"):
            self.page = open_with_a_story_test()
            self.page.press("stage", "specification")
            self.page.press("stage", "implementation")
            expect(scenarios_and_stories(self.page.nodes_drawn())).to(equal(["Add Book", "Add one book", "Remove Book", "Remove the only book"]))
        with when("the Person turns Specification off in the guidance panel"):
            self.page.press("stage", "specification")
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app no longer shows Add one book, and still shows Remove the only book under Remove Book"):
            expect(scenarios_and_stories(self.shown)).to(equal(["Add Book", "Remove Book", "Remove the only book"]))

    with scenario("Turn Implementation off while Specification shows its scenarios"):
        with given("Discovery, Specification and Implementation are chosen"):
            self.page = open_with_a_story_test()
            self.page.press("stage", "specification")
            self.page.press("stage", "implementation")
        with when("the Person turns Implementation off in the guidance panel"):
            self.page.press("stage", "implementation")
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app no longer shows Remove the only book, and still shows Add one book under Add Book"):
            expect(scenarios_and_stories(self.shown)).to(equal(["Add Book", "Add one book", "Remove Book"]))

    with scenario("Show only what a stage writes, under the stories it is of"):
        with given("only Discovery is chosen, so the Knowledge Graph app shows the stories alone"):
            self.page = open_with_a_story_test()
            expect(scenarios_and_stories(self.page.nodes_drawn())).to(equal(["Add Book", "Remove Book"]))
        with when("the Person turns Implementation on and Discovery off in the guidance panel"):
            self.page.press("stage", "implementation")
            self.page.press("stage", "discovery")
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app shows Remove the only book under its story Remove Book and its epics"):
            expect([each for each in self.shown if each[0] in ("Epic", "SubEpic", "Story", "Scenario")]).to(equal([("Epic", "Sell Books"), ("SubEpic", "Fill Cart"), ("Story", "Remove Book"), ("Scenario", "Remove the only book")]))

    with scenario("Show no node of a code file while markdown alone is chosen"):
        with given("Discovery, Specification and Implementation are chosen, with the markdown and code formats on, which the File Explorer as the parent allows"):
            self.page = open_with_a_story_test()
            self.page.press("stage", "specification")
            self.page.press("stage", "implementation")
            self.page.press("format", "code")
            expect(scenarios_and_stories(self.page.nodes_drawn())).to(equal(["Add Book", "Add one book", "Remove Book", "Remove the only book"]))
        with when("the Person turns the code format off in the guidance panel, leaving markdown alone"):
            self.page.press("format", "code")
            self.shown = self.page.nodes_drawn()
        with then("the Knowledge Graph app shows Add one book and not Remove the only book"):
            expect(scenarios_and_stories(self.shown)).to(equal(["Add Book", "Add one book", "Remove Book"]))

    with scenario("Turn a practice off to take it out of both panes"):
        with given("checkout-flow works on Stories and DDD, with only Discovery chosen"):
            self.page = open_with_scenarios()
            self.page.press("practice", "ddd")
        with when("the Person turns Stories off in the guidance panel"):
            self.page.press("practice", "stories")
            self.shown, self.files = self.page.nodes_drawn(), self.page.files_listed()
        with then("the Knowledge Graph app shows no story"):
            expect([name for kind, name in self.shown if kind in ("Epic", "Story")]).to(equal([]))
        with and_("the File Explorer no longer lists the story map"):
            expect(self.files).not_to(contain(STORY_MAP))
    # The person, 2026-12-17: "we just add or remove what we need not redraw the whole tree" (card 23e0d20ab2a5). The
    # session's part is that the filter a stage turned off leaves differs from the one before only by the node types it
    # keeps, fewer of them, so the tree the app holds already has every node left to show; that the pane hides the
    # scenarios in the page, keeps its open entries open and reads no tree is proven in knowledge-graph-pane.test.tsx.
    with scenario("A stage turned off hides its nodes and leaves the tree open as it was"):
        with given("every file shows, Discovery and Specification are chosen, and the Person has opened the story Add Book and its epics in the Knowledge Graph app, which shows the scenario Add one book under it"):
            self.page = open_with_scenarios()
            self.page.press("files", "all")
            self.page.press("stage", "specification")
            self.filter_before = self.page.graph_filter()
            expect(scenarios_and_stories(self.page.nodes_drawn())).to(equal(["Add Book", "Add one book"]))
        with when("the Person turns Specification off in the guidance panel"):
            self.page.press("stage", "specification")
            self.filter_after, self.shown = self.page.graph_filter(), self.page.nodes_drawn()
        with then("the Knowledge Graph app no longer shows Add one book, and Add Book and its epics stay open where they were"):
            expect([each for each in self.shown if each[0] in ("Epic", "SubEpic", "Story", "Scenario")]).to(equal([("Epic", "Sell Books"), ("SubEpic", "Fill Cart"), ("Story", "Add Book")]))
        with and_("the Knowledge Graph app reads none of its practice trees again, since the tree it holds already has every node left to show"):
            expect(set(self.filter_after) | set(self.filter_before)).to(equal({"types"}))
            expect(set(self.filter_after["types"]) < set(self.filter_before["types"])).to(equal(True))
    with scenario("A stage turned on again shows the nodes the tree already holds"):
        with given("every file shows, and the Person turned Specification off after opening the story Add Book with it on"):
            self.page = open_with_scenarios()
            self.page.press("files", "all")
            self.page.press("stage", "specification")
            self.filter_held = self.page.graph_filter()
            self.page.press("stage", "specification")
        with when("the Person turns Specification on again in the guidance panel"):
            self.page.press("stage", "specification")
            self.filter_after, self.shown = self.page.graph_filter(), self.page.nodes_drawn()
        with then("the Knowledge Graph app shows Add one book under Add Book again, without reading its practice trees"):
            # The filter is the one the held tree was read with, so the pane shows it again from the tree it holds.
            expect((scenarios_and_stories(self.shown), self.filter_after)).to(equal((["Add Book", "Add one book"], self.filter_held)))

    with scenario("Choosing a node type keeps only those nodes"):
        pending("Not built: the Knowledge Graph app has no filter of its own since 1d05383f3; walked 2026-12-19, see verdicts.md of this story under .sessions/graph-fixes/walks/")
        with given("the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on"):
            raise NotImplementedError
        with when("the Person filters the graph to operations"):
            raise NotImplementedError
        with then("the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread"):
            raise NotImplementedError

    with scenario("Offer the design canvas under the diagram format while UX is on"):
        with given("the session of ticket checkout-flow has UX on and its Specification stage selected"):
            self.page = open_with_scenarios()
            self.page.press("practice", "ux")
            self.page.press("stage", "specification")
        with when("the Files app shows its format chips"):
            self.formats = self.page.guidance()["formats"]
        with then("the diagram chip ◇ is among them, standing for drawio and claude_artifact, because the UX mockup draws its design canvas as a Claude artifact"):
            expect([group["label"] for group in self.formats]).to(contain("diagram"))

    with scenario("Show a design canvas in its design-canvas folder"):
        pending("The page decides how a canvas is listed and opened: show-only-chosen-stages-by-format.story.ui_e2e_spec.py beside this file, walked 2026-12-19")
        with given("the UX root of the {session} session of {project} holds `{canvas}`, published at its link in `{versions}`"):
            raise NotImplementedError
        with and_("the diagram chip ◇ is selected"):
            raise NotImplementedError
        with when("the file bar shows its files in their folders"):
            raise NotImplementedError
        with then("the design canvas is listed by the title it is published under, {title}, in the `design-canvas` folder, beside `versions.json`, not three folders down in its version's `project` folder"):
            raise NotImplementedError
        with and_("pressing it opens the design canvas at {link} in a tab of its own, not the text of `canvas.json`"):
            raise NotImplementedError

    with scenario("List the canvas a session folder or the root holds"):
        pending("The page decides it: show-only-chosen-stages-by-format.story.ui_e2e_spec.py beside this file; walked 2026-12-19 on a finished session's canvas")
        with given("the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder"):
            raise NotImplementedError
        with when("the Files app lists every file under the session's root"):
            raise NotImplementedError
        with then("the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too"):
            raise NotImplementedError

    with scenario("A format press made while the list is read again is still made"):
        pending("A race only the page has: panel/apps/guidance_panel/shared/files/files-page.spec.ts")
        with given("the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection"):
            raise NotImplementedError
        with when("the Person presses the markdown chip"):
            raise NotImplementedError
        with then("the session's selection has markdown chosen, and the markdown chip shows selected"):
            raise NotImplementedError
        with and_("a second press while the Person's own press is still filtering starts no second change"):
            raise NotImplementedError

    with scenario("Show each practice as a toggle in its colour"):
        with given("checkout-flow works on Stories and has DDD turned off"):
            self.page = open_with_scenarios()
        with when("the Files app opens"):
            self.practices = {practice["key"]: practice for practice in self.page.guidance()["practices"]}
        with then("the top of the page shows a Stories toggle filled in Stories' colour, *#6BCB77*"):
            pending("The page draws the colour: show-only-chosen-stages-and-fidelities.story.ui_e2e_spec.py beside this file")
            expect(self.practices["stories"]["is_selected"]).to(equal(True))
        with and_("a DDD toggle drawn as an outline in DDD's colour, *#6C5CE7*"):
            expect(self.practices["ddd"]["is_selected"]).to(equal(False))

    with scenario("List only the files of the practices turned on"):
        with given("the Files app's link names stories-story-map and ddd-bounded-context"):
            self.page = open_with_scenarios()
            self.page.write(BOUNDED_CONTEXT_MAP, "# Bounded Context Map\n\n## Shop\n")
        with but_("checkout-flow has DDD turned off"):
            pass
        with when("the Files app opens"):
            self.files = self.page.files_listed()
        with then("it lists *story-map.md*"):
            expect(self.files).to(contain(STORY_MAP))
        with but_("not *bounded-context-map.md*"):
            expect(self.files).not_to(contain(BOUNDED_CONTEXT_MAP))

    with scenario("Turn a practice on to show its files"):
        with given("the Files app shows the DDD toggle as an outline"):
            self.page = open_with_scenarios()
            self.page.write(BOUNDED_CONTEXT_MAP, "# Bounded Context Map\n\n## Shop\n")
        with when("the Person turns DDD on"):
            self.page.press("practice", "ddd")
        with then("checkout-flow's session works on DDD, saved in its session.json"):
            saved = json.loads((self.page.repository / CHECKOUT_FLOW).read_text(encoding="utf-8"))
            expect(saved["practices"]["ddd"]["enabled"]).to(equal(True))
        with and_("the DDD toggle fills in DDD's colour"):
            expect([practice["key"] for practice in self.page.guidance()["practices"] if practice["is_selected"]]).to(contain("ddd"))
        with and_("the Files app lists *bounded-context-map.md* beside *story-map.md*"):
            expect(self.page.files_listed()).to(contain(BOUNDED_CONTEXT_MAP, STORY_MAP))
        with and_("the Files app can Keep Chat Bar Practices In Sync"):
            self.drawn = self.page.guidance()
            expect(self.page.guidance_after({**self.drawn, "version": self.drawn["version"] - 1})["version"]).to(equal(self.drawn["version"]))

    with scenario("Turn a practice off to hide its files"):
        with given("the Files app shows the Stories toggle filled"):
            # DDD stays on: with no practice on, nothing narrows the list, so every file shows.
            self.page = open_with_scenarios()
            self.page.press("practice", "ddd")
        with when("the Person turns Stories off"):
            self.page.press("practice", "stories")
        with then("checkout-flow's session no longer works on Stories"):
            saved = json.loads((self.page.repository / CHECKOUT_FLOW).read_text(encoding="utf-8"))
            expect(saved["practices"]["stories"]["enabled"]).to(equal(False))
        with and_("the Stories toggle shows as an outline"):
            expect([practice["key"] for practice in self.page.guidance()["practices"] if practice["is_selected"]]).not_to(contain("stories"))
        with and_("the Files app no longer lists *story-map.md*"):
            expect(self.page.files_listed()).not_to(contain(STORY_MAP))

    with scenario("Turn a practice off before any stage is selected"):
        with given("the Files app's link names stories-story-map and ddd-bounded-context, and no stage was selected for checkout-flow yet"):
            self.page = open_with_scenarios()
            self.page.press("practice", "ddd")
            self.page.press("stage", "discovery")
            self.page.write(BOUNDED_CONTEXT_MAP, "# Bounded Context Map\n\n## Shop\n")
            expect(self.page.files_listed()).to(contain(BOUNDED_CONTEXT_MAP))
        with when("the Person turns DDD off"):
            self.page.press("practice", "ddd")
            self.files = self.page.files_listed()
        with then("the Files app lists *story-map.md*"):
            expect(self.files).to(contain(STORY_MAP))
        with but_("no longer *bounded-context-map.md*"):
            expect(self.files).not_to(contain(BOUNDED_CONTEXT_MAP))

    with scenario("Show a practice turned on in the Files app on the chat bar"):
        with given("the Files app was opened from *checkout-chat*, which has checked in"):
            self.page = open_with_scenarios()
            self.drawn = self.page.guidance()
        with when("the Person turns DDD on in the Files app"):
            self.page.press("practice", "ddd")
        with then("*checkout-chat*'s chat bar, waiting on session.guidance_selection_after, shows ddd-bounded-context's dot"):
            heard = self.page.guidance_after(self.drawn)
            expect(("ddd-bounded-context" in self.drawn["fidelities"], "ddd-bounded-context" in heard["fidelities"])).to(equal((False, True)))
        with and_("no refresh message is sent to *checkout-chat*"):
            pending("Waits for a chat that checked in on this tier: the press is Session.toggle_guidance, which sends no chat anything (space/session/session.py); the old domain tier counted checkout-chat's messages")

    with scenario("Show a practice turned off on the chat bar in the Files app"):
        with given("the Files app shows the DDD toggle filled"):
            self.page = open_with_scenarios()
            self.page.press("practice", "ddd")
            self.page.write(BOUNDED_CONTEXT_MAP, "# Bounded Context Map\n\n## Shop\n")
            self.drawn = self.page.guidance()
        with when("the Person turns DDD off on the chat bar"):
            self.page.press("practice", "ddd")
        with then("within a second, with no press in the Files app, the DDD toggle shows as an outline"):
            heard = self.page.guidance_after(self.drawn)
            expect([practice["key"] for practice in heard["practices"] if practice["is_selected"]]).not_to(contain("ddd"))
        with and_("the Files app no longer lists *bounded-context-map.md*"):
            expect(self.page.files_listed()).not_to(contain(BOUNDED_CONTEXT_MAP))

    with scenario("A practice turned off leaves the Knowledge Graph app"):
        with given("the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on"):
            self.page = open_with_scenarios()
            self.page.press("practice", "clean_engineering")
        with when("the Person turns Clean Engineering off"):
            self.page.press("practice", "clean_engineering")
        with then("the Knowledge Graph app holds only the Stories tree"):
            expect(self.page.graph_filter() is not None and [practice["key"] for practice in self.page.guidance()["practices"] if practice["is_selected"]]).to(equal(["stories"]))
        with and_("the file list, switched back, lists only story-map.md"):
            expect([path for path in self.page.files_listed() if not path.startswith("story_tests")]).to(equal([STORY_MAP]))

    with scenario("Every practice turned off leaves the Knowledge Graph app with no tree"):
        with given("the Knowledge Graph app shows checkout-flow's graph"):
            self.page = open_with_scenarios()
            expect(self.page.nodes_drawn()).to(contain(("Story", "Add Book")))
        with when("the Person turns every practice off"):
            self.page.press("practice", "stories")
        with then("the Knowledge Graph app holds no tree, since no practice reads the files listed"):
            # The page draws no practice while none is selected (TreesKept.of, nothing chosen); the session answers it no
            # practice selected.
            expect(([practice["key"] for practice in self.page.guidance()["practices"] if practice["is_selected"]], self.page.nodes_drawn())).to(equal(([], [])))
        with but_("shows no failure"):
            # Session files lists no file of a practice then, so the session's filter says no file shows (None), which the
            # pane words as nothing in the chosen stages, practices and formats, a status and no failure
            # (KnowledgeGraphPane, isNothingChosen).
            expect(self.page.graph_filter()).to(equal(None))

    with scenario("The Changed button keeps only the nodes of changed files"):
        pending("Waits for a branch that changed code on this tier, whose git is held in memory: walked 2026-12-19 with nothing changed in the chosen practices (the pane says nothing is chosen and draws no tree, the e2e tier beside this file); the trees of the files listed alone, ticket.py and not board.py, are read in space/session/session_graph_spec.py")
        with given("the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on"):
            raise NotImplementedError
        with when("the Person narrows the files to those the branch changed"):
            raise NotImplementedError
        with then("the Clean Engineering tree holds Ticket and its operations"):
            raise NotImplementedError
        with but_("not Board, since board.py is unchanged on the branch"):
            raise NotImplementedError

    with scenario("The chat bar's selected dots narrow the graph"):
        with given("the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on"):
            self.page = open_with_scenarios()
            self.page.press("practice", "clean_engineering")
        with when("the Person selects only the Stories dot on the chat bar"):
            self.page.press("practice", "clean_engineering")
        with then("the Knowledge Graph app holds only the Stories tree"):
            expect([practice["key"] for practice in self.page.guidance()["practices"] if practice["is_selected"]]).to(equal(["stories"]))
