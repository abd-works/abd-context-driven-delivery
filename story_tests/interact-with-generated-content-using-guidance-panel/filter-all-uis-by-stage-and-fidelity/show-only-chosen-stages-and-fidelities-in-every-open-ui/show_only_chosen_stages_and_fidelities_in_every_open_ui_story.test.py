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
