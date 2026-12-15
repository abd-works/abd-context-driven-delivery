"""The lines a scenarios file writes a node on, rendered through the markdown adapter: a scenario renamed, described,
with a step saying something new or a step continued, an example's row written or renamed, a story's and a sub-epic's
heading renamed, and an increment of the thin slice renamed, only the lines the edit changed written, every other line
of the file left as it was; an edit the format does not write fails by name, the file left as it was."""

import shutil
from pathlib import Path

from expects import be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.markdown.markup import MarkdownExample
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.markdown.thin_slice import MarkdownIncrement
from cdd_guidance.practices.stories.model.story_map import Epic, Example, Increment, Scenario, Story
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "story-map.md"
_STORY_MAP = (
    "# (E) Sell Books\n"
    "## (E) Take Orders\n"
    "### (S) Customer --> Gift Order\n"
)
_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"
_SCENARIOS = (
    "# Sub-epic: Take Orders\n"
    "\n"
    "## Story: Gift Order\n"
    "\n"
    "#### Scenario: Gift an order\n"
    "\n"
    "*Given* a Customer with an open order  \n"
    "  *And* the order holds a book  \n"
    "*When* the Customer marks the order as a gift  \n"
    "*Then* the order is wrapped  \n"
    "\n"
    "#### Scenario Outline: Gift an order to a named friend\n"
    "\n"
    "A friend is named on the order.\n"
    "\n"
    "*Given* a Customer with an open order\n"
    "*When* the Customer gifts the order to ${friend}\n"
    "*Then* the order ships to ${friend}\n"
    "\n"
    "##### Examples\n"
    "\n"
    "| scenario | friend |\n"
    "| --- | --- |\n"
    "| to a neighbour | Sam |\n"
    "| to a sister | Ann |\n"
)
_THIN_SLICE_FILE = "thin-slice.md"
_THIN_SLICE = (
    "# Thin slicing\n"
    "\n"
    "## Increments\n"
    "\n"
    "### Increment 1: First Sales\n"
    "\n"
    "**Outcome:** customers can order a book.\n"
    "\n"
    "**Stories in this increment:**\n"
    "\n"
    "- *Gift Order* (partly built)\n"
)


def _with_line(text: str, old: str, new: str) -> str:
    """text with the one line old written as new."""
    expect(text.count(old)).to(equal(1))
    return text.replace(old, new)


with description("the lines a scenarios file writes a node on, rendered through the markdown adapter"):
    with before.all:
        # The first graph of a process makes what every later one reuses, so no example is timed with it.
        Graph().load_files(str(SPEC_FOLDERS.made()), ["stories"], [])

    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / _SCENARIOS_FILE).parent.mkdir(parents=True)
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        (self.root / _SCENARIOS_FILE).write_text(_SCENARIOS, encoding="utf-8")
        (self.root / _THIN_SLICE_FILE).write_text(_THIN_SLICE, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE, _SCENARIOS_FILE, _THIN_SLICE_FILE])
        self.stories = self.graph.practices.named("stories").reading.in_graph
        self.node = lambda kind, name: next(node for node in self.stories.nodes() if node.type == kind and node.name == name)
        self.text = lambda: (self.root / _SCENARIOS_FILE).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of a scenario, rendered with a new name"):
        with before.each:
            self.wrote = Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "rename", {"name": "Wrap an order"})

        with it("should change only its heading"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "#### Scenario: Gift an order\n", "#### Scenario: Wrap an order\n")))

        with it("should say it wrote the edit"):
            expect(self.wrote).to(be_true)

    with context("of a scenario, rendered with a description where it had none"):
        with before.each:
            Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "edit_description", {"description": "A gift is wrapped."})

        with it("should put the paragraph between blank lines under its heading"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "#### Scenario: Gift an order\n\n", "#### Scenario: Gift an order\n\nA gift is wrapped.\n\n")))

    with context("of a scenario outline, rendered with its description taken away"):
        with before.each:
            Scenario("Gift an order to a named friend").rendered_on(self.node("Scenario", "Gift an order to a named friend"), None, "edit_description", {"description": ""})

        with it("should keep one blank line between its heading and its first step"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "A friend is named on the order.\n\n", "")))

    with context("of a scenario, rendered with its continuing step saying something new"):
        with before.each:
            Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "step_said", {"at": 1, "keyword": "And", "text": "the order holds two books"})

        with it("should write the step's line again, its indent and its line break kept"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "  *And* the order holds a book  \n", "  *And* the order holds two books  \n")))

    with context("of a scenario, rendered with a step continued after its last step"):
        with before.each:
            Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "continued", {"at": 4, "keyword": "And", "text": "the ribbon is red"})

        with it("should put the step in indented under it, the line above given a line break"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "*Then* the order is wrapped  \n", "*Then* the order is wrapped  \n  *And* the ribbon is red\n")))

    with context("of a scenario outline, rendered with a step continued after its last step, which ends in no line break"):
        with before.each:
            Scenario("Gift an order to a named friend").rendered_on(self.node("Scenario", "Gift an order to a named friend"), None, "continued", {"at": 3, "keyword": "And", "text": "the friend is told"})

        with it("should give the line above a line break and put the step in indented under it"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "*Then* the order ships to ${friend}\n", "*Then* the order ships to ${friend}  \n  *And* the friend is told\n")))

    with context("of a scenario, rendered with a step continued between two of its steps"):
        with before.each:
            Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "continued", {"at": 1, "keyword": "And", "text": "the order is paid"})

        with it("should put the step in indented under the step it continues, ending in a line break"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "  *And* the order holds a book  \n", "  *And* the order is paid  \n  *And* the order holds a book  \n")))

    with context("of an example, rendered with a field written"):
        with before.each:
            Example("to a sister").rendered_on(self.node("Example", "to a sister"), None, "example_written", {"row": {"scenario": "to a sister", "friend": "Anna"}})

        with it("should write only the cell the edit changed in its row"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "| to a sister | Ann |\n", "| to a sister | Anna |\n")))

    with context("of a story, rendered with a new name at the heading its scenarios file names it under"):
        with before.each:
            story = self.node("Story", "Gift Order")
            Story("Gift Order").rendered_on(story, Location(_SCENARIOS_FILE, 3, 3), "rename", {"name": "Wrap Order"})

        with it("should change only that heading"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "## Story: Gift Order\n", "## Story: Wrap Order\n")))

    # Card 9d08cfbe8d98: fourteen Story headings of this repository's scenarios files link to the story map's entry; a
    # rename wrote the heading anew without its link.
    with context("of a story whose heading carries a link, rendered with a new name at that heading"):
        with before.each:
            linked = _with_line(_SCENARIOS, "## Story: Gift Order\n", "## Story: [Gift Order](#story-gift-order)\n")
            (self.root / _SCENARIOS_FILE).write_text(linked, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE, _SCENARIOS_FILE, _THIN_SLICE_FILE])
            self.stories = self.graph.practices.named("stories").reading.in_graph
            Story("Gift Order").rendered_on(self.node("Story", "Gift Order"), Location(_SCENARIOS_FILE, 3, 3), "rename", {"name": "Wrap Order"})

        with it("should change only the name in that heading, its link kept and leading to the heading's new words"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "## Story: Gift Order\n", "## Story: [Wrap Order](#story-wrap-order)\n")))

    with context("of a story, rendered with a description under the heading its scenarios file names it under"):
        with before.each:
            Story("Gift Order").rendered_on(self.node("Story", "Gift Order"), Location(_SCENARIOS_FILE, 3, 3), "edit_description", {"description": "A gift is wrapped."})

        with it("should put the paragraph between blank lines under that heading"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "## Story: Gift Order\n\n", "## Story: Gift Order\n\nA gift is wrapped.\n\n")))

    with context("of an increment of the thin slice, rendered with a new name"):
        with before.each:
            Increment("First Sales").rendered_on(self.node("Increment", "First Sales"), None, "rename", {"name": "First Orders"})

        with it("should change only its heading, its stories' bullets kept as written"):
            expect((self.root / _THIN_SLICE_FILE).read_text(encoding="utf-8")).to(equal(_with_line(_THIN_SLICE, "### Increment 1: First Sales\n", "### Increment 1: First Orders\n")))

    with context("of a sub-epic, rendered with a new name at the heading its scenarios file names it under"):
        with before.each:
            Epic("Take Orders").rendered_on(self.node("SubEpic", "Take Orders"), Location(_SCENARIOS_FILE, 1, 1), "rename", {"name": "Place Orders"})

        with it("should change only that heading"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "# Sub-epic: Take Orders\n", "# Sub-epic: Place Orders\n")))

    with context("of an example, rendered with the column that names it written"):
        with before.each:
            Example("to a sister").rendered_on(self.node("Example", "to a sister"), None, "example_written", {"row": {"scenario": "to an aunt", "friend": "Ann"}})

        with it("should write only its naming cell in its row"):
            expect(self.text()).to(equal(_with_line(_SCENARIOS, "| to a sister | Ann |\n", "| to an aunt | Ann |\n")))

    with context("of a scenario, rendered with an edit its format does not write"):
        with it("should fail naming the edit"):
            expect(lambda: Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "move_before", {})).to(raise_error(OwnLinesNotWritten, contain("move_before")))

        with it("should leave the file as it was"):
            try:
                Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "move_before", {})
            except OwnLinesNotWritten:
                pass
            expect(self.text()).to(equal(_SCENARIOS))


    # Card 728debd590c3: a step continued, or said anew, at a place past the steps its lines hold, as a change the
    # graph's model holds and the file does not, stopped graph.synch with an IndexError. It fails as a write the
    # format cannot make, which the chat is told while every other format writes on.
    with context("of a scenario, rendered with a step continued past the steps its lines hold"):
        with it("should fail naming the edit"):
            expect(lambda: Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "continued", {"at": 9, "keyword": "And", "text": "the ribbon is red"})).to(raise_error(OwnLinesNotWritten, contain("continued")))

        with it("should leave the file as it was"):
            try:
                Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "continued", {"at": 9, "keyword": "And", "text": "the ribbon is red"})
            except OwnLinesNotWritten:
                pass
            expect(self.text()).to(equal(_SCENARIOS))

    with context("of a scenario, rendered with a step said anew past the steps its lines hold"):
        with it("should fail naming the edit"):
            expect(lambda: Scenario("Gift an order").rendered_on(self.node("Scenario", "Gift an order"), None, "step_said", {"at": 9, "keyword": "And", "text": "the order holds two books"})).to(raise_error(OwnLinesNotWritten, contain("step_said")))

with description("the kinds of node the markdown adapter writes"):
    with it("should write an example as a row of a scenarios file's examples table"):
        expect(Example.kind_written_by(MarkdownStoryMap)).to(equal(MarkdownExample))

    with it("should write an increment as a heading of the thin slice"):
        expect(Increment.kind_written_by(MarkdownStoryMap)).to(equal(MarkdownIncrement))
