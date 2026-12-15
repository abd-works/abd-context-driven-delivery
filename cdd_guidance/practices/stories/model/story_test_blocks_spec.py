"""The block of code one node of a story map is written as in a story test: found where the knowledge graph places the
node, down to its last line indented further in, and for a story the comment lines above it."""
import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_test_blocks import StoryBlockWithComments, StoryTestBlock, inside_long_texts
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph
from harness.graph.location import Location
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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


with description("the block a story map's node is written as in a story test") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / STORY_TEST).parent.mkdir(parents=True)
        (self.root / STORY_TEST).write_text(STORY_TEST_TEXT, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [STORY_TEST])
        nodes = self.graph.practices.named("stories").reading.in_graph.nodes()
        self.nodes = {node.name: node for node in nodes if node.type != "File"}
        self.nodes.update({node.path: node for node in nodes if node.type != "File"})
        writing = Stories().formats.adapter_class("python")().writing
        self.block = lambda name: StoryTestBlock(self.nodes[name], self.graph.file_texts, "python", writing)
        self.written = lambda: (self.root / STORY_TEST).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be its opening line and every line indented under it"):
        expect(self.block("Add one book").text).to(equal(STORY_TEST_TEXT.splitlines()[3:8]))

    with it("should say where lines of its span are written, counted from its first line"):
        place = self.block("Add two books").location_of(1, 2)
        expect((place.file, place.line, place.end_line)).to(equal((STORY_TEST, 10, 11)))

    with it("should be the block at the place it is given, such as the story call a story is headed under"):
        writing = Stories().formats.adapter_class("python")().writing
        block = StoryTestBlock(self.nodes["Add one book"], self.graph.file_texts, "python", writing, Location(STORY_TEST, 9))
        expect(block.text).to(equal(STORY_TEST_TEXT.splitlines()[8:11]))

    with context("of a story, with the comment lines above it"):
        with before.each:
            text = STORY_TEST_TEXT.replace('with story("Add Book"):', '# Story: Add Book\n# Actor: Shopper\nwith story("Add Book"):')
            (self.root / STORY_TEST).write_text(text, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [STORY_TEST])
            story = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.name == "Add Book")
            self.block = StoryBlockWithComments(story, self.graph.file_texts, "python", Stories().formats.adapter_class("python")().writing)

        with it("should begin at the first comment line above its opening line and hold its whole block"):
            expect(self.block.text).to(equal(['# Story: Add Book', '# Actor: Shopper', *STORY_TEST_TEXT.splitlines()[2:]]))


with description("the lines of a story test that go on with a text opened above them") as self:
    with it("should be those between triple quotes, up to the line that closes them, in Python"):
        lines = ['page = """a', "b", '""" + "c"', "d = \'\'\'e\'\'\' + \'\'\'f", "g\'\'\'", "h"]
        expect(list(inside_long_texts(lines, "#"))).to(equal([False, True, True, False, True, False]))

    with it("should be those between backticks, an escaped one left in, in a brace language"):
        expect(list(inside_long_texts(["show(`a", "b \\` c", "`);", "d"], "//"))).to(equal([False, True, True, False]))

    with it("should be none below a mark in a comment or in a text closed on its own line"):
        expect(list(inside_long_texts(['a  # says """', "b = \'\"\"\"\'", "c"], "#"))).to(equal([False] * 3))
        expect(list(inside_long_texts(["a(); // says `", 'b = "`";', "c"], "//"))).to(equal([False] * 3))
