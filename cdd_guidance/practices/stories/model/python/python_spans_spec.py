"""The block a story test writes a story, a scenario or a step as, rendered through the Python adapter: a story pointing
from another actor, a scenario renamed, a step saying something new, and a scenario's examples written over the comment
lines its block carries them on, or put in first in it; a scenario of a shared story file written under its decorator;
a step or a scenario put in among the parts of the block that holds it, and a block taken out, only the lines the edit
changed written, every other line of the file left as it was."""
import shutil
from pathlib import Path

from expects import be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_map import Scenario, Step, StepType, Story
from harness.graph.graph import Graph
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.stories import Stories
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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
# The same story test with its When called in single quotes, and a But in single quotes chained after the And.
QUOTED_TEXT = STORY_TEST_TEXT.replace('with when("the Shopper adds a book"):', "with when('the Shopper adds a book'):").replace(
    '        with and_("the Shopper keeps shopping"):\n            pass\n',
    '        with and_("the Shopper keeps shopping"):\n            pass\n        with but_(\'the Shopper has no card\'):\n            pass\n',
).replace("import and_, scenario", "import and_, but_, scenario")


def _read_again(root: Path) -> Graph:
    """A knowledge graph that reads the story test fresh from root."""
    graph = Graph()
    graph.load_files(str(root), ["stories"], [STORY_TEST])
    return graph


def _lines_held(graph: Graph) -> list:
    """The name of each node graph reads from the story test, beside the lines it places it on."""
    return sorted((node.name, node.source.start_line, node.source.end_line) for node in graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File")


def _changed(was: str, now: str) -> list:
    """Each line now writes otherwise than was, beside the line it was."""
    return [(before, after) for before, after in zip(was.splitlines(), now.splitlines()) if before != after]


with description("the block a story test writes a node as, rendered through the Python adapter") as self:
    with before.all:
        # The first graph of a process makes the practices and their patterns, which no one example is to be timed for.
        Graph().load_files("", ["stories"], [])

    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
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

    with context("of a story, rendered with a new name"):
        with before.each:
            node = self.node(5)
            Story("Add Book").rendered_on(node, node.places["python"], "rename", {"name": "Add A Book"})

        with it("should change only its story comment line and its opening line"):
            expect(_changed(STORY_TEST_TEXT, self.written())).to(equal([("# Story: Add Book", "# Story: Add A Book"), ('with story("Add Book"):', 'with story("Add A Book"):')]))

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
            self.wrote = Scenario("Add two books").rendered_on(node, node.places["python"], "examples_written", {"examples": {"two-books": "two-books"}, "is_outline": False})

        with it("should put the comment line naming its examples in first in its block"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.replace('    with scenario("Add two books"):\n', '    with scenario("Add two books"):\n        # examples: two-books\n')))

        with it("should say it wrote the edit"):
            expect(self.wrote).to(be_true)

    with context("of a scenario, rendered with a step put in"):
        with before.each:
            node = self.node(15)
            self.wrote = Scenario("Add two books").rendered_on(node, node.places["python"], "step_put", {"step": Step("the cart holds two books", StepType.THEN)})
            adapter = Stories().formats.adapter_class("python")
            written = Scenario.kind_written_by(adapter).named("Add two books").standing_on(node)
            self.parts = written.parts_placed(written.span_lines(self.graph.file_texts, node.places["python"]), adapter)

        with it("should put the step's block in after its last step, one level further in than its opening line"):
            expect(self.written()).to(equal(STORY_TEST_TEXT + '        with then("the cart holds two books"):\n            raise NotImplementedError\n'))

        with it("should read the step as the last part of its block, on the lines it was put on"):
            expect([(place.line, place.end_line) for place in self.parts]).to(equal([(16, 17), (18, 19)]))

    with context("of a scenario, rendered with a step chained after the last step of a chain"):
        with before.each:
            node = self.node(6)
            chained = Step("the cart shows the total", StepType.THEN)
            chained.keyword = "And"
            Scenario("Add one book").rendered_on(node, node.places["python"], "step_put", {"step": chained, "after": 5})

        with it("should put the step's block in just after the block of the step that begins at after"):
            expect(self.written().splitlines()[11:14]).to(equal(["            pass", '        with and_("the cart shows the total"):', "            raise NotImplementedError"]))

        with it("should leave the step after the chain below it"):
            expect(self.written().splitlines()[14]).to(equal('        with then("the cart holds the book"):'))

    with context("of a scenario, rendered with a step put after a line no step begins at"):
        with before.each:
            node = self.node(6)
            self.writing = lambda: Scenario("Add one book").rendered_on(node, node.places["python"], "step_put", {"step": Step("the cart is empty", StepType.THEN), "after": 4})

        with it("should refuse the edit, its block having no step there to put it after"):
            expect(self.writing).to(raise_error(OwnLinesNotWritten))

    with context("of a story, rendered with a scenario put in"):
        with before.each:
            node = self.node(5)
            Story("Add Book").rendered_on(node, node.places["python"], "scenario_put", {"scenario": Scenario("Add a gift card")})

        with it("should put the scenario's block in after its last scenario, one level further in than its opening line"):
            expect(self.written()).to(equal(STORY_TEST_TEXT + '    with scenario("Add a gift card"):\n        pass\n'))

    with context("of a step, rendered taken out"):
        with before.each:
            node = self.node(11)
            Step("the Shopper keeps shopping").rendered_on(node, node.places["python"], "remove", {})

        with it("should take out its block and nothing else"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.replace('        with and_("the Shopper keeps shopping"):\n            pass\n', "")))

    with context("of a scenario, rendered taken out"):
        with before.each:
            node = self.node(15)
            Scenario("Add two books").rendered_on(node, node.places["python"], "remove", {})

        with it("should take out its block and nothing else"):
            expect(self.written()).to(equal(STORY_TEST_TEXT.split('    with scenario("Add two books"):')[0]))

    with context("of a story test whose steps are called in single quotes, with a But chained onto a step"):
        with before.each:
            (self.root / STORY_TEST).write_text(QUOTED_TEXT, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [STORY_TEST])
            nodes = [node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File"]
            self.node = lambda line: next(node for node in nodes if node.source.start_line == line)
            self.steps = sorted((node.source.start_line, node.name) for node in nodes if node.type in ("Given", "When", "Then"))

        with it("should read each step call, in either quotes, as a step of its own at the line its block opens on"):
            expect(self.steps[:4]).to(equal([(9, "when the Shopper adds a book"), (11, "and the Shopper keeps shopping"), (13, "but the Shopper has no card"), (15, "then the cart holds the book")]))

        with context("whose single-quoted step says something new"):
            with before.each:
                node = self.node(9)
                Step("the Shopper adds a book").rendered_on(node, node.places["python"], "step_said", {"keyword": "When", "text": "the Shopper adds one book"})

            with it("should write its opening line as the writing writes the step"):
                expect(_changed(QUOTED_TEXT, self.written())).to(equal([("        with when('the Shopper adds a book'):", '        with when("the Shopper adds one book"):')]))

        with context("whose chained But says something new"):
            with before.each:
                node = self.node(13)
                Step("the Shopper has no card").rendered_on(node, node.places["python"], "step_said", {"keyword": "But", "text": "the Shopper has no saved card"})

            with it("should write only the But's opening line"):
                expect(_changed(QUOTED_TEXT, self.written())).to(equal([("        with but_('the Shopper has no card'):", '        with but_("the Shopper has no saved card"):')]))

    with context("of a story, rendered with its second scenario moved before its first"):
        with before.each:
            node = self.node(5)
            # The story's span starts at its comment lines, line 3: its scenarios begin 3 and 12 lines in.
            self.wrote = Story("Add Book").rendered_on(node, node.places["python"], "parts_moved", {"first": 12, "last": 12, "before": 3})

        with it("should write the second scenario's block, every line as it was, above the first's"):
            lines = STORY_TEST_TEXT.splitlines(keepends=True)
            expect(self.written()).to(equal("".join([*lines[:5], *lines[14:], *lines[5:14]])))

        with it("should give each node of the story test the lines a fresh read of it gives"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read_again(self.root))))

    with context("of a scenario, rendered with its Then moved before its When and the And chained onto it"):
        with before.each:
            node = self.node(6)
            Scenario("Add one book").rendered_on(node, node.places["python"], "parts_moved", {"first": 7, "last": 7, "before": 3})

        with it("should write the Then's block above the When's"):
            lines = STORY_TEST_TEXT.splitlines(keepends=True)
            expect(self.written()).to(equal("".join([*lines[:8], *lines[12:14], *lines[8:12], *lines[14:]])))

        with it("should give each node of the story test the lines a fresh read of it gives"):
            expect(_lines_held(self.graph)).to(equal(_lines_held(_read_again(self.root))))

    with context("of a scenario, rendered with a step moved before a line that begins no step"):
        with before.each:
            node = self.node(6)
            self.moving = lambda: Scenario("Add one book").rendered_on(node, node.places["python"], "parts_moved", {"first": 7, "last": 7, "before": 4})

        with it("should refuse the move"):
            expect(self.moving).to(raise_error(OwnLinesNotWritten))


SHARED_STORY_TEST = "story_tests/sell-books/fill-cart/fill-cart.story.shared.py"
SHARED_STORY_TEST_TEXT = '''shared_stories = SharedStories("Fill Cart")


@shared_stories.scenario("Add Book", "Add one book")
def _(s):
    @s.when("the Shopper adds a book")
    def _(world):
        world.cart.add(world.book)


@shared_stories.scenario("Add Book", "Add two books")
def _(s):
    @s.when("the Shopper adds two books")
    def _(world):
        pass
'''


# Card 992358649ed4 (issue #188): a shared story file writes each scenario as a function under its decorator, which the
# Python adapter read as no scenario, so none of its edits was written there.
with description("the function a shared story file writes a scenario as, rendered through the Python adapter") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / SHARED_STORY_TEST).parent.mkdir(parents=True)
        (self.root / SHARED_STORY_TEST).write_text(SHARED_STORY_TEST_TEXT, encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.root), ["stories"], [SHARED_STORY_TEST])
        nodes = [node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File"]
        self.node = lambda line: next(node for node in nodes if node.source.start_line == line)
        self.written = lambda: (self.root / SHARED_STORY_TEST).read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with an outline's rows written"):
        with before.each:
            node = self.node(4)
            self.wrote = Scenario("Add one book").rendered_on(node, node.places["python"], "examples_written", {"examples": {"dune": {"example": "dune", "title": "Dune"}}, "is_outline": True})

        with it("should put the comment lines carrying its rows in first in its function"):
            expect(self.written()).to(equal(SHARED_STORY_TEST_TEXT.replace(
                '@shared_stories.scenario("Add Book", "Add one book")\ndef _(s):\n',
                '@shared_stories.scenario("Add Book", "Add one book")\ndef _(s):\n    # examples: dune\n    # outline-examples: {"dune": {"example": "dune", "title": "Dune"}}\n',
            )))

        with it("should say it wrote the edit"):
            expect(self.wrote).to(be_true)

    with context("renamed"):
        with before.each:
            node = self.node(11)
            Scenario("Add two books").rendered_on(node, node.places["python"], "rename", {"name": "Add a pair of books"})

        with it("should write only its decorator again, naming its story as it did"):
            expect(_changed(SHARED_STORY_TEST_TEXT, self.written())).to(equal([('@shared_stories.scenario("Add Book", "Add two books")', '@shared_stories.scenario("Add Book", "Add a pair of books")')]))


SHARED_STEPS_TEXT = '''shared_stories = SharedStories("Fill Cart")


@shared_stories.scenario("Add Book", "Add one book")
def _(s):
    @s.when("the Shopper adds a book")
    def _(world):
        world.cart.add(world.book)

    @s.then("the cart holds the book")
    def _(world):
        pass
'''


# Theme 6: a step put in or moved in a shared story file was refused, since its steps are decorated functions inside
# the scenario's function and the scenario's span found no part to put a step after.
with description("the steps of a scenario a shared story file writes, rendered through the Python adapter") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / SHARED_STORY_TEST).parent.mkdir(parents=True)
        (self.root / SHARED_STORY_TEST).write_text(SHARED_STEPS_TEXT, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [SHARED_STORY_TEST])
        self.scenario = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.type == "Scenario")
        self.written = lambda: (self.root / SHARED_STORY_TEST).read_text(encoding="utf-8")
        self.read_again = lambda: _lines_held_in(self.graph) == _lines_held_in(_read_shared_again(self.root))
        adapter = Stories().formats.adapter_class("python")
        written = Scenario.kind_written_by(adapter).named("Add one book").standing_on(self.scenario)
        self.parts = lambda: [(place.line, place.end_line) for place in written.parts_placed(written.span_lines(self.graph.file_texts, self.scenario.places["python"]), adapter)]

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with a step put in"):
        with before.each:
            Scenario("Add one book").rendered_on(self.scenario, self.scenario.places["python"], "step_put", {"step": Step("the total is shown", StepType.THEN)})

        with it("should put the step in after its last step as a function under its decorator, a blank line above it"):
            expect(self.written()).to(equal(SHARED_STEPS_TEXT + '\n    @s.then("the total is shown")\n    def _(world):\n        raise NotImplementedError\n'))

        with it("should read the step as the last part of its scenario, from its decorator to its function's last line"):
            expect(self.parts()).to(equal([(6, 8), (10, 12), (14, 16)]))

    with context("with an And chained after its When"):
        with before.each:
            chained = Step("the Shopper keeps shopping", StepType.WHEN)
            chained.keyword = "And"
            Scenario("Add one book").rendered_on(self.scenario, self.scenario.places["python"], "step_put", {"step": chained, "after": 2})

        with it("should put the And in just after the When's function"):
            expect(self.written()).to(equal(SHARED_STEPS_TEXT.replace(
                "world.cart.add(world.book)\n", 'world.cart.add(world.book)\n\n    @s.and_("the Shopper keeps shopping")\n    def _(world):\n        raise NotImplementedError\n')))

        with it("should read the And as the part after the When's, and the Then after it"):
            expect(self.parts()).to(equal([(6, 8), (10, 12), (14, 16)]))

    with context("with its Then moved before its When"):
        with before.each:
            Scenario("Add one book").rendered_on(self.scenario, self.scenario.places["python"], "parts_moved", {"first": 6, "last": 6, "before": 2})

        with it("should write the Then's function, every line as it was, above the When's"):
            expect(self.written()).to(equal(SHARED_STEPS_TEXT.replace(
                '    @s.when("the Shopper adds a book")\n    def _(world):\n        world.cart.add(world.book)\n\n    @s.then("the cart holds the book")\n    def _(world):\n        pass\n',
                '    @s.then("the cart holds the book")\n    def _(world):\n        pass\n\n    @s.when("the Shopper adds a book")\n    def _(world):\n        world.cart.add(world.book)\n')))

        with it("should give each node of the file the lines a fresh read of it gives"):
            expect(self.read_again()).to(be_true)


def _read_shared_again(root: Path) -> Graph:
    """A knowledge graph that reads the shared story file fresh from root."""
    graph = Graph()
    graph.load_files(str(root), ["stories"], [SHARED_STORY_TEST])
    return graph


def _lines_held_in(graph: Graph) -> list:
    """The name of each node graph reads, beside the lines it places it on."""
    return sorted((node.name, node.source.start_line, node.source.end_line) for node in graph.practices.named("stories").reading.in_graph.nodes() if node.type != "File")
