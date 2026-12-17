from __future__ import annotations

import copy

from expects import contain, equal, expect

from cdd_guidance.practices.stories.model.fixtures.pack_orders_project import PACK_ORDERS_FILES, StoryTestProject
from cdd_guidance.practices.stories.model.story_part_files import files_read_from
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from story_test import and_, given, scenario, story, then, when

# The Pack Orders project (cdd_guidance/practices/stories/model/fixtures/pack_orders_project.py), written once in each
# format the outline's table names, as story_test_behaviours_spec.py reads it. Each scenario writes its own copy, since a
# scenario's folders go when it ends, and the spec's cached copies (pack_orders_in) would then name a folder that is gone.
FORMATS = {"Python story tests": "python", "TypeScript story tests": "typescript", "JavaScript story tests": "javascript", "markdown scenarios": "markdown"}
PACK = "Pack a paid order"
REFUSE = "Refuse to pack an unpaid order"
CANCEL = "Cancel a paid order"
SHOWN = "Show a packed order"
PACK_STEPS = [
    ("Given", "given the Shop keeps Order paid order", []),
    ("When", "when the Shop Clerk packs the Order", []),
    ("Then", "then the Order paid order has status packed", []),
]
SUB_EPIC = "story_tests/fulfil-order/pack-orders"
PRACTICES = ["stories", "clean_engineering"]

# The story Place Order, its scenarios file and its page-tier story test, as graph_story_map_spec.py reads them ("a
# story map read with a page-tier story test in its story's folder").
PLACE_ORDER_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
PLACE_ORDER_FOLDER = "story_tests/sell-books/take-orders/place-order"
PLACE_ORDER_SCENARIOS_FILE = f"{PLACE_ORDER_FOLDER}/place_order_story.test.md"
PLACE_ORDER_SCENARIOS = """## Story: Place Order

#### Scenario: Order one book

*Given* a basket with no book
*When* the Customer adds one book
*Then* the basket holds one book
"""
PAGE_TEST_FILE = f"{PLACE_ORDER_FOLDER}/place-order.story.ui.test.tsx"
PAGE_TEST = """import { describe, expect, it } from 'vitest'

describe('Place Order', () => {
  describe('Order one book', () => {
    it('Given a basket with no book', () => {
      basket = new Basket()
    })
    it('When the Customer adds one book', () => {
      basket.add(BOOK)
    })
    it('Then the basket holds one book', () => {
      expect(basket.count).toBe(1)
    })
  })
})
"""


def _with_graph(project, graph: Graph):
    """The project's questions asked of graph, the When's own read of its files, leaving the shared project as it was."""
    read = copy.copy(project)
    read.graph = graph
    read.stories = graph.practices.named("stories").reading.in_graph
    return read


def _place_order_scenarios(fixture) -> list:
    return [node for node in fixture.practice.reading.in_graph.nodes("Scenario") if node.parent is not None and node.parent.name == "Place Order"]


# Epic: Read Story And Spec Trees From Source
# Orders: 0.11.5.1.3

# Story: Read Story Files In Any Language
# Actor: Knowledge Graph
with story("Read Story Files In Any Language"):
    with scenario("Give the same graph whichever format the story files are written in"):
        with given("the Pack Orders project holds the stories Pack Order and Cancel Order written as <format>"):
            self.written = {shown: StoryTestProject(format_name, PACK_ORDERS_FILES[format_name]) for shown, format_name in FORMATS.items()}
        with when("the Knowledge Graph reads the whole project for Stories and Clean Engineering"):
            self.projects = {}
            for shown, project in self.written.items():
                graph = Graph()
                graph.load_files(str(project.root), PRACTICES, ["."])
                self.projects[shown] = _with_graph(project, graph)
        with then("the sub-epic Pack Orders holds Pack Order and Cancel Order, in the map's order"):
            expect({shown: project.story_names("Pack Orders") for shown, project in self.projects.items()}).to(equal({shown: ["Pack Order", "Cancel Order"] for shown in FORMATS}))
        with and_("each story holds its scenarios, with their Given, When and Then in order"):
            held = {shown: (project.scenario_names("Pack Order")[:2], project.scenario_names("Cancel Order"), project.steps(PACK)) for shown, project in self.projects.items()}
            expect(held).to(equal({shown: ([PACK, REFUSE], [CANCEL], PACK_STEPS) for shown in FORMATS}))
        with and_("each Then observes the example its Given names"):
            observed = {shown: project.observed_by(PACK, "then the Order paid order has status packed") for shown, project in self.projects.items()}
            expect(observed).to(equal({shown: ["paid order"] for shown in FORMATS}))
    with scenario("Read a JavaScript shared story file and screen spec as the TypeScript ones are read"):
        with given("the Pack Orders project holds `pack-orders.story.shared.js` with the scenario Cancel a paid order, and `pack-orders.story.ui.spec.js` with the test Show a packed order"):
            files = PACK_ORDERS_FILES["javascript"]
            expect((CANCEL in files[f"{SUB_EPIC}/pack-orders.story.shared.js"], SHOWN in files[f"{SUB_EPIC}/pack-orders.story.ui.spec.js"])).to(equal((True, True)))
            self.written = StoryTestProject("javascript", files)
        with when("the Knowledge Graph reads the whole project for Stories and Clean Engineering"):
            graph = Graph()
            graph.load_files(str(self.written.root), PRACTICES, ["."])
            self.project = _with_graph(self.written, graph)
        with then("the story Cancel Order holds the scenario Cancel a paid order, whose When invokes `Order.cancel`"):
            expect(self.project.scenario_names("Cancel Order")).to(equal([CANCEL]))
            expect(self.project.invoked_by(CANCEL, "when the Shop Clerk cancels the Order")).to(contain("Order.cancel"))
        with and_("the story Pack Order holds the scenario Show a packed order, its seed read as a Given, its actions as a When and its check as a Then"):
            expect(self.project.scenario_names("Pack Order")).to(contain(SHOWN))
            expect([kind for kind, _, _ in self.project.steps(SHOWN)]).to(equal(["Given", "When", "Then"]))
    with scenario("Read JavaScript story tests as the map where no story map names their epics"):
        with given("the Pack Orders project holds no story map, and its JavaScript story tests sit under its `tests` folder"):
            under_tests = {file.replace("story_tests/", "tests/", 1): text for file, text in PACK_ORDERS_FILES["javascript"].items()}
            self.written = StoryTestProject("javascript", under_tests, story_map="")
            expect(([file for file in self.written.files if file.startswith(".context/")], all(file.startswith("tests/") or file.startswith("src/") for file in self.written.files))).to(equal(([], True)))
        with when("the Knowledge Graph reads the whole project for Stories and Clean Engineering"):
            graph = Graph()
            graph.load_files(str(self.written.root), PRACTICES, ["."])
            self.project = _with_graph(self.written, graph)
        with then("the graph holds the stories Pack Order and Cancel Order, under the epics their folders name"):
            sub_epic = self.project._one(("Epic", "SubEpic"), "Pack Orders")
            expect((self.project.every_story_name(), sorted(self.project.story_names("Pack Orders")), sub_epic.parent.name)).to(equal((["Cancel Order", "Pack Order"], ["Cancel Order", "Pack Order"], "Fulfil Order")))
    with scenario("Read a page-tier story test as the scenario its describes name"):
        with given("the story Place Order's folder holds its scenarios file, with the scenario Order one book, and `place-order.story.ui.test.tsx`, whose describe Place Order holds the describe Order one book with an it for each of its steps"):
            self.files = {"story-map.md": PLACE_ORDER_MAP, PLACE_ORDER_SCENARIOS_FILE: PLACE_ORDER_SCENARIOS, PAGE_TEST_FILE: PAGE_TEST}
        with when("the Knowledge Graph reads the project for Stories"):
            self.fixture = RuleFixture(Stories, self.files)
        with then("Place Order holds Order one book once, read from its scenarios file and from the page-tier story test, with each of its steps placed on the it that runs it"):
            scenarios = _place_order_scenarios(self.fixture)
            in_graph = self.fixture.practice.reading.in_graph
            placed = [sorted(place.file for _, place in step.places.items()) for step in in_graph.nodes() if step.parent is scenarios[0]]
            expect(([node.name for node in scenarios], sorted(files_read_from(scenarios[0])), placed)).to(
                equal((["Order one book"], [PAGE_TEST_FILE, PLACE_ORDER_SCENARIOS_FILE], [[PAGE_TEST_FILE, PLACE_ORDER_SCENARIOS_FILE]] * 3))
            )
