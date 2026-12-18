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
        with given("Discovery, Specification and Implementation are chosen, with the markdown and code formats on"):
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
