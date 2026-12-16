"""NodeToolCoverage: which edits of the nodes a practice's schema names no node tool makes, a fact changed, a link added,
changed or removed, a child added, moved or removed, read from the schema, the node classes' tools and the marks each
class keeps beside its graph facts."""

from pathlib import Path
from types import SimpleNamespace

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.guidance.node_tool_coverage import NodeToolCoverage
from harness.guidance.node_tools import PracticeNodeTools
from harness.guidance.schema import Schema

_SCHEMA = """
shelf:
  fidelity: plan
  name: string
  description: string
  sequential_order: number
  colour: string
  books: [book]
  shelvedBy?: [librarian]
  recommends?: [novel]
  recommended_keys?: [string]
  visits?: [reader]
  holds?: [reader]
  sections?: [room]
  belongsTo: library
  written:
    - recommends: recommended_keys

book:
  fidelity: plan
  name: string
  belongsTo: shelf
  title: string

loan:
  fidelity: plan
  text: string
  belongsTo: shelf

stamp:
  fidelity: plan
  belongsTo: shelf
"""


class _Library:
    """A practice of shelves and books, enough of one for its node tools to be read: its schema and its tools."""

    key = "library"
    module_dir = Path(__file__).resolve().parent
    schema = Schema(_SCHEMA)
    extends = ""

    def __init__(self) -> None:
        self.node_tools = PracticeNodeTools(self)


class _LibraryNode:
    practice_class = _Library


@agent_toolset
class Shelf(_LibraryNode):
    editable_fields = {"colour": str}
    part_types = ("book",)
    fact_tools = {"book.title": "retitle_book", "holds": "add_hold", "belongsTo": "send_to"}
    facts_not_edited = {"shelvedBy": "derived: read from the rota"}

    @agent_tool
    def rename(self, name: str) -> str:
        """Rename the shelf."""
        return name

    @agent_tool
    def edit_description(self, text: str) -> str:
        """Describe the shelf."""
        return text

    @agent_tool
    def move_before(self, other: str) -> str:
        """Move the shelf before another."""
        return other

    @agent_tool
    def send_to(self, library: str) -> str:
        """Send the shelf to another library."""
        return library

    @agent_tool
    def edit_field(self, field: str, text: str) -> str:
        """Edit one of its fields."""
        return text

    @agent_tool
    def link(self, relation: str, target: str) -> str:
        """Link it to another."""
        return target

    @agent_tool
    def unlink(self, relation: str, target: str) -> str:
        """Take a link out."""
        return target

    @agent_tool
    def relink(self, relation: str, old: str, new: str) -> str:
        """Change a link."""
        return new

    @agent_tool
    def new_book(self, name: str) -> str:
        """Add a book."""
        return name

    @agent_tool
    def move_book_to(self, book: str, shelf: str) -> str:
        """Move a book to another shelf."""
        return shelf

    @agent_tool
    def remove_book(self, book: str) -> str:
        """Take a book out."""
        return book

    @agent_tool
    def add_hold(self, reader: str) -> str:
        """Hold a book for a reader."""
        return reader

    @agent_tool
    def remove_hold(self, reader: str) -> str:
        """Let a reader's hold go."""
        return reader

    @agent_tool
    def set_sections(self, rooms: str) -> str:
        """Set the rooms it stands in."""
        return rooms

    @agent_tool
    def retitle_book(self, book: str, title: str) -> str:
        """Change a book's title."""
        return title


@agent_toolset
class Stamp(_LibraryNode):
    """A stamp a shelf's link tools put on it and take off, as a context mapping is the integration its local aggregate's
    link tools write."""

    fact_tools = {"belongsTo": "shelf.link"}


class _School:
    """A practice that extends the library's, whose desks are shelves."""

    key = "school"
    module_dir = Path(__file__).resolve().parent
    schema = Schema("desk:\n  is: shelf\n  fidelity: plan\n  name: string\n")
    extends = "library"

    def __init__(self) -> None:
        self.node_tools = PracticeNodeTools(self)
        self.working_set = SimpleNamespace(extended=_Library())


@agent_toolset
class Desk(Shelf):
    practice_class = _School

    def set_sections(self, rooms: str) -> str:
        """Not a tool here: a desk stands where its room's plan says."""
        return rooms


def _missing() -> list[str]:
    return NodeToolCoverage(_Library()).missing()


class _ToolsWithout(PracticeNodeTools):
    """The library's node tools with one taken out."""

    def __init__(self, practice: _Library, taken_out: str) -> None:
        super().__init__(practice)
        self._taken_out = taken_out

    def tools_of(self, node_class: type) -> list[str]:
        return [tool for tool in super().tools_of(node_class) if tool != self._taken_out]


def _missing_without(tool: str, fact: str) -> list[str]:
    """What is missing of fact once the library's node class has no tool of that name."""
    library = _Library()
    library.node_tools = _ToolsWithout(library, tool)
    return [each for each in NodeToolCoverage(library).missing() if each.startswith(f"{fact} ")]


with description("the node tool coverage of a practice") as self:
    with context("whose node class has a tool for each edit of a fact, a link and a child"):
        with before.all:
            self.missing = {each.partition(" ")[0] for each in _missing()}

        with it("should find its name, description and order covered"):
            expect(self.missing & {"shelf.name", "shelf.description", "shelf.sequential_order"}).to(equal(set()))

        with it("should find a fact of its editable fields covered by edit_field"):
            expect(self.missing & {"shelf.colour"}).to(equal(set()))

        with it("should find a relation its class links by, and the fact that holds its links, covered by its link tools"):
            expect(self.missing & {"shelf.recommends", "shelf.recommended_keys"}).to(equal(set()))

        with it("should find a child covered by the tools named to add, move and remove one"):
            expect(self.missing & {"shelf.books", "book.belongsTo"}).to(equal(set()))

    with context("whose node class lacks the tool of one edit"):
        with it("should ask for the fact no tool changes"):
            expect(_missing_without("edit_field", "shelf.colour")).to(equal(["shelf.colour changed on Shelf"]))

        with it("should ask for the one edit of a link no tool makes"):
            expect(_missing_without("relink", "shelf.recommends")).to(equal(["shelf.recommends changed on Shelf"]))

        with it("should ask for a child's add, its move and its removal apart"):
            for tool, edit in {"new_book": "added", "move_book_to": "moved", "remove_book": "removed"}.items():
                expect(_missing_without(tool, "book.belongsTo")).to(equal([f"book.belongsTo {edit} on Shelf"]))

    with context("whose node class names the tool that moves a node under another parent"):
        with it("should find the move covered by that tool, and ask for it once the tool is gone"):
            moved = "shelf.belongsTo moved on Shelf"
            expect((moved in _missing(), moved in _missing_without("send_to", "shelf.belongsTo"))).to(equal((False, True)))

    with context("whose node class names another toolset's published tool for its place"):
        with it("should find its add, its move and its removal covered by that toolset"):
            expect([each for each in _missing() if each.startswith("stamp.belongsTo")]).to(equal([]))

    with context("whose node class has no tool for a relation"):
        with it("should ask for each edit of a link, of the node class that lacks it"):
            expect(_missing()).to(contain("shelf.visits added on Shelf", "shelf.visits changed on Shelf", "shelf.visits removed on Shelf"))

    with context("whose node class names a tool that adds a link"):
        with it("should find the link's removal covered by the tool paired with it, and ask for its change"):
            expect([each for each in _missing() if each.startswith("shelf.holds")]).to(equal(["shelf.holds changed on Shelf"]))

    with context("whose node class names a tool that sets a relation whole"):
        with it("should find each edit of its links covered"):
            expect("; ".join(_missing())).not_to(contain("shelf.sections"))

    with context("whose node class marks a fact no tool edits"):
        with it("should leave the marked fact out"):
            expect("; ".join(_missing())).not_to(contain("shelf.shelvedBy"))

    with context("whose node class edits another type as a part of it"):
        with it("should find the part's fact covered by the tool the class names for it"):
            expect("; ".join(_missing())).not_to(contain("book.title"))

        with it("should not give the part the class's own tools by the convention"):
            expect(_missing()).to(contain("book.name changed on Shelf"))

    with context("whose schema names a type no node class edits"):
        with it("should name it once, with its facts"):
            expect(_missing()).to(contain("loan (no node toolset): text, belongsTo"))

    with context("whose types are an extended practice's"):
        with before.all:
            self.missing = NodeToolCoverage(_School()).missing()

        with it("should ask its class for the edits the extended practice's class makes of a fact it takes"):
            expect(self.missing).to(equal(["shelf.sections added on Desk", "shelf.sections changed on Desk", "shelf.sections removed on Desk"]))

    with context("whose node class names the schema types it edits"):
        with before.all:
            class Ledger(_LibraryNode):
                schema_types = ("loan",)

            self.ledger = Ledger

        with it("should edit those types instead of the type named as the class"):
            expect(_Library().node_tools.edited_types(self.ledger)).to(equal(("loan",)))
