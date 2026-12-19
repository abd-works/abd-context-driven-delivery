"""How Stories reads a story map and its scenarios files into its graph."""

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.files_read_spec_support import files_read
from harness.graph.graph import NodeTree
from harness.graph.rule_fixture import RuleFixture

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopProject
from cdd_guidance.practices.stories.model.story_tree import StepId, StoryTree
from cdd_guidance.practices.stories.rules import BY_SLUG
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.model.fixtures.scenario_layouts import MAP, MAP_TEXT, PYTHON_PAY, PYTHON_STORY_TEST, SUB_EPIC_FILE, SUB_EPIC_FILE_HOLDING_BOTH
from cdd_guidance.practices.stories.model.story_map import CODE_FILE_FACT


_STORY_MAP = (
    "# (E) Sell Books\n## (E) Take Orders\n"
    "### (S) Customer --> Place Order\n### (S) Customer --> Cancel Order\n"
)

def _story_heading(story: str) -> str:
    """The scenarios file's heading of story."""
    return f"## Story: {story}"

_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"


def _scenarios_of(first_story: str, second_story: str) -> str:
    """A scenarios file of the Take Orders sub-epic that specifies two stories, one scenario each."""
    return (
        "# Sub-epic: Take Orders\n\n"
        f"{_story_heading(first_story)}\n\n"
        "#### Scenario: Order one book\n\n"
        "*Given* a Customer with an empty basket\n"
        "*When* the Customer places an order for one book\n"
        "*Then* the order holds one line\n\n"
        f"{_story_heading(second_story)}\n\n"
        "#### Scenario: Cancel an open order\n\n"
        "*Given* a Customer with an open order\n"
        "*When* the Customer cancels the order\n"
        "*Then* the order is cancelled\n"
    )


def _read(first_story: str, second_story: str):
    """The Stories graph of a folder holding the story map and one scenarios file naming the two stories."""
    fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: _scenarios_of(first_story, second_story)})
    return fixture, fixture.practice.reading.in_graph


with description("a story map read into the graph with a scenarios file beside it") as self:
    with context("with a scenarios file that specifies the stories the map holds"):
        with before.all:
            self.fixture, self.read = _read("Place Order", "Cancel Order")

        with it("should give each story of the map its scenarios"):
            expect([node.name for node in self.read.nodes("Scenario")]).to(equal(["Order one book", "Cancel an open order"]))

        with it("should report no story as missing from the map"):
            expect(self.fixture.hits(BY_SLUG["scenarios-name-a-story-on-the-map"])).to(equal([]))

        with it("should keep no story as one the map does not hold"):
            expect([node.name for node in self.read.nodes("Story") if node.get_fact("not_on_story_map")]).to(equal([]))

    with context("with a scenarios file that specifies stories the map does not hold"):
        with before.all:
            self.fixture, self.read = _read("Gift Order", "Wrap Order")
            self.unplaced = [node for node in self.read.nodes("Story") if node.get_fact("not_on_story_map")]

        with it("should keep each of those stories, after the stories of the map"):
            expect([node.name for node in self.read.nodes("Story")]).to(equal(["Place Order", "Cancel Order", "Gift Order", "Wrap Order"]))

        with it("should keep their scenarios under them"):
            tree = StoryTree(self.fixture.practice.reading)
            expect([scenario.name for story in self.unplaced for scenario in tree.scenarios(story)]).to(
                equal(["Order one book", "Cancel an open order"])
            )

        # Issue 296: a story under no epic was at a path of its name alone, which every pane then kept and sent back.
        with it("should place them under the sub-epic their scenarios file's folder names"):
            edges = self.fixture.practice.reading.graph.edges
            expect([edges.direct_parent(story).name for story in self.unplaced]).to(equal(["Take Orders", "Take Orders"]))

        with it("should give each a path under that sub-epic"):
            expect([story.path for story in self.unplaced]).to(equal(["sell-books/take-orders/gift-order", "sell-books/take-orders/wrap-order"]))

        with it("should name the scenarios file as where each was read"):
            expect({story.source.file for story in self.unplaced}).to(equal({_SCENARIOS_FILE}))

        with it("should report each story the map does not hold, naming its scenarios file"):
            expect(self.fixture.hits(BY_SLUG["scenarios-name-a-story-on-the-map"])).to(equal([
                f"Story 'Gift Order' has scenarios in {_SCENARIOS_FILE} and is not on the story map; add it to the map or name the story the scenarios belong to.",
                f"Story 'Wrap Order' has scenarios in {_SCENARIOS_FILE} and is not on the story map; add it to the map or name the story the scenarios belong to.",
            ]))

        # Hardening regression run (graph_incremental_heavy_spec): a refresh of a scenarios file read the map's epics
        # again and left out the stories the map does not hold, so their scenarios and steps were gone until a full load.
        with context("that is refreshed with the scenarios file"):
            with before.all:
                self.fixture.practice.reading.graph.refresh([_SCENARIOS_FILE])

            with it("should still keep each of those stories, after the stories of the map"):
                expect([node.name for node in self.read.nodes("Story")]).to(equal(["Place Order", "Cancel Order", "Gift Order", "Wrap Order"]))

        # Card 2f5349326f11: a step of a scenarios file whose stories only it holds, reworded by hand, read every story
        # file of this repository again, 86 s, as if the map had changed.
        with context("that has a step reworded by hand"):
            with before.all:
                scenarios = self.fixture.root / _SCENARIOS_FILE
                scenarios.write_text(_scenarios_of("Gift Order", "Wrap Order").replace("the order holds one line", "the order holds a line"), encoding="utf-8")
                self.files = self.fixture.practice.reading.read_with([scenarios])
                self.fixture.practice.reading.graph.refresh([_SCENARIOS_FILE])

            with it("should read the scenarios file alone"):
                expect([path.relative_to(self.fixture.root.resolve()).as_posix() for path in self.files]).to(equal([_SCENARIOS_FILE]))

            with it("should keep each of those stories, after the stories of the map"):
                expect([node.name for node in self.read.nodes("Story")]).to(equal(["Place Order", "Cancel Order", "Gift Order", "Wrap Order"]))

            with it("should give the story the reworded step"):
                expect([node.name for node in self.read.nodes("Then")]).to(equal(["then the order holds a line", "then the order is cancelled"]))

            with it("should keep placing them under the sub-epic their scenarios file's folder names"):
                expect([story.path for story in self.read.nodes("Story") if story.get_fact("not_on_story_map")]).to(
                    equal(["sell-books/take-orders/gift-order", "sell-books/take-orders/wrap-order"])
                )

            with it("should still report each story the map does not hold"):
                expect(len(self.fixture.hits(BY_SLUG["scenarios-name-a-story-on-the-map"]))).to(equal(2))


_GIFT_ORDERS = "story_tests/sell-books/gift-orders/gift_orders_story.test.md"


with description("a story map read into the graph with a scenarios file in a sub-epic's folder the map does not hold") as self:
    # Issue 296: a scenarios file headed by a sub-epic the map does not hold, as one left behind when the map's sub-epic
    # was renamed, wrote its stories under no epic, each at a path of its name alone.
    with before.all:
        self.fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _GIFT_ORDERS: _scenarios_of("Gift Order", "Wrap Order").replace("Take Orders", "Gift Orders")})
        self.read = self.fixture.practice.reading.in_graph

    with it("should place its stories under the nearest epic of the map its folders name"):
        expect([story.path for story in self.read.nodes("Story") if story.get_fact("not_on_story_map")]).to(
            equal(["sell-books/gift-order", "sell-books/wrap-order"])
        )

    with it("should give each of their scenarios a path under its story"):
        expect([scenario.path for scenario in self.read.nodes("Scenario")]).to(
            equal(["sell-books/gift-order/order-one-book", "sell-books/wrap-order/cancel-an-open-order"])
        )


_ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"


with description("a story map read into the graph with two scenarios files, one with a Background and one without") as self:
    with before.all:
        self.project = BookshopProject((".context/story-map.md", "story_tests/fill-cart"), ("stories",))
        self.backgrounds = self.project.stories.nodes("Background")

    with it("should hold one Background, in the scenarios file that writes it"):
        expect([node.source.file for node in self.backgrounds]).to(equal([_ADD_BOOK]))

    # Card 2463e4ae1aea: a background's own tools (scenario.new_background, background.remove) find its lines by its
    # heading, the line its reader names, which a copy of the read map now keeps where it took the first step's.
    with it("should place the Background at its heading, the line its reader names"):
        expect(self.backgrounds[0].source.start_line).to(equal(35))

    with it("should give the Background only to the story whose scenarios file writes it"):
        expect([parent for parent, _child in self.project.edges("background")]).to(equal(["stories:Story:.context/story-map.md:Add Book To Cart"]))

    with it("should give the Background its Given step"):
        given = [edge.child for edge in self.project.graph.edges.from_parent("given", self.backgrounds[0])]
        expect([(step.type, step.source.start_line) for step in given]).to(equal([("Given", 37)]))

    with it("should chain the Given's And onto it"):
        given = self.project.graph.edges.from_parent("given", self.backgrounds[0])[0].child
        expect([edge.child.source.start_line for edge in self.project.graph.edges.from_parent("ands", given)]).to(equal([38]))


_TWO_BACKGROUNDS_MAP = "# (E) Track\n## (E) Changes\n### (S) Person --> Record Pass\n### (S) Person --> Push Change\n"
_TWO_BACKGROUNDS_FILE = "story_tests/track/changes/changes_story.test.md"
# Seed: two stories of one scenarios file, each with its own Background, whose Givens say the same words.
_TWO_BACKGROUNDS = (
    "# Sub-epic: Changes\n\n"
    "## Story: Record Pass\n\n### Background\n\n*Given* the session changed two files\n*And* they are uncommitted\n\n"
    "#### Scenario: Accept the pass\n\n*When* the Person accepts the pass\n*Then* the branch has one new commit\n\n"
    "## Story: Push Change\n\n### Background\n\n*Given* the session changed two files\n*And* the count shows 1\n\n"
    "#### Scenario: Accept the change\n\n*When* the Person accepts the change\n*Then* the count shows 0\n"
)


# Card ab639ca5da2e: every Background of one scenarios file was one graph node, its id naming no story, and named
# step-1 among its story's parts, so the second story's Background steps hung under the first story's.
with description("a scenarios file whose two stories each have a Background, read into the graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {"story-map.md": _TWO_BACKGROUNDS_MAP, _TWO_BACKGROUNDS_FILE: _TWO_BACKGROUNDS})
        self.read = self.fixture.practice.reading.in_graph
        self.paths = sorted(node.path for node in self.read.nodes() if "/changes/" in node.path and node.type in ("Background", "Given"))

    with it("should hold a Background node for each story"):
        expect(len(self.read.nodes("Background"))).to(equal(2))

    with it("should place each Background under its own story, by name"):
        expect(sorted(node.path for node in self.read.nodes("Background"))).to(equal(["track/changes/push-change/background", "track/changes/record-pass/background"]))

    with it("should place each Background's Given and its And under that Background, by place"):
        expect(self.paths).to(equal([
            "track/changes/push-change/background",
            "track/changes/push-change/background/step-1",
            "track/changes/push-change/background/step-1/step-1",
            "track/changes/record-pass/background",
            "track/changes/record-pass/background/step-1",
            "track/changes/record-pass/background/step-1/step-1",
        ]))

    with it("should give each step its own node, the two Givens saying the same words"):
        expect(len({id(node) for node in self.read.nodes() if node.type == "Given" and "/background/" in node.path})).to(equal(4))


with description("the steps and examples of a story map read into the graph") as self:
    with before.all:
        self.fixture, self.read = _read("Place Order", "Cancel Order")
        self.reading = self.fixture.practice.reading

    with it("should name each step a file view shows the calls of"):
        expect(len(self.reading.steps())).to(equal(6))

    with it("should take an example as used from where the story declares it"):
        example = type("Node", (), {"type": "Example"})()
        expect(self.reading.is_used_from_elsewhere(example)).to(equal(True))

    with it("should take a scenario as part of the story above it"):
        expect(self.reading.is_used_from_elsewhere(self.read.nodes("Scenario")[0])).to(equal(False))


def _step_ids(scenarios: str) -> dict:
    """Each step's text and graph id, read from a folder holding the story map and scenarios."""
    fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: scenarios})
    read = fixture.practice.reading.in_graph
    return {node.get_fact("text"): node.node_id for kind in ("Given", "When", "Then") for node in read.nodes(kind)}


with description("a step's graph id, which a UX map refers to the step by") as self:
    with before.all:
        written = _scenarios_of("Place Order", "Cancel Order")
        self.ids = _step_ids(written)
        self.moved = _step_ids(written.replace("#### Scenario: Order one book\n\n", "#### Scenario: Order one book\n\nA note above the steps.\n\n"))

    with it("should stay the same when lines are added above the step"):
        expect(self.moved).to(equal(self.ids))

    with it("should name the step's scenario, not its line"):
        expect(self.ids["the Customer cancels the order"]).to(equal(
            f"stories:When:{_SCENARIOS_FILE}:Cancel an open order:" + self.ids["the Customer cancels the order"].rsplit(":", 1)[1]))

    with it("should count a step whose name another step of its scenario already has"):
        twice = _scenarios_of("Place Order", "Cancel Order").replace(
            "*Then* the order holds one line\n", "*Then* the order holds one line\n*Then* the order holds one line\n")
        fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: twice})
        ids = sorted(node.node_id for node in fixture.practice.reading.in_graph.nodes("Then") if node.get_fact("text") == "the order holds one line")
        expect((len(ids), ids[1] == ids[0] + ":2")).to(equal((2, True)))


_THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: First Sales

**Stories in this increment:**

- *Place Order*

### Increment 2: Change Of Mind

**Stories in this increment:**

- *Cancel Order*
"""


with description("a story map read into the graph with a thin slice beside it") as self:
    with before.all:
        self.reading = RuleFixture(Stories, {"story-map.md": _STORY_MAP, "thin-slice.md": _THIN_SLICE}).practice.reading
        self.edges = self.reading.graph.edges

    with it("should hold each increment under the story map, in the order the thin slice gives them"):
        expect([edge.child.name for edge in self.edges.from_parent("increments", self.reading.in_graph.root)]).to(equal(["First Sales", "Change Of Mind"]))

    with it("should name the thin slice as where each increment was read"):
        expect({node.source.file for node in self.reading.in_graph.nodes("Increment")}).to(equal({"thin-slice.md"}))

    with it("should relate each increment to the stories it delivers"):
        expect([(edge.child.name, [story.child.name for story in self.edges.from_parent("stories", edge.child)]) for edge in self.edges.from_parent("increments", self.reading.in_graph.root)]).to(
            equal([("First Sales", ["Place Order"]), ("Change Of Mind", ["Cancel Order"])])
        )

    with it("should keep each story under its sub-epic"):
        expect([self.edges.direct_parent(story).name for story in self.reading.in_graph.nodes("Story")]).to(equal(["Take Orders", "Take Orders"]))

    with context("kept in the project's .context folder"):
        with before.all:
            reading = RuleFixture(Stories, {".context/story-map.md": _STORY_MAP, ".context/thin-slice.md": _THIN_SLICE}).practice.reading
            self.kept_files = {node.source.file for node in reading.in_graph.nodes("Increment")}

        with it("should name the thin slice from the project, as each story names the story map"):
            expect(self.kept_files).to(equal({".context/thin-slice.md"}))


_MAP_NAMING_ITS_EPICS = (
    "# Story Map\n\n"
    "The stories of returns (Return Books) come from the old map; the selling epics, Take Orders to Sell Books, follow the prototype.\n\n"
    "# (E) Take Orders\n"
    "## (S) Customer --> Place Order\n"
    "# (E) Sell Books\n"
    "## (S) Customer --> Pay Order\n"
    "# (E) Return Books\n"
    "## (S) Customer --> Return Book\n"
)


with description("a story map whose opening prose names its epics, read into the graph") as self:
    with before.all:
        graph = RuleFixture(Stories, {"story-map.md": _MAP_NAMING_ITS_EPICS}).practice.reading.in_graph
        self.epics = [(node.name, node.source.start_line) for node in graph.nodes("Epic")]

    with it("should place each epic at its own heading, in the order the map writes them"):
        expect(sorted(self.epics, key=lambda epic: epic[1])).to(equal([("Take Orders", 5), ("Sell Books", 7), ("Return Books", 9)]))


# Card 9a4a99728aad: asking which files a refresh of one file reads walked each scenario's ancestors for the story test
# that writes it, and the first step up placed every practice's explorer tree, about 4 s of a check of one file on this
# repository's graph. A scenario keeps that story test as its own fact, so nothing above it is read.
with description("the files a refresh of one file reads Stories with, the explorer trees still to be placed") as self:
    with before.all:
        self.fixture, self.read = _read("Place Order", "Cancel Order")
        graph = self.fixture.practice.reading.graph
        tree = self.read.root.tree
        self.placed = []
        self.rebuilt = NodeTree.rebuild
        rebuilt = self.rebuilt
        NodeTree.rebuild = lambda placing, *arguments, **named: (self.placed.append(True) if placing is tree else None, rebuilt(placing, *arguments, **named))[1]
        graph.practices.rebuild_trees()
        self.files = self.fixture.practice.reading.read_with([self.fixture.root / _SCENARIOS_FILE])

    with after.all:
        NodeTree.rebuild = self.rebuilt

    with it("should name the scenarios file among the files read"):
        expect((self.fixture.root / _SCENARIOS_FILE).resolve() in self.files).to(equal(True))

    with it("should place no explorer tree"):
        expect(self.placed).to(equal([]))


def _map_refreshed_alone(map_text: str):
    """The files read, the story test's path, and the story test each scenario keeps as its own fact, once a project
    holding the story map, a scenarios file and a story test writing one of its scenarios refreshed its map alone,
    written as map_text."""
    fixture = RuleFixture(Stories, {MAP: MAP_TEXT, **SUB_EPIC_FILE_HOLDING_BOTH, PYTHON_STORY_TEST: PYTHON_PAY})
    (fixture.root / MAP).write_text(map_text, encoding="utf-8")
    with files_read() as read:
        fixture.practice.reading.graph.refresh([str(fixture.root / MAP)])
    code_files = [node.get_fact(CODE_FILE_FACT) for node in fixture.practice.reading.in_graph.nodes("Scenario") if node.has_fact(CODE_FILE_FACT)]
    return read, (fixture.root / PYTHON_STORY_TEST).resolve(), code_files


# Card 055a899e26f5: a scenario markdown and a story test both write keeps the story test as its own fact, so a refresh of
# the markdown reads the story test too.
with description("the files a refresh of a scenarios file reads Stories with, a story test writing one of its scenarios") as self:
    with before.all:
        # The story test writes only the scenario the markdown writes, so no node of its own is read from it.
        self.fixture = RuleFixture(Stories, {MAP: MAP_TEXT, **SUB_EPIC_FILE_HOLDING_BOTH, PYTHON_STORY_TEST: PYTHON_PAY})
        self.story_test = (self.fixture.root / PYTHON_STORY_TEST).resolve()
        self.code_files = [
            node.get_fact(CODE_FILE_FACT) for node in self.fixture.practice.reading.in_graph.nodes("Scenario") if node.has_fact(CODE_FILE_FACT)
        ]
        self.files = self.fixture.practice.reading.read_with([self.fixture.root / SUB_EPIC_FILE])

    with it("should keep the story test on the scenario both write"):
        expect(self.code_files).to(equal([PYTHON_STORY_TEST]))

    with it("should name the story test among the files read"):
        expect(self.story_test in self.files).to(equal(True))

    # A refresh of the story map alone that renames a story reads again every file a part of that story was read from,
    # the story test only the scenario's fact names among them.
    with context("with a story renamed on the story map, refreshed alone"):
        with before.all:
            self.read, self.map_story_test, _code_files = _map_refreshed_alone(MAP_TEXT.replace("Pay For Order", "Pay For The Order"))

        with it("should read the story test"):
            expect(self.map_story_test in self.read).to(equal(True))

    # Card 2f5349326f11: a refresh of the story map alone that places no story anew reads no story file again, each
    # story keeping the parts the graph holds; on this repository a description written by hand took 23 s.
    with context("with a story added to the story map, refreshed alone"):
        with before.all:
            self.read, self.map_story_test, self.code_files_after = _map_refreshed_alone(MAP_TEXT + "### (S) Shopper --> Keep Receipt\n")

        with it("should read no story test again"):
            expect(self.map_story_test in self.read).to(equal(False))

        with it("should keep the story test on the scenario both write"):
            expect(self.code_files_after).to(equal([PYTHON_STORY_TEST]))

    # Card a9d45fb6a011: a refresh of the story map alone that places no story anew worked out the files of every story's
    # parts, walking every Stories node and edge, though it reads no story's files again: about 0.1 s of a description
    # written on this repository's story map by hand.
    with context("with a description written on the story map by hand, refreshed alone"):
        with before.all:
            from cdd_guidance.practices.stories.model.story_part_files import StoryPartFiles

            worked_out = []
            kept = StoryPartFiles.files_of
            StoryPartFiles.files_of = lambda parts, story: (worked_out.append(story), kept(parts, story))[1]
            try:
                self.read, self.map_story_test, _code_files = _map_refreshed_alone(MAP_TEXT + "\nKept for the shop, by hand.\n")
            finally:
                StoryPartFiles.files_of = kept
            self.parts_worked_out = len(worked_out)

        with it("should read no story test again"):
            expect(self.map_story_test in self.read).to(equal(False))

        with it("should work out no story's parts"):
            expect(self.parts_worked_out).to(equal(0))


_ONE_SCENARIO_NAME_TWICE = (
    "# Sub-epic: Take Orders\n\n"
    f"{_story_heading('Place Order')}\n\n"
    "#### Scenario: On its shelf\n\n"
    "*Given* a book on its shelf\n"
    "*When* the Customer places an order for the book\n"
    "*Then* the order holds one line\n\n"
    "#### Scenario: Order one book\n\n"
    "*Given* a Customer with an empty basket\n"
    "*When* the Customer places an order for one book\n"
    "*Then* the order holds one line\n\n"
    f"{_story_heading('Cancel Order')}\n\n"
    "#### Scenario: On its shelf\n\n"
    "*Given* a book on its shelf\n"
    "*When* the Customer cancels the order for the book\n"
    "*Then* the book is back on sale\n"
)


_ONE_OUTLINE_NAME_TWICE = (
    "# Sub-epic: Take Orders\n\n"
    f"{_story_heading('Place Order')}\n\n"
    "#### Scenario Outline: On its shelf\n\n"
    "*Given* <count> books on their shelf\n"
    "*When* the Customer places an order for them\n"
    "*Then* the order holds <count> lines\n\n"
    "#### Examples\n\n"
    "| scenario | count |\n| --- | --- |\n| one book | 1 |\n\n"
    f"{_story_heading('Cancel Order')}\n\n"
    "#### Scenario Outline: On its shelf\n\n"
    "*Given* <count> books on their shelf\n"
    "*When* the Customer cancels the order for them\n"
    "*Then* the books are back on sale\n\n"
    "#### Examples\n\n"
    "| scenario | count |\n| --- | --- |\n| one book | 3 |\n"
)

_ONE_EXAMPLE_NAME_TWICE = (
    "# Sub-epic: Take Orders\n\n"
    f"{_story_heading('Place Order')}\n\n"
    "### Examples\n\n| book | price |\n| --- | --- |\n| Tiny Tales | 5 |\n\n"
    "#### Scenario: Order one book\n\n*When* the Customer orders it\n*Then* it is sold\n\n"
    f"{_story_heading('Cancel Order')}\n\n"
    "### Examples\n\n| book | reason |\n| --- | --- |\n| Tiny Tales | torn |\n\n"
    "#### Scenario: On its shelf\n\n*When* the Customer cancels it\n*Then* it is back\n"
)

# The story test in code of the Take Orders sub-epic, writing Place Order's On its shelf again.
_STORY_TEST_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.py"
_PLACE_ORDER_ON_ITS_SHELF = '''\
from story_test import given, scenario, story, then, when

with story("Place Order"):
    with scenario("On its shelf"):
        with given("a book on its shelf"):
            book = Book()
        with when("the Customer places an order for the book"):
            order = book.ordered()
        with then("the order holds one line"):
            assert len(order.lines) == 1
'''

# What each step of the two On its shelf scenarios names the scenario it sits in by, in its graph id.
_STEPS_OWNED_BY_THEIR_STORIES = [
    *((f"sell-books/take-orders/cancel-order/on-its-shelf/step-{place}", "Cancel Order/On its shelf") for place in (1, 2, 3)),
    *((f"sell-books/take-orders/place-order/on-its-shelf/step-{place}", "Place Order/On its shelf") for place in (1, 2, 3)),
]


def _step_owners(read) -> list[tuple[str, str]]:
    """The path of each step of a scenario called On its shelf read holds, beside what its id names its scenario by."""
    steps = [node for node in read.nodes() if node.type in ("Given", "When", "Then") and "/on-its-shelf/" in node.path]
    return sorted((node.path, StepId.parse(node.node_id).scenario) for node in steps)


# Card d18279df00df: a scenario's id named its file and its own name only, so the second story's scenario of one name
# joined the first story's node, and only the first story's was on the graph.
with description("a scenarios file whose two stories each have a scenario of one name, read into the graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: _ONE_SCENARIO_NAME_TWICE})
        self.read = self.fixture.practice.reading.in_graph

    with it("should hold a scenario node for each story"):
        expect(sorted(node.path for node in self.read.nodes("Scenario"))).to(equal([
            "sell-books/take-orders/cancel-order/on-its-shelf",
            "sell-books/take-orders/place-order/on-its-shelf",
            "sell-books/take-orders/place-order/order-one-book",
        ]))

    with it("should place each scenario under its own story, with its own steps"):
        expect(sorted(node.path for node in self.read.nodes() if node.type in ("Given", "When", "Then") and "/on-its-shelf/" in node.path)).to(equal([
            "sell-books/take-orders/cancel-order/on-its-shelf/step-1",
            "sell-books/take-orders/cancel-order/on-its-shelf/step-2",
            "sell-books/take-orders/cancel-order/on-its-shelf/step-3",
            "sell-books/take-orders/place-order/on-its-shelf/step-1",
            "sell-books/take-orders/place-order/on-its-shelf/step-2",
            "sell-books/take-orders/place-order/on-its-shelf/step-3",
        ]))

    with it("should keep the id of a scenario whose name no other story of its file has"):
        expect([node.node_id for node in self.read.nodes("Scenario") if node.name == "Order one book"]).to(equal([f"stories:Scenario:{_SCENARIOS_FILE}:Order one book"]))

    with it("should name each scenario's story in the ids of its steps"):
        expect(_step_owners(self.read)).to(equal(_STEPS_OWNED_BY_THEIR_STORIES))

    # Card 260305b8af37: an outline's own example row was called by its outline's name alone, so two outlines of one name
    # under two stories of one file shared one example node, holding the cells of the one read last.
    with context("with an outline of that name under each story, each with its own examples"):
        with before.all:
            self.read = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: _ONE_OUTLINE_NAME_TWICE}).practice.reading.in_graph

        with it("should give each outline its own examples, with its own cells"):
            expect(sorted((node.path, node.get_fact("row")) for node in self.read.nodes("Example"))).to(equal([
                ("sell-books/take-orders/cancel-order/on-its-shelf/one-book", {"scenario": "one book", "count": "3"}),
                ("sell-books/take-orders/place-order/on-its-shelf/one-book", {"scenario": "one book", "count": "1"}),
            ]))

    with context("with a story test in code and the thin slice naming the first story"):
        with before.all:
            self.read = RuleFixture(Stories, {
                "story-map.md": _STORY_MAP, "thin-slice.md": _THIN_SLICE, _SCENARIOS_FILE: _ONE_SCENARIO_NAME_TWICE, _STORY_TEST_FILE: _PLACE_ORDER_ON_ITS_SHELF,
            }).practice.reading.in_graph

        with it("should hold a scenario node for each story"):
            expect(sorted(node.path for node in self.read.nodes("Scenario"))).to(equal([
                "sell-books/take-orders/cancel-order/on-its-shelf",
                "sell-books/take-orders/place-order/on-its-shelf",
                "sell-books/take-orders/place-order/order-one-book",
            ]))

        with it("should name each scenario's story in the ids of its steps"):
            expect(_step_owners(self.read)).to(equal(_STEPS_OWNED_BY_THEIR_STORIES))

    # Card 74c5be121f19 (was 2944b1d6112c): the same of the examples two stories share with their own scenarios.
    with context("with an example of one name in the own table of each story"):
        with before.all:
            self.read = RuleFixture(Stories, {"story-map.md": _STORY_MAP, _SCENARIOS_FILE: _ONE_EXAMPLE_NAME_TWICE}).practice.reading.in_graph

        with it("should give each story its own example, with its own row"):
            expect(sorted((node.path, node.get_fact("row"), node.source.start_line) for node in self.read.nodes("Example"))).to(equal([
                ("sell-books/take-orders/cancel-order/tiny-tales", {"example": "Tiny Tales", "book": "Tiny Tales", "reason": "torn"}, 22),
                ("sell-books/take-orders/place-order/tiny-tales", {"example": "Tiny Tales", "book": "Tiny Tales", "price": "5"}, 9),
            ]))
