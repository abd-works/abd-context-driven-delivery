"""The lines a scenarios document writes a scenario on, moved before another scenario of its story: the blank lines that
part each scenario from the next stay between them, and every node of the file stays on the lines a fresh read gives
it."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines
from cdd_guidance.practices.stories.model.story_map import Step, StepType
from harness.graph.graph import Graph
from harness.graph.node_lines import NodeLines
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP_FILE = "story-map.md"
STORY_MAP = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n"
SCENARIOS_FILE = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
SCENARIOS = (
    "# Sub-epic: Fill Cart\n"
    "\n"
    "## Story: Add Book\n"
    "\n"
    "#### Scenario: Add one book\n"
    "\n"
    "*When* the Shopper adds a book\n"
    "*Then* the cart holds the book\n"
    "\n"
    "#### Scenario: Add two books\n"
    "\n"
    "*When* the Shopper adds two books\n"
    "*Then* the cart holds both\n"
    "\n"
    "#### Scenario: Add no book\n"
    "\n"
    "*When* the Shopper adds nothing\n"
    "*Then* the cart is empty\n"
)
LINES = SCENARIOS.splitlines(keepends=True)


def _read(root: Path) -> Graph:
    """A knowledge graph that reads the story map and the scenarios file from root."""
    graph = Graph()
    graph.load_files(str(root), ["stories"], [MAP_FILE, SCENARIOS_FILE])
    return graph


def _lines_held(graph: Graph) -> list:
    """The name of each node graph reads from the scenarios file, beside the lines it places it on."""
    return sorted((node.name, node.source.start_line, node.source.end_line) for node in graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File" and node.source.file == SCENARIOS_FILE)


with description("the lines a scenarios document writes a scenario on, moved before another scenario") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / SCENARIOS_FILE).parent.mkdir(parents=True)
        (self.root / MAP_FILE).write_text(STORY_MAP, encoding="utf-8")
        (self.root / SCENARIOS_FILE).write_text(SCENARIOS, encoding="utf-8")
        self.graph = _read(self.root)
        nodes = self.graph.practices.named("stories").reading.in_graph.nodes()
        self.lines = lambda name: ScenarioNodeLines(next(node for node in nodes if node.type == "Scenario" and node.name == name), self.graph.file_texts)
        self.written = lambda: (self.root / SCENARIOS_FILE).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is followed by a blank line, moved before the first"):
        with before.each:
            self.lines("Add two books").move_before(self.lines("Add one book"))

        with it("should move its lines and the blank line after them above the first scenario"):
            expect(self.written()).to(equal("".join([*LINES[:4], *LINES[9:14], *LINES[4:9], *LINES[14:]])))

        with it("should leave every node on the lines a fresh read gives it"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read(self.root))))

    with context("that is its story's last, moved before the first"):
        with before.each:
            self.lines("Add no book").move_before(self.lines("Add one book"))

        with it("should put the blank line that parted it from the one above just after it"):
            expect(self.written()).to(equal("".join([*LINES[:4], *LINES[14:18], "\n", *LINES[4:13]])))

        with it("should leave every node on the lines a fresh read gives it"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read(self.root))))


BROKEN_SCENARIOS = (
    "# Sub-epic: Fill Cart\n"
    "\n"
    "## Story: Add Book\n"
    "\n"
    "#### Scenario: Add one book\n"
    "\n"
    "*Given* an empty cart  \n"
    "*When* the Shopper adds a book  \n"
    "*Then* the cart holds the book  \n"
    "  *And* the cart shows one line\n"
    "\n"
    "#### Scenario: Add no book\n"
    "\n"
    "*When* the Shopper adds nothing  \n"
    "*Then* the cart is empty\n"
)
BROKEN_LINES = BROKEN_SCENARIOS.splitlines(keepends=True)


def _step_lines(graph: Graph, scenario: str, held: str) -> tuple:
    """The lines of the scenario named scenario, and those of its step, or a step chained onto one, whose line holds
    held."""
    nodes = graph.practices.named("stories").reading.in_graph.nodes()
    owner = next(node for node in nodes if node.type == "Scenario" and node.name == scenario)
    step = next(node for node in nodes if node.source is not None and node.source.file == SCENARIOS_FILE and node.type not in ("Scenario", "File") and held in node.name)
    return ScenarioNodeLines(owner, graph.file_texts), NodeLines(step, graph.file_texts)


with description("the lines a scenarios document writes a scenario on, a step of it taken out") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / SCENARIOS_FILE).parent.mkdir(parents=True)
        (self.root / MAP_FILE).write_text(STORY_MAP, encoding="utf-8")
        (self.root / SCENARIOS_FILE).write_text(BROKEN_SCENARIOS, encoding="utf-8")
        self.graph = _read(self.root)
        self.written = lambda: (self.root / SCENARIOS_FILE).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is its scenario's last step"):
        with before.each:
            scenario, step = _step_lines(self.graph, "Add no book", "the cart is empty")
            scenario.step_taken_out(step)

        with it("should write the step left last without the line break a step another step follows ends in"):
            expect(self.written()).to(equal("".join([*BROKEN_LINES[:13], "*When* the Shopper adds nothing\n"])))

    with context("that is a step chained onto its scenario's last step, the last line of its steps"):
        with before.each:
            scenario, step = _step_lines(self.graph, "Add one book", "the cart shows one line")
            scenario.step_taken_out(step)

        with it("should write the step it was chained onto without the line break"):
            expect(self.written()).to(equal("".join([*BROKEN_LINES[:8], "*Then* the cart holds the book\n", *BROKEN_LINES[10:]])))

    with context("that another step follows"):
        with before.each:
            scenario, step = _step_lines(self.graph, "Add one book", "the Shopper adds a book")
            scenario.step_taken_out(step)

        with it("should keep the line break of the step above it"):
            expect(self.written()).to(equal("".join([*BROKEN_LINES[:7], *BROKEN_LINES[8:]])))


DESCRIBED_SCENARIOS = (
    "# Sub-epic: Fill Cart\n"
    "\n"
    "## Story: Add Book\n"
    "\n"
    "#### Scenario: Add one book\n"
    "\n"
    "A book is added from its page.\n"
    "\n"
    "#### Scenario: Add no book\n"
    "\n"
    "*When* the Shopper adds nothing\n"
)
DESCRIBED_LINES = DESCRIBED_SCENARIOS.splitlines(keepends=True)


def _step_saying(text: str, keyword: str) -> Step:
    """A step of keyword saying text, as scenario.new_step adds one."""
    step = Step(text, StepType(keyword.lower()), 1)
    step.keyword = keyword
    return step


# Card 10009186a00f, changes 1534-1537: scenario.edit_description then scenario.new_step in one graph.batch wrote the step
# just under the heading and the description after it.
with description("the lines a scenarios document writes a scenario on, a step put after its steps") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / SCENARIOS_FILE).parent.mkdir(parents=True)
        (self.root / MAP_FILE).write_text(STORY_MAP, encoding="utf-8")
        (self.root / SCENARIOS_FILE).write_text(DESCRIBED_SCENARIOS, encoding="utf-8")
        self.graph = _read(self.root)
        self.written = lambda: (self.root / SCENARIOS_FILE).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of a scenario with a description and no steps yet"):
        with before.each:
            owner = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type == "Scenario" and node.name == "Add one book")
            ScenarioNodeLines(owner, self.graph.file_texts).step_put_after_its_steps(_step_saying("the Shopper adds a book", "When"))

        with it("should write the step under the description, parted from it by a blank line"):
            expect(self.written()).to(equal("".join([*DESCRIBED_LINES[:7], "\n", "*When* the Shopper adds a book\n", *DESCRIBED_LINES[7:]])))
