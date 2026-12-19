"""A story map shown from the knowledge graph: the tree the Story UI draws, read from the Stories nodes' child lists and
facts, so the page shows what the graph read and never parses the file again. An edit still goes through the story map
read from its file, so every node shown is the node a read of that file gives, in the same place."""

from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect, have_key
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
from cdd_guidance.practices.stories.model.story_part_files import files_read_from
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from harness.markdown.markdown import MarkdownText
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "story-map.md"
_FOLDER = "story_tests/sell-books/take-orders"
_SCENARIOS_FILE = f"{_FOLDER}/take_orders_story.test.md"
_STORY_TEST_FILE = f"{_FOLDER}/place_order_story.test.py"

_STORY_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Place Order
### (S) Customer --> Cancel Order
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

_SCENARIOS = """# Sub-epic: Take Orders

## Story: Gift Order

#### Scenario Outline: Gift an order to a friend

*Given* a Customer with an open order
*When* the Customer marks the order as a gift in ${wrapping}
*Then* the order is wrapped in ${wrapping}

##### Examples

| wrapping |
| --- |
| red paper |
| a box |

#### Scenario Outline: Gift an order to a named friend

*Given* a Customer with an open order
*When* the Customer gifts the order to ${friend}
*Then* the order ships to ${friend}

##### Examples

| scenario | friend |
| --- | --- |
| to a neighbour | Sam |

## Story: Cancel Order

#### Scenario Outline: Cancel an open order for a reason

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

#### Scenario Outline: Refund a cancelled order by its payment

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
with story("Place Order"):
    with scenario("Order one book"):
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


def _anchor_at(text: str, heading: str) -> str:
    """The anchor GitHub and VS Code give heading, a line of text."""
    line = text.splitlines().index(heading) + 1
    return next(section.anchor for section in MarkdownText(text).sections() if section.start_line == line)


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

        with it("should link each story to its heading in the story map, with the anchor that heading has"):
            expect(_stories(self.shown)["Cancel Order"].node_links.entry.anchor).to(equal(_anchor_at(_STORY_MAP, "### (S) Customer --> Cancel Order")))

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


_NOTED_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Gift Order
"""

_NOTED_SCENARIOS = """# Sub-epic: Take Orders

## Story: Gift Order

A gift ships to the friend, never to the buyer.

#### Scenario: Gift an order to a friend

*Given* a Customer with an open order
*When* the Customer gifts the order to a friend
*Then* the order ships to the friend
"""


# Round-2 gaps: a story's notes are a fact, so a view drawn from the graph shows them.
with description("a story map with notes shown from the knowledge graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {_MAP_FILE: _NOTED_MAP, _SCENARIOS_FILE: _NOTED_SCENARIOS})
        scenarios = self.fixture.root / _SCENARIOS_FILE
        self.shown = GraphStoryMap(self.fixture.practice.reading.story_tree, [scenarios], self.fixture.root).story_map()

    with it("should show a story's notes as its scenarios file writes them"):
        expect(_stories(self.shown)["Gift Order"].notes).to(equal("A gift ships to the friend, never to the buyer."))

    with context("whose scenarios file writes a story the story map does not hold"):
        with before.all:
            unplaced = _NOTED_SCENARIOS + "\n## Story: Wrap Order\n\n#### Scenario: Wrap an order\n\n*Given* a Customer with an open order\n"
            fixture = RuleFixture(Stories, {_MAP_FILE: _NOTED_MAP, _SCENARIOS_FILE: unplaced})
            self.unplaced = GraphStoryMap(fixture.practice.reading.story_tree, [fixture.root / _SCENARIOS_FILE], fixture.root).story_map()

        with it("should show that story"):
            expect(_stories(self.unplaced)).to(have_key("Wrap Order"))

    # Issue 296: a sub-epic emptied of its stories on the map, whose scenarios file still writes a story the map does
    # not hold, was shown as an epic made for the file's folder, standing on no node, at a path no tool finds.
    with context("whose scenarios file writes only stories the story map does not hold, under a sub-epic the map writes"):
        with before.all:
            only_unplaced = "# Sub-epic: Take Orders\n\n## Story: Wrap Order\n\n#### Scenario: Wrap an order\n\n*Given* a Customer with an open order\n"
            fixture = RuleFixture(Stories, {_MAP_FILE: "# (E) Sell Books\n## (E) Take Orders\n", _SCENARIOS_FILE: only_unplaced})
            shown = GraphStoryMap(fixture.practice.reading.story_tree, [fixture.root / _SCENARIOS_FILE], fixture.root).story_map()
            self.sub_epic = next(sub for epic in shown.epics for sub in epic.epics)
            self.held = next(node for node in fixture.practice.reading.in_graph.nodes("SubEpic") if node.path == "sell-books/take-orders")

        with it("should show the sub-epic the story map writes at the file's folder, standing on its node"):
            expect(self.sub_epic.node_id).to(equal(self.held.node_id))

        with it("should show that sub-epic at the path the story map gives it"):
            expect(self.sub_epic.read_path).to(equal("sell-books/take-orders"))


_NESTED_MAP = """# (E) Sell Books
## (E) Take Orders
### (E) Fill Basket
#### (S) Customer --> Place Order
### (E) Pay
#### (S) Customer --> Pay For Order
"""

# A screen spec in the folder of each of a sub-epic's own sub-epics, holding that sub-epic's story, which joins the
# map's by path: each story's scenario is a test.describe nested in the story's, its tests the scenario's steps, as the
# board's screen specs write them.
_FILL_BASKET_SCREEN_SPEC_FILE = "story_tests/sell-books/take-orders/fill-basket/fill-basket.story.ui.spec.ts"
_FILL_BASKET_SCREEN_SPEC = """import { expect, test } from '@playwright/test'

test.describe('Place Order', () => {
  test.describe('Order one book', () => {
    test('Then the basket holds one book', async ({ page }) => {
      await expect(page.getByText('1 book')).toBeVisible()
    })
  })
})
"""
_PAY_SCREEN_SPEC_FILE = "story_tests/sell-books/take-orders/pay/pay.story.ui.spec.ts"
_PAY_SCREEN_SPEC = """import { expect, test } from '@playwright/test'

test.describe('Pay For Order', () => {
  test.describe('Pay by card', () => {
    test('Then the order is paid', async ({ page }) => {
      await expect(page.getByText('Paid')).toBeVisible()
    })
  })
})
"""

# A story test that holds a story the story map does not, in the folder of a sub-epic that holds sub-epics of its own.
_STORY_ONLY_CODE_HOLDS_FILE = "story_tests/sell-books/take-orders/gift_wrap_story.test.py"
_STORY_ONLY_CODE_HOLDS = """from story_test import given, scenario, story

# Story: Gift Wrap
with story("Gift Wrap"):
    with scenario("Wrap one book"):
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

    with it("should read each test.describe nested in a story's as one of its scenarios, not as a story, and draw no story only a story test holds"):
        expect(sorted(node.name for node in self.fixture.practice.reading.in_graph.nodes("Story"))).to(equal(["Pay For Order", "Place Order"]))

    with it("should read the scenario each nested test.describe names, with a step for each of its tests"):
        in_graph = self.fixture.practice.reading.in_graph
        expect(sorted((node.name, [step.name for step in in_graph.nodes() if step.parent is node]) for node in in_graph.nodes("Scenario"))).to(
            equal([("Order one book", ["then the basket holds one book"]), ("Pay by card", ["then the order is paid"])])
        )


_PLACE_ORDER_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Place Order
"""
_PLACE_ORDER_FOLDER = "story_tests/sell-books/take-orders/place-order"
_PLACE_ORDER_SCENARIOS_FILE = f"{_PLACE_ORDER_FOLDER}/place_order_story.test.md"
_PLACE_ORDER_SCENARIOS = """## Story: Place Order

#### Scenario: Order one book

*Given* a basket with no book
*When* the Customer adds one book
*Then* the basket holds one book
"""
# A page-tier story test, run by vitest on the page's own components with no browser: the story is the describe at its
# top, the scenario the describe nested in it, and each it inside that one step, as the board's browser story tests write
# them.
_PAGE_TEST_FILE = f"{_PLACE_ORDER_FOLDER}/place-order.story.ui.test.tsx"
_PAGE_TEST = """import { describe, expect, it } from 'vitest'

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


def _place_order_scenarios(fixture) -> list:
    return [node for node in fixture.practice.reading.in_graph.nodes("Scenario") if node.parent is not None and node.parent.name == "Place Order"]


with description("a story map read with a page-tier story test in its story's folder") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {_MAP_FILE: _PLACE_ORDER_MAP, _PLACE_ORDER_SCENARIOS_FILE: _PLACE_ORDER_SCENARIOS, _PAGE_TEST_FILE: _PAGE_TEST})

    with it("should hold the scenario the nested describe names once, under the story its folder and top describe name"):
        expect([node.name for node in _place_order_scenarios(self.fixture)]).to(equal(["Order one book"]))

    with it("should read that scenario from the page-tier story test too"):
        expect(sorted(files_read_from(_place_order_scenarios(self.fixture)[0]))).to(equal([_PAGE_TEST_FILE, _PLACE_ORDER_SCENARIOS_FILE]))

    with it("should place each of the scenario's steps on the it that runs it"):
        in_graph = self.fixture.practice.reading.in_graph
        scenario = _place_order_scenarios(self.fixture)[0]
        expect([sorted(place.file for _, place in step.places.items()) for step in in_graph.nodes() if step.parent is scenario]).to(
            equal([[_PAGE_TEST_FILE, _PLACE_ORDER_SCENARIOS_FILE]] * 3)
        )


_ORDERS_MAP = """# (E) Sell Books
## (E) Take Orders
### (S) Customer --> Place Order
### (S) Customer --> Cancel Order
## (E) Ship Orders
### (S) Clerk --> Pack Order
"""
_TAKE_ORDERS_FOLDER = "story_tests/sell-books/take-orders"
# A scenarios file in a story's own folder, one in its sub-epic's folder, which may hold any story of that sub-epic, and
# one of another sub-epic.
_CANCEL_ORDER_FILE = f"{_TAKE_ORDERS_FOLDER}/cancel-order/cancel_order_story.test.md"
_TAKE_ORDERS_FILE = f"{_TAKE_ORDERS_FOLDER}/take_orders_story.test.md"
_PACK_ORDER_FILE = "story_tests/sell-books/ship-orders/pack-order/pack_order_story.test.md"
_ORDERS_FILES = {
    _MAP_FILE: _ORDERS_MAP,
    _CANCEL_ORDER_FILE: "## Story: Cancel Order\n\n#### Scenario: Cancel an open order\n\n*Given* a Customer with an open order\n",
    _TAKE_ORDERS_FILE: "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n#### Scenario: Order one book\n\n*Given* a Customer with an empty basket\n",
    _PACK_ORDER_FILE: "## Story: Pack Order\n\n#### Scenario: Pack a paid order\n\n*Given* a paid order\n",
    f"{_TAKE_ORDERS_FOLDER}/cancel-order/cancel_order_story.test.py": 'from story_test import scenario, story\n\nwith story("Cancel Order"):\n    pass\n',
}


# Card 9b39e3b56078, 2026-12-18: since the graph opens by names (1935bd539), a story's scenarios files are read only once
# the story or its sub-epic is opened, and the map named a story's scenarios files from the nodes read from them, so on
# the live app every one of 741 stories named none and the Story UI showed an opened story without its scenarios. The map
# names them from the story's folders, listed and never read, as the graph-identity rule places every story's files.
with description("a story map shown from a knowledge graph opened by names, no scenarios file read yet") as self:
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name).resolve()
        for relative, text in _ORDERS_FILES.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.tree = self.graph.practices.of(Stories).reading.story_tree
        self.graph.reads.open_names(self.root)
        self.shown = GraphStoryMap(self.tree, [self.root / _MAP_FILE], self.root).story_map()

    with after.all:
        self.folder.cleanup()

    with it("should name the scenarios file in the story's own folder"):
        expect(_stories(self.shown)["Cancel Order"].scenarios_files).to(contain(_CANCEL_ORDER_FILE))

    with it("should name the scenarios file of the story's sub-epic folder for each story under it, since any of them may be written there"):
        expect([_TAKE_ORDERS_FILE in _stories(self.shown)[name].scenarios_files for name in ("Place Order", "Cancel Order")]).to(equal([True, True]))

    with it("should name no scenarios file of another sub-epic's folder"):
        expect(_stories(self.shown)["Pack Order"].scenarios_files).to(equal([_PACK_ORDER_FILE]))

    with it("should name no story test in code as a scenarios file"):
        expect(_stories(self.shown)["Cancel Order"].scenarios_files).to(equal([_CANCEL_ORDER_FILE, _TAKE_ORDERS_FILE]))

    with it("should read none of the scenarios files it names"):
        expect([self.graph.reads.has_read(self.root / file) for file in (_CANCEL_ORDER_FILE, _TAKE_ORDERS_FILE, _PACK_ORDER_FILE)]).to(equal([False, False, False]))

    with context("once the scenarios file of the sub-epic's folder is read"):
        with before.all:
            self.graph.reads.open_files([self.root / _TAKE_ORDERS_FILE])
            self.again = GraphStoryMap(self.tree, [self.root / _MAP_FILE], self.root).story_map()

        with it("should name it only for the stories it writes"):
            expect([_TAKE_ORDERS_FILE in _stories(self.again)[name].scenarios_files for name in ("Place Order", "Cancel Order")]).to(equal([True, False]))

        with it("should still name the scenarios file not read yet in the other story's own folder"):
            expect(_stories(self.again)["Cancel Order"].scenarios_files).to(equal([_CANCEL_ORDER_FILE]))
