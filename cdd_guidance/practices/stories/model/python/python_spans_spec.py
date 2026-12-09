"""The block a story test writes a story, a scenario or a step as, rendered through the Python adapter: a story pointing
from another actor, a scenario renamed, a step saying something new, and a scenario's examples written over the comment
lines its block carries them on, only the lines the edit changed written, every other line of the file left as it
was."""
import shutil
import tempfile
from pathlib import Path

from expects import be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_map import Scenario, Step, Story
from harness.graph.graph import Graph
from harness.graph.persistent_node import OwnLinesNotWritten

STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.py"
STORY_TEST_TEXT = '''from story_test import and_, scenario, story, then, when

# Story: Add Book
# Actor: Shopper
with story("Add Book"):
    with scenario("Add one book"):
        # examples: one-book
        # scenario-examples: {"one-book": {"title": "Dune"}}
        with when("the Shopper adds a book"):
            cart.add(book)
        with and_("the Shopper keeps shopping"):
            pass
        with then("the cart holds the book"):
            pass
    with scenario("Add two books"):
        with when("the Shopper adds two books"):
            pass
'''


def _changed(was: str, now: str) -> list:
    """Each line now writes otherwise than was, beside the line it was."""
    return [(before, after) for before, after in zip(was.splitlines(), now.splitlines()) if before != after]


with description("the block a story test writes a node as, rendered through the Python adapter") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        (self.root / STORY_TEST).parent.mkdir(parents=True)
        (self.root / STORY_TEST).write_text(STORY_TEST_TEXT, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [STORY_TEST])
        nodes = [node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File"]
        self.node = lambda line: next(node for node in nodes if node.source.start_line == line)
        self.written = lambda: (self.root / STORY_TEST).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of a scenario, rendered with a new name"):
        with before.each:
            node = self.node(6)
            self.wrote = Scenario("Add one book").rendered_on(node, node.places["python"], "rename", {"name": "Add a book"})

        with it("should change only its opening line"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('    with scenario("Add one book"):', '    with scenario("Add a book"):')]))

        with it("should say it wrote the edit"):
            expect(self.wrote).to(be_true)

    with context("of a story, rendered pointing from another actor"):
        with before.each:
            node = self.node(5)
            Story("Add Book").rendered_on(node, node.places["python"], "change_actor", {"actor": "Buyer"})

        with it("should change only its actor comment line"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([("# Actor: Shopper", "# Actor: Buyer")]))

    with context("of a story, rendered pointing from no one"):
        with before.each:
            node = self.node(5)
            Story("Add Book").rendered_on(node, node.places["python"], "change_actor", {"actor": ""})

        with it("should take its actor comment line out"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.replace("# Actor: Shopper\n", "")))

    with context("of a step, rendered saying something new"):
        with before.each:
            node = self.node(9)
            Step("the Shopper adds a book").rendered_on(node, node.places["python"], "step_said", {"keyword": "When", "text": "the Shopper adds one book"})

        with it("should write its opening line as the writing writes the step, its body kept"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('        with when("the Shopper adds a book"):', '        with when("the Shopper adds one book"):')]))

    with context("of a step, rendered opening with another keyword"):
        with before.each:
            node = self.node(13)
            Step("the cart holds the book").rendered_on(node, node.places["python"], "step_said", {"keyword": "And", "text": "the cart holds the book"})

        with it("should open its block with the call of its new keyword"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('        with then("the cart holds the book"):', '        with and_("the cart holds the book"):')]))

    with context("of a scenario, rendered with its examples written"):
        with before.each:
            node = self.node(6)
            self.wrote = Scenario("Add one book").rendered_on(node, node.places["python"], "examples_written", {"examples": {"one-book": {"title": "Dune Messiah"}}, "is_outline": False})

        with it("should write only the comment line that carries the example's values"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('        # scenario-examples: {"one-book": {"title": "Dune"}}', '        # scenario-examples: {"one-book": {"title": "Dune Messiah"}}')]))

    with context("of a scenario whose block carries no examples comment, rendered with examples written"):
        with before.each:
            node = self.node(15)
            self.writing = lambda: Scenario("Add two books").rendered_on(node, node.places["python"], "examples_written", {"examples": {"two-books": "two-books"}, "is_outline": False})

        with it("should refuse the edit, its block having no lines for the examples"):
            expect(self.writing).to(raise_error(OwnLinesNotWritten))

        with it("should leave the story test as it was"):
            try:
                self.writing()
            except OwnLinesNotWritten:
                pass
            expect(self.written()).to(equal(STORY_TEST_TEXT))
