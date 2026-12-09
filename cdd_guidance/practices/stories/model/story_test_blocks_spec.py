"""The block of code one node of a story map is written as in a story test: found where the knowledge graph places the
node, and written over, or given a new block beside or inside it, changing only those lines of the file and moving the
places of the nodes below."""
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_map import Scenario, Step, StepType
from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph

STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.py"
STORY_TEST_TEXT = '''from story_test import and_, scenario, story, then, when

with story("Add Book"):
    with scenario("Add one book"):
        with when("the Shopper adds a book"):
            pass
        with then("the cart holds the book"):
            pass
    with scenario("Add two books"):
        with when("the Shopper adds two books"):
            pass
'''


def _step(text: str, step_type: StepType) -> Step:
    return Step(text, step_type)


with description("the block a story map's node is written as in a story test") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        (self.root / STORY_TEST).parent.mkdir(parents=True)
        (self.root / STORY_TEST).write_text(STORY_TEST_TEXT, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [STORY_TEST])
        nodes = self.graph.practices.named("stories").reading.in_graph.nodes()
        self.nodes = {node.name: node for node in nodes if node.type != "File"}
        self.nodes.update({node.path: node for node in nodes if node.type != "File"})
        writing = Stories().formats.adapter_class("python")().writing
        self.block = lambda name: StoryTestBlock(self.nodes[name], self.graph.file_texts, "python", writing)
        self.first_step = next(node.path for node in nodes if node.type != "File" and node.source.start_line == 5 and "scenario" not in node.type.lower())
        self.written = lambda: (self.root / STORY_TEST).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be its opening line and every line indented under it"):
        expect(self.block("Add one book").text).to(equal(STORY_TEST_TEXT.splitlines()[3:8]))

    with context("that a scenario is put after"):
        with before.each:
            self.place = self.block("Add one book").scenario_put_after(Scenario("Add a gift card"))

        with it("should write the scenario's block just after it, at its indentation"):
            expect(self.written().splitlines()[8]).to(equal('    with scenario("Add a gift card"):'))

        with it("should answer the lines the new block is written on"):
            expect((self.place.file, self.place.line, self.place.end_line)).to(equal((STORY_TEST, 9, 10)))

        with it("should move the place of the scenario below it"):
            expect(self.block("Add two books").text[0]).to(equal('    with scenario("Add two books"):'))

    with context("that a step is put inside a scenario's block"):
        with before.each:
            self.place = self.block("Add two books").step_put_inside(_step("the cart holds two books", StepType.THEN))

        with it("should write the step as the scenario's last step, one level further in"):
            expect(self.written().splitlines()[11:13]).to(equal(['        with then("the cart holds two books"):', "            pass"]))

        with it("should answer the lines the new step is written on"):
            expect((self.place.file, self.place.line, self.place.end_line)).to(equal((STORY_TEST, 12, 13)))

    with context("that a step's words are written over"):
        with before.each:
            self.block(self.first_step).step_said(_step("the Shopper adds one book", StepType.WHEN))

        with it("should change only the step's opening line"):
            changed = [(was, now) for was, now in zip(STORY_TEST_TEXT.splitlines(), self.written().splitlines()) if was != now]
            expect(changed).to(equal([('        with when("the Shopper adds a book"):', '        with when("the Shopper adds one book"):')]))
