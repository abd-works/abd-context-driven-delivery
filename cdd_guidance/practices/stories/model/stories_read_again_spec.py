"""A refresh of story files reads again only the files of the stories they write. An examples module the story tests of
two stories import is none of either story's files: each example a story test takes from it is named by that story test
and placed at its declaration in the module, so a step reworded in one story test reads that story test alone, takes its
examples back by their identity, and leaves the graph a whole read of the same files leaves. Read as both stories'
file, the module read again every story test of its sub-epic, nine files for one scenarios file reworded on this
repository (card 3f1a7a65122c)."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from cdd_guidance.practices.stories.model.fixtures.bookshop_project import _BOOKSHOP, PRACTICES, BookshopWorkingCopy, StoryFilesRead
from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
from cdd_guidance.practices.stories.model.stories_read_again import StoriesReadAgain
from harness.graph.edge import EdgeIndex
from harness.graph.graph import Graph, PracticeNodes
from harness.graph.spec_support import graph_state, state_differences

_PLACE_ORDER = "story_tests/check-out/place-order"
_EXAMPLES = f"{_PLACE_ORDER}/order_examples.py"
_AUTHORIZE = f"{_PLACE_ORDER}/authorize-payment/authorize_payment_story.test.py"
_SUBMIT = f"{_PLACE_ORDER}/submit-order/submit_order_story.test.py"
_EXAMPLES_TEXT = 'SMALL_ORDER = {"order": 1001, "total": 5}\nLARGE_ORDER = {"order": 1002, "total": 900}\nCART_WITH_TINY_TALES = {"book": "Tiny Tales"}\n'
# Another examples module, which declares an order of the same name as the first and comes before it in the project.
_CHECK_OUT_EXAMPLES = "story_tests/check-out/check_examples.py"
_CHECK_OUT_EXAMPLES_TEXT = "SMALL_ORDER = Order.paid_with(card.limit)\n"


def _importing(file: str, imports: str, uses: dict[str, str]) -> str:
    """The Bookshop's story test at file with the import lines imports, each step of uses taking the example its body
    names."""
    text = (_BOOKSHOP / file).read_text(encoding="utf-8")
    text = text.replace("then, when\n", f"then, when\n{imports}", 1)
    for step, body in uses.items():
        old = f'{step}"):\n            pass'
        assert old in text, f"{file} no longer holds {old!r}"
        text = text.replace(old, f'{step}"):\n            {body}', 1)
    return text


_WRITTEN = {
    _EXAMPLES: _EXAMPLES_TEXT,
    _CHECK_OUT_EXAMPLES: _CHECK_OUT_EXAMPLES_TEXT,
    _AUTHORIZE: _importing(_AUTHORIZE, "from order_examples import LARGE_ORDER, SMALL_ORDER\n", {
        "order 1001 with total 5": "order = SMALL_ORDER",
        "order 1002 with total 900": "order = LARGE_ORDER",
    }),
    _SUBMIT: _importing(_SUBMIT, "from order_examples import CART_WITH_TINY_TALES\nfrom check_examples import SMALL_ORDER\n", {
        "cart with Tiny Tales": "cart, order = CART_WITH_TINY_TALES, SMALL_ORDER",
    }),
}


def _edited(project: BookshopWorkingCopy, file: str, old: str, new: str) -> list[str]:
    """Replace old with new in file of project and refresh the graph with that file; answer the files Stories read
    again for it, from the project's root."""
    path = project.root / file
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{file} no longer holds {old!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    read = project.graph.practices.named("stories").reading.read_with([path.resolve()])
    project.graph.refresh([file])
    return sorted(Path(found).resolve().relative_to(project.root).as_posix() for found in read)


class _WalksCounted:
    """How many times every node or every edge of a practice is asked for while it counts."""

    def __init__(self) -> None:
        self.walks = 0
        self._nodes, self._of = PracticeNodes.nodes, EdgeIndex.of

    def __enter__(self) -> "_WalksCounted":
        counted, nodes, of = self, self._nodes, self._of

        def every_node(part, type=None):
            counted.walks += type is None
            return nodes(part, type)

        def every_edge(index, kind=None):
            counted.walks += kind is None
            return of(index, kind)

        PracticeNodes.nodes, EdgeIndex.of = every_node, every_edge
        return self

    def __exit__(self, *_exc) -> None:
        PracticeNodes.nodes, EdgeIndex.of = self._nodes, self._of


def _whole_read(project: BookshopWorkingCopy) -> dict:
    """The state a whole read of project's files as they are now leaves, from nothing."""
    graph = Graph()
    graph.load_files(str(project.root), list(PRACTICES), ["."])
    return graph_state(graph)


with description("a Bookshop working copy whose place-order story tests take their orders from one examples module") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written=_WRITTEN)

    with it("should hold an example of each story test for each example it takes from the module"):
        examples = sorted(node.name for node in self.project.stories.nodes("Example") if node.source.file == _EXAMPLES)
        expect(examples).to(equal(["CART_WITH_TINY_TALES", "LARGE_ORDER", "SMALL_ORDER"]))

    with it("should read an example's members from the module its story test imports it from"):
        small = [node.get_fact("source_reads") for node in self.project.stories.nodes("Example") if node.name == "SMALL_ORDER" and node.source.file == _EXAMPLES]
        expect(small).to(equal([[]]))

    # Card 6a49c46a2354: every Stories node and edge was walked to find the files of the stories one story test writes,
    # 0.16 s of a scenarios step reworded by hand on this repository.
    with it("should find the files read with one story test by walking neither every node nor every edge"):
        again, files = StoriesReadAgain(self.project.graph.practices.named("stories").reading), [(self.project.root / _AUTHORIZE).resolve()]
        # The first ask gathers the nodes by file and the edges by child, which the graph then keeps.
        again.files_with(files)
        with _WalksCounted() as counted:
            again.files_with(files)
        expect(counted.walks).to(equal(0))

    with context("that rewords a Then of one of those story tests"):
        with before.all:
            self.read = _edited(self.project, _AUTHORIZE, 'with then("the Payment Provider answers authorized")', 'with then("the Payment Provider answers that it authorized it")')
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should read again that story test alone"):
            expect(self.read).to(equal([_AUTHORIZE]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    with context("that takes one of the examples it used out of that story test"):
        with before.all:
            self.read = _edited(self.project, _AUTHORIZE, "            order = LARGE_ORDER", "            pass")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))


_STORY_MAP = ".context/story-map.md"


# Card f872a04f3ef5: a story map refreshed with a story test had Stories read every story file again with it, 25 s of a
# refresh of 50 files on this repository; the map is read alone first, then the story test alone.
# A scenarios file, two story tests in code and a shared story file that all write one scenario: the graph reads the
# scenario from the scenarios file, keeps the story test read last as its code and the other as a heading of its story;
# the shared story file, which writes no line of the story itself, gives it an example.
_VIEW_CART = "story_tests/fill-cart/review-cart/view_cart_story.test.md"
_VIEW_CART_TEST = "story_tests/fill-cart/review-cart/view-cart/view_cart_story.test.py"
_VIEW_CART_SHARED = "story_tests/fill-cart/review-cart/review-cart.story.shared.py"
_REVIEW_CART_TEST = "story_tests/fill-cart/review-cart/review_cart_story.test.py"
_VIEW_CART_IN_CODE = '''from story_test import scenario, story, when

# Story: View Cart
with story("View Cart"):
    with scenario("Customer views the Cart"):
        with when("the Customer opens the Cart"):
            cart = {cart}
'''
_VIEW_CART_IN_SHARED = '''from cart_examples import FULL_CART
from story_tests.shared_stories import SharedStories

shared_stories = SharedStories("Review Cart")


@shared_stories.scenario("View Cart", "Customer views the Cart")
def _(s):
    @s.when("the Customer opens the Cart")
    def _(world):
        world.cart = FULL_CART
'''


# Card 277f7e1f10eb: on this repository a story test read again for another story took the lines and the bodies of the
# first story test away from each scenario the two wrote.
with description("a Bookshop working copy whose scenarios file writes a scenario three files of story tests write too") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written={
            _VIEW_CART: "## Story: View Cart\n\n### Scenario: Customer views the Cart\n\n*When* the Customer opens the Cart\n",
            _VIEW_CART_TEST: _VIEW_CART_IN_CODE.format(cart="first_cart()"),
            _REVIEW_CART_TEST: _VIEW_CART_IN_CODE.format(cart="second_cart()"),
            _VIEW_CART_SHARED: _VIEW_CART_IN_SHARED,
            "cart_examples.py": 'FULL_CART = {"books": 9}\n',
        })

    with context("with a step of that scenario reworded in the scenarios file"):
        with before.all:
            self.read = _edited(self.project, _VIEW_CART, "opens the Cart", "looks at the Cart")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should read all three with it"):
            expect(self.read).to(equal(sorted([_VIEW_CART_SHARED, _REVIEW_CART_TEST, _VIEW_CART_TEST, _VIEW_CART])))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))


with description("a Bookshop working copy whose story map and one story test change together") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written=_WRITTEN)
        story_map, authorize = self.project.root / _STORY_MAP, self.project.root / _AUTHORIZE
        heading = "### (S:system) Payment Provider --> Authorize Payment\n"
        story_map.write_text(story_map.read_text(encoding="utf-8").replace(heading, heading + "\nThe Payment Provider holds the money until the Order ships.\n", 1), encoding="utf-8")
        step = 'with then("the Payment Provider answers authorized")'
        authorize.write_text(authorize.read_text(encoding="utf-8").replace(step, 'with then("the Payment Provider answers that it authorized it")', 1), encoding="utf-8")
        with StoryFilesRead(self.project) as read:
            self.project.graph.refresh([_STORY_MAP, _AUTHORIZE])
        self.read = sorted(read.files)
        self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

    with it("should read again that story test alone of the story files"):
        expect(self.read).to(equal([_AUTHORIZE]))

    with it("should hold what a whole read of the same files holds"):
        expect(self.differences).to(equal({}))


_ORDER_CODE = "src/bookshop/order.py"


# Card f872a04f3ef5: a story map refreshed with a code file no Stories node was read from had Stories read the map with
# every story file again, as a refresh of the map with no other file does not: 15 s against 1.2 s on a slice of this
# repository holding its story_tests and harness/graph. Stories reads the map alone, and the code file reads nothing.
with description("a Bookshop working copy whose story map and one code file change together") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written=_WRITTEN)
        story_map, code = self.project.root / _STORY_MAP, self.project.root / _ORDER_CODE
        heading = "### (S:system) Payment Provider --> Authorize Payment\n"
        story_map.write_text(story_map.read_text(encoding="utf-8").replace(heading, heading + "\nThe Payment Provider holds the money until the Order ships.\n", 1), encoding="utf-8")
        code.write_text(code.read_text(encoding="utf-8") + "\n\ndef order_total(order):\n    return order.total\n", encoding="utf-8")
        with StoryFilesRead(self.project) as read:
            self.project.graph.refresh([_STORY_MAP, _ORDER_CODE])
        self.read = sorted(read.files)
        self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

    with it("should read again no story file"):
        expect(self.read).to(equal([]))

    with it("should hold what a whole read of the same files holds"):
        expect(self.differences).to(equal({}))


class _StoryFilesParsed:
    """How many times Stories parses the project's story files, its maps or its story tests, while the count runs."""

    _READS = ("story_map_of", "stories_read_again", "story_map_in")

    def __init__(self) -> None:
        self.times = 0
        self._originals = {name: getattr(ProjectStoryFiles, name) for name in self._READS}

    def __enter__(self) -> "_StoryFilesParsed":
        for name, original in self._originals.items():
            setattr(ProjectStoryFiles, name, self._counted(original))
        return self

    def _counted(self, original):
        counted = self

        def parsing(files, *arguments):
            counted.times += 1
            return original(files, *arguments)

        return parsing

    def __exit__(self, *_exc) -> None:
        for name, original in self._originals.items():
            setattr(ProjectStoryFiles, name, original)


def _code_changed(project: BookshopWorkingCopy, old: str, new: str) -> int:
    """Replace old with new in the order code of project and refresh the graph with that file alone; answer how many
    times Stories parsed the story files for it."""
    code = project.root / _ORDER_CODE
    text = code.read_text(encoding="utf-8")
    assert old in text, f"{_ORDER_CODE} no longer holds {old!r}"
    code.write_text(text.replace(old, new, 1), encoding="utf-8")
    with _StoryFilesParsed() as parsed:
        project.graph.refresh([_ORDER_CODE])
    return parsed.times


# Card 6016e7e26b03: a Clean Engineering edit that opened code files read Stories again over every story file to link
# it, 9 s of an ooad-class.new_member of 10 s on this repository (ProjectStoryFiles.story_map_of under
# StoriesReading.read_working_copy), and the links owed after an edit's answer held the graph's reads for seconds. A code
# file Stories took nothing from changes only what its steps and examples reach, so Stories links again and parses
# no story file.
with description("a Bookshop working copy whose code file alone changes") as self:
    with context("that adds an operation to the Order"):
        with before.all:
            self.project = BookshopWorkingCopy(written=_WRITTEN)
            self.parsed = _code_changed(self.project, "    def pack(self) -> None:", "    def refund(self) -> None:\n        self.status = \"refunded\"\n\n    def pack(self) -> None:")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should parse no story file"):
            expect(self.parsed).to(equal(0))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    with context("that renames the operation a step loads its Order with"):
        with before.all:
            self.project = BookshopWorkingCopy(written=_WRITTEN)
            self.parsed = _code_changed(self.project, "    def load(self, number: str) -> Order:", "    def load_order(self, number: str) -> Order:")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should parse no story file"):
            expect(self.parsed).to(equal(0))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))


_VIEW_BOOK = "story_tests/browse-books/view_book_story.test.md"
_VIEW_BOOK_TEXT = "## Story: View Book\n\n### Scenario: View a Book\n\n*When* the Customer opens TINY_TALES\n\n#### Examples\n\n| example | title |\n| --- | --- |\n| TINY_TALES | Tiny Tales |\n"
# A story test of another story, which declares a constant of the name of that example.
_ADD_BOOK_TEST = "story_tests/browse-books/add-book/add_book_story.test.py"
_ADD_BOOK_TEST_TEXT = 'from story_test import scenario, story, when\n\nTINY_TALES = Book(shelf.first)\n\nwith story("Add Book"):\n    with scenario("Add a Book"):\n        with when("the Shop Clerk adds a Book"):\n            add(TINY_TALES)\n'


# Card 55f0218e9885: an example no file of its story declares took the members read in the first file of the read that
# declares one of its name, so a whole read gave it another story's and a refresh of its own file gave it none.
with description("a Bookshop working copy where another story's test declares a constant of the name of an example") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written={_VIEW_BOOK: _VIEW_BOOK_TEXT, _ADD_BOOK_TEST: _ADD_BOOK_TEST_TEXT})
        _edited(self.project, _VIEW_BOOK, "opens TINY_TALES", "looks at TINY_TALES")
        self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

    with it("should hold what a whole read holds once that example's scenarios file is read again"):
        expect(self.differences).to(equal({}))
