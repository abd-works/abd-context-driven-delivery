"""A file changed outside the session while a tool edited it, through the cdd server, in a project whose graph is opened by
names. Every screen shows the tool's edit, before and after the cdd server starts again; the person's words are never
written over; and what joins is joined (card 8821c7a75dd6)."""

import json
import re
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.session_graph import SessionGraph
from space.session.spec_support.throwaway_project import SERVED_SESSIONS, ThrowawayProject

MAP = ".context/story-map.md"
_SUB_EPIC = "sell-books/fill-cart/"
ADD_BOOK = _SUB_EPIC + "add-book"
SCENARIOS = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.md"
STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.py"
FILES = {
    MAP: (
        "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\nAdds one book.\n\n"
        "### (S) Shopper --> Empty Cart\n\nTakes every book out.\n\n## (E) Pay Order\n\n### (S) Shopper --> Pay By Card\n\nPays the order.\n"
    ),
    SCENARIOS: (
        "## Story: Add Book\n\n#### Scenario: Add one book\n\n*Given* the Shopper has an empty cart\n*When* the Shopper adds a book\n*Then* the cart holds one book\n\n"
        "#### Scenario: Add two books\n\n*Given* the Shopper has an empty cart\n*When* the Shopper adds two books\n*Then* the cart holds two books\n"
    ),
    STORY_TEST: (
        'from story_test import given, scenario, story, then, when\n\nwith story("Add Book"):\n    with scenario("Add one book"):\n'
        '        with given("the Shopper has an empty cart"):\n            pass\n        with when("the Shopper adds a book"):\n            pass\n'
        '        with then("the cart holds one book"):\n            pass\n'
    ),
}
_FORMATS = {"story_map": ["markdown"], "scenarios": ["markdown"], "acceptance_tests": ["python"]}
_TOOLSETS = (*(f"cdd_guidance.practices.stories.model.story_map:{kind}" for kind in ("StoryMap", "Epic", "Story", "Scenario", "Step")), "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class HandEditedShop:
    """A throwaway bookshop whose story tools run on a ProjectToolsets, its files changed by hand beside them."""

    def __init__(self) -> None:
        self._project = ThrowawayProject()
        self.root = self._project.root
        (self.root / ".git").mkdir()
        practices = {"stories": {"enabled": True, "fidelities": {fidelity: {"formats": formats} for fidelity, formats in _FORMATS.items()}}}
        session = json.dumps({"name": "main", "workpath": str(self.root), "practices": practices})
        for file, text in {**FILES, ".sessions/main/session.json": session}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self._server_started()

    def _server_started(self) -> None:
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])
        self.call("story-map.show", file=MAP)

    def server_started_again(self) -> None:
        SERVED_SESSIONS.forget_under(self.root)
        self._server_started()

    def by_hand(self, file: str, old: str, new: str) -> None:
        (self.root / file).write_text(self.text(file).replace(old, new, 1), encoding="utf-8")

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def call(self, tool: str, **arguments):
        """tool called as the Story UI calls it, with the writes it leaves for after its answer made."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self._server.answer(tool, call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    @property
    def graph(self):
        return ToolCall({}, self.root).session.session_graph.graph

    def story_names(self) -> list[str]:
        return sorted(node.name for node in self.graph.practices.named("stories").reading.in_graph.nodes("Story"))

    def scenarios_opened(self) -> None:
        self.graph.reads.open_path("stories", ADD_BOOK + "/add-one-book")

    def headings(self, file: str, mark: str) -> list[str]:
        """The file's lines holding mark, a heading's link to its scenarios file shown as its words alone."""
        words = [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line) for line in self.text(file).splitlines()]
        return [line for line in words if mark in line]

    def failure_told(self) -> str:
        return " ".join(each.error for each in self.graph.files_waiting.failures)

    def removed(self) -> None:
        self._project.close()


with description("a story map a person changed by hand") as self:
    with before.each:
        self.shop = HandEditedShop()

    with after.each:
        self.shop.removed()

    with context("that renamed the story a tool then renames") as self:
        with before.each:
            self.shop.by_hand(MAP, "Add Book", "Put Book")
            self.shop.call("story.rename", file=MAP, read_path=ADD_BOOK, name="Add Novel")

        with it("should show the tool's name on the graph"):
            expect(self.shop.story_names()).to(equal(["Add Novel", "Empty Cart", "Pay By Card"]))

        with it("should leave the person's name in the file"):
            expect(self.shop.headings(MAP, "Book")).to(contain("### (S) Shopper --> Put Book"))

        with it("should tell the conflict"):
            expect(self.shop.failure_told()).to(contain("changed outside this session"))

        # No graph is saved by a graph opened by names, so the graph started again has only the files and what the
        # session's folder keeps of the conflict.
        with context("once the cdd server started again with no saved graph") as self:
            with before.each:
                (self.shop.root / ".sessions/main/graph.json").unlink(missing_ok=True)
                self.shop.server_started_again()

            with it("should still show the tool's name on the graph"):
                expect(self.shop.story_names()).to(equal(["Add Novel", "Empty Cart", "Pay By Card"]))

            with it("should still tell the conflict"):
                expect(self.shop.failure_told()).to(contain("changed outside this session"))

        with context("then a tool edits another file") as self:
            with before.each:
                self.shop.scenarios_opened()
                path = next(node.path for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Scenario") if node.name == "Add two books")
                self.file = next(file.relative_to(self.shop.root).as_posix() for file in self.shop.root.glob("story_tests/**/*.test.md"))
                self.shop.call("scenario.rename", file=self.file, read_path=path, name="Add two novels")

            with it("should write the later edit in its file at once"):
                expect(self.shop.headings(self.file, "Scenario:")).to(equal(["#### Scenario: Add one book", "#### Scenario: Add two novels"]))

            with context("then the person puts the line back and a synch runs") as self:
                with before.each:
                    self.shop.by_hand(MAP, "Put Book", "Add Book")
                    self.waiting = [each for each in self.shop.call("graph.synch")["waiting"] if each["format"].startswith("stories/")]

                with it("should write the earlier edit once"):
                    expect(self.shop.headings(MAP, "(S)")).to(equal(["### (S) Shopper --> Add Novel", "### (S) Shopper --> Empty Cart", "### (S) Shopper --> Pay By Card"]))

                with it("should keep the later edit, written once"):
                    expect([line for file in self.shop.root.glob("story_tests/**/*.test.md") for line in self.shop.headings(file.relative_to(self.shop.root).as_posix(), "Scenario:")]).to(equal(["#### Scenario: Add one book", "#### Scenario: Add two novels"]))

                with it("should leave no edit waiting"):
                    expect(self.waiting).to(be_empty)

    with context("that described the story a tool then describes") as self:
        with before.each:
            self.shop.by_hand(MAP, "Adds one book.", "Adds one book, as a gift.")
            self.shop.call("story.edit_description", file=MAP, read_path=ADD_BOOK, description="Adds a novel.")

        with it("should leave the person's words in the file"):
            expect(self.shop.text(MAP)).to(contain("Adds one book, as a gift."))

        with it("should tell the conflict"):
            expect(self.shop.failure_told()).to(contain("changed outside this session"))

    with context("that described the story a tool then removes") as self:
        with before.each:
            self.shop.by_hand(MAP, "Adds one book.", "Adds one book, as a gift.")
            self.shop.call("story.remove", file=MAP, read_path=ADD_BOOK)

        with it("should leave the person's words in the file"):
            expect(self.shop.text(MAP)).to(contain("Adds one book, as a gift."))

        with it("should show the story removed on the graph"):
            expect(self.shop.story_names()).not_to(contain("Add Book"))

    with context("that renamed the sub-epic of the story a tool then renames") as self:
        with before.each:
            self.shop.by_hand(MAP, "Fill Cart", "Fill Basket")
            self.shop.call("story.rename", file=MAP, read_path=ADD_BOOK, name="Add Novel")

        with it("should hold both edits"):
            expect(self.shop.headings(MAP, "Fill") + self.shop.headings(MAP, "--> Add")).to(equal(["## (E) Fill Basket", "### (S) Shopper --> Add Novel"]))

    with context("that gave another actor to the story a tool then renames, on the same line") as self:
        with before.each:
            self.shop.by_hand(MAP, "Shopper --> Add Book", "Reader --> Add Book")
            self.shop.call("story.rename", file=MAP, read_path=ADD_BOOK, name="Add Novel")

        with it("should leave the person's line in the file and tell the conflict, as each changed the one line"):
            expect(self.shop.headings(MAP, "--> Add")).to(equal(["### (S) Reader --> Add Book"]))
            expect(self.shop.failure_told()).to(contain("changed outside this session"))

    with context("that described the story a tool then moves another before") as self:
        with before.each:
            self.shop.by_hand(MAP, "Adds one book.", "Adds one book, as a gift.")
            self.shop.call("story.move_before", file=MAP, read_path=_SUB_EPIC + "empty-cart", other={"file": MAP, "read_path": ADD_BOOK})

        with it("should leave the person's words in the file and tell the conflict, as the move takes those lines away"):
            expect(self.shop.text(MAP)).to(contain("Adds one book, as a gift."))
            expect(self.shop.failure_told()).to(contain("changed outside this session"))


with description("a story test a person changed by hand, whose scenarios file a tool then edits") as self:
    with before.each:
        self.shop = HandEditedShop()
        self.shop.scenarios_opened()

    with after.each:
        self.shop.removed()

    with context("the person having renamed the scenario the tool renames") as self:
        with before.each:
            self.shop.by_hand(STORY_TEST, "Add one book", "Add a gift")
            self.shop.call("scenario.rename", file=SCENARIOS, read_path=ADD_BOOK + "/add-one-book", name="Add one novel")

        with it("should write the tool's name in the scenarios file"):
            expect(self.shop.headings(SCENARIOS, "Scenario:")).to(contain("#### Scenario: Add one novel"))

        with it("should leave the person's name in the story test"):
            expect(self.shop.headings(STORY_TEST, "scenario(")).to(equal(['    with scenario("Add a gift"):']))

    with context("the person having reworded the step the tool rewords") as self:
        with before.each:
            self.shop.by_hand(STORY_TEST, "the cart holds one book", "the cart holds one gift")
            step = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Then") if node.name.endswith("the cart holds one book"))
            self.shop.call("step.rename", file=SCENARIOS, read_path=step.path, name="the cart holds one novel")

        with it("should leave the person's words in the story test"):
            expect(self.shop.headings(STORY_TEST, "then(")).to(equal(['        with then("the cart holds one gift"):']))


with description("a story map and its scenarios file open in an editor while tools edit them, then saved as they were opened") as self:
    with before.all:
        self.shop, self.told = HandEditedShop(), []
        self.shop.scenarios_opened()
        with patch.object(SessionGraph, "_told", lambda _, said, context, chat="": self.told.append(said)):
            self.shop.call("story.edit_description", file=MAP, read_path=_SUB_EPIC + "empty-cart", description="Leaves the cart empty.")
            self.shop.call("epic.new_story", file=MAP, read_path="sell-books/fill-cart", name="Shopper --> Count Books")
            self.shop.call("scenario.rename", file=SCENARIOS, read_path=ADD_BOOK + "/add-one-book", name="Add one novel")
            for file in (MAP, SCENARIOS):
                (self.shop.root / file).write_text(FILES[file], encoding="utf-8")
            self.shop.call("story-map.show", file=MAP)
            self.shop.call("story-map.show", file=MAP)
            self.shop.server_started_again()

    with after.all:
        self.shop.removed()

    with it("should leave the files as they were saved, and show them so"):
        expect([self.shop.text(file) for file in (MAP, SCENARIOS)]).to(equal([FILES[MAP], FILES[SCENARIOS]]))
        expect(self.shop.story_names()).to(equal(["Add Book", "Empty Cart", "Pay By Card"]))

    with it("should tell the chat once, naming each edit, also once the server started again"):
        expect(len(self.told)).to(equal(1))
        expect(self.told[0]).to(contain("edit_description", "new_story", "Count Books", "Add one novel", MAP, SCENARIOS))
