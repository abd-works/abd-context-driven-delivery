"""The block a TypeScript story test writes a story, a scenario or a step as, rendered through the TypeScript adapter:
a story pointing from another actor, a scenario renamed, a scenario's examples put in first in its callback and
written again over the comment lines that carry them, a step saying something new, a step or a scenario put in
among the parts of the block that holds it, a step chained onto another, parts moved, and a block or a chained call
taken out, only the lines the edit changed written, every other line of the file left as it was."""
import shutil
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_map import Scenario, Step, StepType, Story
from harness.graph.graph import Graph
from harness.graph.persistent_node import OwnLinesNotWritten
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts"
STORY_TEST_TEXT = '''import { scenario, story } from "../../story-test";

/**
 * Story: Add Book
 * Actor: Shopper
 */
story("Add Book", () => {
  scenario("Add one book", ({ when, then }) => {
    when("the Shopper adds a book", () => {
      cart.add(book);
    });
    then("the cart holds the book", () => {
      // test code goes here
    }).and("the cart is not empty", () => {
      // test code goes here
    });
  });

  scenario("Add two books", ({ when }) => {
    when("the Shopper adds two books", () => {
      // test code goes here
    });
  });
});
'''
LINES = STORY_TEST_TEXT.splitlines(keepends=True)


def _read(root: Path) -> Graph:
    """A knowledge graph that reads the story test from root."""
    graph = Graph()
    graph.load_files(str(root), ["stories"], [STORY_TEST])
    return graph


def _lines_held(graph: Graph) -> list:
    """The name of each node graph reads from the story test, beside the lines it places it on."""
    return sorted((node.name, node.source.start_line, node.source.end_line) for node in graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File")


def _changed(was: str, now: str) -> list:
    """Each line now writes otherwise than was, beside the line it was."""
    return [(before, after) for before, after in zip(was.splitlines(), now.splitlines()) if before != after]


with description("the block a TypeScript story test writes a node as, rendered through the TypeScript adapter") as self:
    with before.all:
        # The first graph of a process makes the practices and their patterns, which no one example is to be timed for.
        Graph().load_files("", ["stories"], [])

    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / STORY_TEST).parent.mkdir(parents=True)
        (self.root / STORY_TEST).write_text(STORY_TEST_TEXT, encoding="utf-8")
        self.graph = _read(self.root)
        nodes = [node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File"]
        self.node = lambda line: next(node for node in nodes if node.source.start_line == line)
        self.written = lambda: (self.root / STORY_TEST).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    # Card afb2da96b7cb: a scenario's examples had no writer in TypeScript, so an outline's rows waited in the change log.
    with context("of a scenario whose callback carries no examples comment, rendered with an outline's rows written"):
        with before.each:
            node = self.node(19)
            Scenario("Add two books").rendered_on(node, node.places["typescript"], "examples_written", {"examples": {"two": {"count": "2"}}, "is_outline": True})

        with it("should put the comment lines carrying its rows in first in its callback"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.replace(
                '  scenario("Add two books", ({ when }) => {\n',
                '  scenario("Add two books", ({ when }) => {\n    // examples: two\n    // outline-examples: {"two": {"count": "2"}}\n',
            )))

        with context("then rendered with a second row"):
            with before.each:
                node = self.node(19)
                Scenario("Add two books").rendered_on(node, node.places["typescript"], "examples_written", {"examples": {"two": {"count": "2"}, "three": {"count": "3"}}, "is_outline": True})

            with it("should write the comment lines again where they are, every other line as it was"):
                expect(self.written()).to(equal(STORY_TEST_TEXT.replace(
                    '  scenario("Add two books", ({ when }) => {\n',
                    '  scenario("Add two books", ({ when }) => {\n    // examples: two, three\n    // outline-examples: {"two": {"count": "2"}, "three": {"count": "3"}}\n',
                )))

    with context("of a scenario, rendered with a new name"):
        with before.each:
            node = self.node(8)
            Scenario("Add one book").rendered_on(node, node.places["typescript"], "rename", {"name": "Add a book"})

        with it("should write only the name its call is made with, its callback kept"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('  scenario("Add one book", ({ when, then }) => {', "  scenario('Add a book', ({ when, then }) => {")]))

    with context("of a step, rendered saying something new"):
        with before.each:
            node = self.node(9)
            Step("the Shopper adds a book").rendered_on(node, node.places["typescript"], "step_said", {"keyword": "When", "text": "the Shopper adds one book"})

        with it("should write only the words its call is made with"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('    when("the Shopper adds a book", () => {', "    when('the Shopper adds one book', () => {")]))

    with context("of a step chained onto another, rendered saying something new"):
        with before.each:
            node = self.node(14)
            Step("the cart is not empty").rendered_on(node, node.places["typescript"], "step_said", {"keyword": "But", "text": "the cart is not full"})

        with it("should write only its chained call, the closing before it kept"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([('    }).and("the cart is not empty", () => {', "    }).but('the cart is not full', () => {")]))

    with context("of a step, rendered as one chained onto another"):
        with before.each:
            node = self.node(9)
            self.saying = lambda: Step("the Shopper adds a book").rendered_on(node, node.places["typescript"], "step_said", {"keyword": "And", "text": "the Shopper adds a book"})

        with it("should refuse the edit, a statement having no step before it to chain onto"):
            expect(self.saying).to(raise_error(OwnLinesNotWritten))

    with context("of a story, rendered pointing from another actor"):
        with before.each:
            node = self.node(7)
            Story("Add Book").rendered_on(node, node.places["typescript"], "change_actor", {"actor": "Buyer"})

        with it("should write only its doc comment's actor line"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([(" * Actor: Shopper", " * Actor: Buyer")]))

    with context("of a story, rendered pointing from no one"):
        with before.each:
            node = self.node(7)
            Story("Add Book").rendered_on(node, node.places["typescript"], "change_actor", {"actor": ""})

        with it("should take its doc comment's actor line out"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.replace(" * Actor: Shopper\n", "")))

    with context("of a story, rendered with a new name"):
        with before.each:
            node = self.node(7)
            Story("Add Book").rendered_on(node, node.places["typescript"], "rename", {"name": "Add A Book"})

        with it("should change only its doc comment's story line and its call"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([(" * Story: Add Book", " * Story: Add A Book"), ('story("Add Book", () => {', "story('Add A Book', () => {")]))

    with context("of a scenario, rendered with a step put in"):
        with before.each:
            node = self.node(19)
            Scenario("Add two books").rendered_on(node, node.places["typescript"], "step_put", {"step": Step("the cart holds both", StepType.THEN)})

        with it("should put the step's call in after its last step, one level in"):
            put = ["    then('the cart holds both', () => {\n", "      throw new Error(\"not implemented\");\n", "    });\n"]
            taken = LINES[18].replace("({ when })", "({ when, then })")
            expect(self.written()).to(equal("".join([*LINES[:18], taken, *LINES[19:22], *put, *LINES[22:]])))

    with context("of a scenario, rendered with a step chained onto its last statement"):
        with before.each:
            node = self.node(8)
            chained = Step("the cart is light", StepType.THEN)
            chained.keyword = "And"
            # The And of the Then chain is 6 lines into the scenario's block.
            Scenario("Add one book").rendered_on(node, node.places["typescript"], "step_put", {"step": chained, "after": 6})

        with it("should end the chain on the new step's call, the closing before it no longer ending the statement"):
            put = ["      .and('the cart is light', () => {\n", "        throw new Error(\"not implemented\");\n", "      });\n"]
            expect(self.written()).to(equal("".join([*LINES[:15], "    })\n", *put, *LINES[16:]])))

    with context("of a story, rendered with a scenario put in"):
        with before.each:
            node = self.node(7)
            Story("Add Book").rendered_on(node, node.places["typescript"], "scenario_put", {"scenario": Scenario("Add no book")})

        with it("should put the scenario's call in after its last scenario, one level in, parted from it by a blank line as the scenarios before it are"):
            put = ["\n", "  scenario('Add no book', ({ given, when, then }) => {\n", "  });\n"]
            expect(self.written()).to(equal("".join([*LINES[:23], *put, *LINES[23:]])))

    with context("of a story, rendered with its second scenario moved before its first"):
        with before.each:
            node = self.node(7)
            # The story's span starts at its doc comment, line 3: its scenarios begin 5 and 16 lines in.
            Story("Add Book").rendered_on(node, node.places["typescript"], "parts_moved", {"first": 16, "last": 16, "before": 5})

        with it("should write the second scenario's block, every line as it was, above the first's, the blank line that parted them still between them"):
            expect(self.written()).to(equal("".join([*LINES[:7], *LINES[18:23], LINES[17], *LINES[7:17], *LINES[23:]])))

        with it("should give each node of the story test the lines a fresh read of it gives"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read(self.root))))

    with context("of a scenario, rendered with its Then and the step chained onto it moved before its When"):
        with before.each:
            node = self.node(8)
            Scenario("Add one book").rendered_on(node, node.places["typescript"], "parts_moved", {"first": 4, "last": 6, "before": 1})

        with it("should write the Then's statement above the When's"):
            expect(self.written()).to(equal("".join([*LINES[:8], *LINES[11:16], *LINES[8:11], *LINES[16:]])))

        with it("should give each node of the story test the lines a fresh read of it gives"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read(self.root))))

    with context("of a step, taken out"):
        with before.each:
            node = self.node(9)
            Step("the Shopper adds a book").rendered_on(node, node.places["typescript"], "remove", {})

        with it("should take its statement out, every other line as it was"):
            expect(self.written()).to(equal("".join([*LINES[:8], *LINES[11:]])))

    with context("of a step chained onto another, taken out"):
        with before.each:
            node = self.node(14)
            Step("the cart is not empty").rendered_on(node, node.places["typescript"], "remove", {})

        with it("should take its chained call out, the step before it ending the statement"):
            expect(self.written()).to(equal("".join([*LINES[:13], "    });\n", *LINES[16:]])))

    with context("of a scenario, taken out"):
        with before.each:
            node = self.node(19)
            Scenario("Add two books").rendered_on(node, node.places["typescript"], "remove", {})

        with it("should take its block out"):
            expect(self.written()).to(equal("".join([*LINES[:18], *LINES[23:]])))
