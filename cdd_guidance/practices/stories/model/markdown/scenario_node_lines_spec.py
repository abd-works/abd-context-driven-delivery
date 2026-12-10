"""The lines a scenarios document writes a scenario on, moved before another scenario of its story: the blank lines that
part each scenario from the next stay between them, and every node of the file stays on the lines a fresh read gives
it."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines
from harness.graph.graph import Graph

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
        self.root = Path(tempfile.mkdtemp())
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
