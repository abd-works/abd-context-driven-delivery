"""A story map shown from the knowledge graph: the tree the Story UI draws, read from the Stories nodes' child lists and
facts, so the page shows what the graph read and never parses the file again. An edit still goes through the story map
read from its file, so every node shown is the node a read of that file gives, in the same place."""

from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture

_MAP_FILE = "story-map.md"
_FOLDER = "story_tests/sell-books/take-orders"
_SCENARIOS_FILE = f"{_FOLDER}/take_orders_story.test.md"
_STORY_TEST_FILE = f"{_FOLDER}/place_order_story.test.py"

_STORY_MAP = """# (E) Sell Books <!-- id:ep-4a8mgx -->
## (E) Take Orders <!-- id:ep-wvueax -->
### (S) Customer --> Place Order <!-- id:st-zplftg -->
### (S) Customer --> Cancel Order <!-- id:st-amzqhi -->
"""

_THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: First Sales

**Outcome:** customers can order a book.

**Stories in this increment:**

- *Place Order*

### Increment 2: Change Of Mind

**Stories in this increment:**

- *Cancel Order*

**Stories this increment retires:**

- *Place Order*
"""

_SCENARIOS = """# Sub-epic: Take Orders <!-- id:ep-wvueax -->

## Story: Gift Order <!-- id:st-86wk4h -->

#### Scenario Outline: Gift an order to a friend <!-- id:sc-ietrri -->

*Given* a Customer with an open order
*When* the Customer marks the order as a gift in ${wrapping}
*Then* the order is wrapped in ${wrapping}

##### Examples

| wrapping |
| --- |
| red paper |
| a box |

#### Scenario Outline: Gift an order to a named friend <!-- id:sc-h8xykv -->

*Given* a Customer with an open order
*When* the Customer gifts the order to ${friend}
*Then* the order ships to ${friend}

##### Examples

| scenario | friend |
| --- | --- |
| to a neighbour | Sam |

## Story: Cancel Order <!-- id:st-amzqhi -->

#### Scenario Outline: Cancel an open order for a reason <!-- id:sc-1qdrof -->

*Given* a Customer with an open order
*When* the Customer cancels the order because ${reason}
*Then* the order is cancelled
*And* the Customer is refunded

##### Examples

| example | reason |
| --- | --- |
| changed mind | the Customer changed their mind |
| found cheaper | the book is cheaper elsewhere |
| late | the order is late |

#### Scenario Outline: Refund a cancelled order by its payment <!-- id:sc-4a4utx -->

*Given* a cancelled order paid by ${method}
*When* the refund runs
*Then* the Customer is refunded by ${method}

##### Examples

| method |
| --- |
| card |
"""

_STORY_TEST = """from story_test import given, scenario, story, when

# Story: Place Order
with story("Place Order"):  # id:st-zplftg
    with scenario("Order one book"):  # id:sc-ox4ufw
        with given("a Customer with an empty basket"):
            pass
        with when("the Customer places an order for one book"):
            pass
"""


def _nodes(story_map) -> list[tuple]:
    """Every node under story_map as its kind and name, its epics first, each node before its parts."""
    found, pending = [], list(reversed(story_map.parts))
    while pending:
        node = pending.pop()
        found.append((type(node).__name__.removeprefix("Markdown"), node.name))
        pending.extend(reversed(node.parts))
    return found


def _stories(story_map) -> dict:
    return {story.name: story for story in story_map.descendants.stories()}


def _first_scenario(story_map, story: str):
    return _stories(story_map)[story].scenarios[0]


with description("a story map shown from the knowledge graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {_MAP_FILE: _STORY_MAP, "thin-slice.md": _THIN_SLICE, _SCENARIOS_FILE: _SCENARIOS, _STORY_TEST_FILE: _STORY_TEST})
        self.tree = self.fixture.practice.reading.story_tree

    with context("opened on the story map file"):
        with before.all:
            self.shown = GraphStoryMap(self.tree, [self.fixture.root / _MAP_FILE], self.fixture.root).story_map()
            self.read = MarkdownStoryMap().opened_from(self.fixture.root / _MAP_FILE, self.fixture.root)

        with it("should show the epics, sub-epics and stories the story map holds"):
            expect([(epic.name, [(sub.name, [story.name for story in sub.stories]) for sub in epic.epics]) for epic in self.shown.epics]).to(
                equal([("Sell Books", [("Take Orders", ["Place Order", "Cancel Order"])])])
            )

        with it("should hold each node a read of the file gives, in its place"):
            expect(_nodes(self.shown)).to(equal(_nodes(self.read)))

        with it("should show no scenario the story map does not write"):
            expect([scenario.name for story in self.shown.descendants.stories() for scenario in story.scenarios]).to(equal([]))

        with it("should link a story to the story test that writes its scenarios"):
            expect(_stories(self.shown)["Place Order"].acceptance_tests).to(equal([_STORY_TEST_FILE]))

        with it("should link a story whose scenarios only markdown writes to no story test"):
            expect(_stories(self.shown)["Cancel Order"].acceptance_tests).to(equal([]))

        with it("should show the increments of the thin slice beside it"):
            expect([increment.name for increment in self.shown.increments]).to(equal(["First Sales", "Change Of Mind"]))

        with it("should show each increment's description"):
            expect(self.shown.increments[0].description_text).to(equal(self.read.increments[0].description_text))

        with it("should show the stories each increment delivers as the stories the map holds"):
            stories = _stories(self.shown)
            expect([[story is stories.get(story.name) for story in increment.stories] for increment in self.shown.increments]).to(equal([[True], [True]]))

        with it("should show the stories each increment retires as the stories the map holds"):
            stories = _stories(self.shown)
            expect([[story is stories.get(story.name) for story in increment.retires] for increment in self.shown.increments]).to(equal([[], [True]]))

        with it("should name the stories each increment delivers"):
            expect([[story.name for story in increment.stories] for increment in self.shown.increments]).to(equal([["Place Order"], ["Cancel Order"]]))

    with context("shown again from the story map file"):
        with before.all:
            GraphStoryMap(self.tree, [self.fixture.root / _MAP_FILE], self.fixture.root).story_map()
            with patch.object(ProjectStoryFiles, "reader_of", autospec=True, side_effect=ProjectStoryFiles.reader_of) as self.reader_of:
                self.again = GraphStoryMap(self.tree, [self.fixture.root / _MAP_FILE], self.fixture.root).story_map()

        with it("should link a story to the story test that writes its scenarios, as it did"):
            expect(_stories(self.again)["Place Order"].acceptance_tests).to(equal([_STORY_TEST_FILE]))

        with it("should not ask again which of the files its stories name is a story test"):
            expect(self.reader_of.call_count).to(equal(0))

    with context("opened on a scenarios file"):
        with before.all:
            self.shown = GraphStoryMap(self.tree, [self.fixture.root / _SCENARIOS_FILE], self.fixture.root).story_map()
            self.read = MarkdownStoryMap().opened_from(self.fixture.root / _SCENARIOS_FILE, self.fixture.root)
            self.scenario = _first_scenario(self.shown, "Cancel Order")

        with it("should show the sub-epic over its stories, the one the story map does not hold among them in the order the file writes them, under the epic a read of the file puts it in"):
            expect([(epic.name, [(sub.name, [story.name for story in sub.stories]) for sub in epic.epics]) for epic in self.shown.epics]).to(
                equal([(epic.name, [(sub.name, [story.name for story in sub.stories]) for sub in epic.epics]) for epic in self.read.epics])
            )

        with it("should hold each node a read of the file gives, in its place"):
            expect(_nodes(self.shown)).to(equal(_nodes(self.read)))

        with it("should show each step's keyword and text, with the steps chained onto it"):
            expect([(step.keyword, step.text, [(chained.keyword, chained.text) for chained in step.ands]) for step in self.scenario.steps]).to(
                equal([(step.keyword, step.text, [(chained.keyword, chained.text) for chained in step.ands]) for step in _first_scenario(self.read, "Cancel Order").steps])
            )

        with it("should show each example row's fields as its table holds them"):
            expect([example.row for example in self.scenario.example_rows]).to(
                equal([example.row for example in _first_scenario(self.read, "Cancel Order").example_rows])
            )

        with it("should show each outline's own rows, though two outlines of the file name a row alike"):
            expect([[example.row for example in scenario.example_rows] for story in self.shown.descendants.stories() for scenario in story.scenarios]).to(
                equal([[example.row for example in scenario.example_rows] for story in self.read.descendants.stories() for scenario in story.scenarios])
            )

        with it("should show a row its table names by its scenario column with its name in that column alone"):
            gift = _stories(self.shown)["Gift Order"].scenarios[1]
            expect([example.row for example in gift.example_rows]).to(equal([{"scenario": "to a neighbour", "friend": "Sam"}]))

        with it("should show no increment, since a scenarios file keeps none"):
            expect(self.shown.increments).to(equal([]))


_NOTED_MAP = """# (E) Sell Books <!-- id:ep-000001 -->
## (E) Take Orders <!-- id:ep-000002 -->
### (S) Customer --> Gift Order <!-- id:st-000003 -->
"""

_NOTED_SCENARIOS = """# Sub-epic: Take Orders <!-- id:ep-wvueax -->

## Story: Gift Order <!-- id:st-000003 -->

A gift ships to the friend, never to the buyer.

#### Scenario: Gift an order to a friend <!-- id:sc-000004 -->

*Given* a Customer with an open order
*When* the Customer gifts the order to a friend
*Then* the order ships to the friend
"""


# Round-2 gaps: a story's notes and every node's identity are facts, so a view drawn from the graph shows them.
with description("a story map with notes and identities shown from the knowledge graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {_MAP_FILE: _NOTED_MAP, _SCENARIOS_FILE: _NOTED_SCENARIOS})
        scenarios = self.fixture.root / _SCENARIOS_FILE
        self.shown = GraphStoryMap(self.fixture.practice.reading.story_tree, [scenarios], self.fixture.root).story_map()

    with it("should show a story's notes as its scenarios file writes them"):
        expect(_stories(self.shown)["Gift Order"].notes).to(equal("A gift ships to the friend, never to the buyer."))

    with it("should show each story with the identity its heading carries"):
        expect(_stories(self.shown)["Gift Order"].identity).to(equal("st-000003"))

    with it("should show each scenario with the identity its heading carries"):
        expect(_first_scenario(self.shown, "Gift Order").identity).to(equal("sc-000004"))

    with context("whose scenarios file writes a story the story map does not hold"):
        with before.all:
            unplaced = _NOTED_SCENARIOS + "\n## Story: Wrap Order <!-- id:st-000005 -->\n\n#### Scenario: Wrap an order\n\n*Given* a Customer with an open order\n"
            fixture = RuleFixture(Stories, {_MAP_FILE: _NOTED_MAP, _SCENARIOS_FILE: unplaced})
            self.unplaced = GraphStoryMap(fixture.practice.reading.story_tree, [fixture.root / _SCENARIOS_FILE], fixture.root).story_map()

        with it("should show that story with the identity its heading carries"):
            expect(_stories(self.unplaced)["Wrap Order"].identity).to(equal("st-000005"))


_NESTED_MAP = """# (E) Sell Books <!-- id:ep-4a8mgx -->
## (E) Take Orders <!-- id:ep-wvueax -->
### (E) Fill Basket <!-- id:ep-rz505a -->
#### (S) Customer --> Place Order <!-- id:st-zplftg -->
### (E) Pay <!-- id:ep-17ouyn -->
#### (S) Customer --> Pay For Order <!-- id:st-hhbbzs -->
"""

# A screen spec in the folder of each of a sub-epic's own sub-epics, holding that sub-epic's story, which joins the
# map's by path: each story's scenario is a test.describe nested in the story's, its tests the scenario's steps, as the
# board's screen specs write them.
_FILL_BASKET_SCREEN_SPEC_FILE = "story_tests/sell-books/take-orders/fill-basket/fill-basket.story.ui.spec.ts"
_FILL_BASKET_SCREEN_SPEC = """import { expect, test } from '@playwright/test'

test.describe('Place Order', () => {  // id:st-zplftg
  test.describe('Order one book', () => {  // id:st-rc39mx
    test('Then the basket holds one book', async ({ page }) => {  // id:sc-8hu156
      await expect(page.getByText('1 book')).toBeVisible()
    })
  })
})
"""
_PAY_SCREEN_SPEC_FILE = "story_tests/sell-books/take-orders/pay/pay.story.ui.spec.ts"
_PAY_SCREEN_SPEC = """import { expect, test } from '@playwright/test'

test.describe('Pay For Order', () => {  // id:st-hhbbzs
  test.describe('Pay by card', () => {  // id:st-668qgy
    test('Then the order is paid', async ({ page }) => {  // id:sc-f5g61h
      await expect(page.getByText('Paid')).toBeVisible()
    })
  })
})
"""

# A story test that holds a story the story map does not, in the folder of a sub-epic that holds sub-epics of its own.
_STORY_ONLY_CODE_HOLDS_FILE = "story_tests/sell-books/take-orders/gift_wrap_story.test.py"
_STORY_ONLY_CODE_HOLDS = """from story_test import given, scenario, story

# Story: Gift Wrap
with story("Gift Wrap"):  # id:st-kjtucr
    with scenario("Wrap one book"):  # id:sc-cz55jx
        with given("a Customer with one book in the basket"):
            pass
"""


with description("a story map shown from the knowledge graph, with a screen spec in each sub-epic's folder") as self:
    with before.all:
        self.fixture = RuleFixture(
            Stories,
            {_MAP_FILE: _NESTED_MAP, _FILL_BASKET_SCREEN_SPEC_FILE: _FILL_BASKET_SCREEN_SPEC, _PAY_SCREEN_SPEC_FILE: _PAY_SCREEN_SPEC, _STORY_ONLY_CODE_HOLDS_FILE: _STORY_ONLY_CODE_HOLDS},
        )
        self.shown = GraphStoryMap(self.fixture.practice.reading.story_tree, [self.fixture.root / _MAP_FILE], self.fixture.root).story_map()

    with it("should show the sub-epic, its own sub-epics and their stories, as the story map holds them"):
        expect([(epic.name, [(sub.name, [(inner.name, [story.name for story in inner.stories]) for inner in sub.epics]) for sub in epic.epics]) for epic in self.shown.epics]).to(
            equal([("Sell Books", [("Take Orders", [("Fill Basket", ["Place Order"]), ("Pay", ["Pay For Order"])])])])
        )

    with it("should keep each epic and sub-epic on the story map's line, though a story test holds a story the map does not"):
        expect({node.name: node.source.file for node in self.fixture.practice.reading.in_graph.nodes() if node.type in ("Epic", "SubEpic")}).to(
            equal({"Sell Books": _MAP_FILE, "Take Orders": _MAP_FILE, "Fill Basket": _MAP_FILE, "Pay": _MAP_FILE})
        )

    with it("should read each test.describe nested in a story's as one of its scenarios, not as a story"):
        expect(sorted(node.name for node in self.fixture.practice.reading.in_graph.nodes("Story"))).to(equal(["Gift Wrap", "Pay For Order", "Place Order"]))

    with it("should read the scenario each nested test.describe names, with a step for each of its tests"):
        in_graph = self.fixture.practice.reading.in_graph
        expect(sorted((node.name, [step.name for step in in_graph.nodes() if step.parent is node]) for node in in_graph.nodes("Scenario"))).to(
            equal([("Order one book", ["then the basket holds one book"]), ("Pay by card", ["then the order is paid"]), ("Wrap one book", ["given a Customer with one book in the basket"])])
        )
