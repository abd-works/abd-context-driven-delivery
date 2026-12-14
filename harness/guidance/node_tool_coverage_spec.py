"""NodeToolCoverage: which facts and relations a practice's schema names that no node tool changes, read from the
schema, the node classes' tools and the marks each class keeps beside its graph facts."""

from expects import contain, equal, expect
from mamba import before, description, context, it

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.graph.node_links import WrittenLinks
from harness.guidance.node_tools import NodeToolCoverage, PracticeNodeTools
from harness.guidance.schema import Schema

_SCHEMA = """
shelf:
  fidelity: plan
  name: string
  description: string
  sequential_order: number
  colour: string
  books: [book]
  loans: [loan]
  shelvedBy?: [librarian]
  recommends?: [book]
  recommended_keys?: [string]

book:
  fidelity: plan
  name: string
  belongsTo: shelf
  borrowedBy?: [reader]
  title: string

note:
  fidelity: plan
  text: string
"""


class _Library:
    """A practice of shelves and books, enough of one for its node tools to be read: its schema and its tools."""

    schema = Schema(_SCHEMA)

    def __init__(self) -> None:
        self.node_tools = PracticeNodeTools(self)


class _LibraryNode:
    practice_class = _Library


@agent_toolset
class Shelf(_LibraryNode):
    editable_fields = {"colour": str}
    editable_links = {"recommends": WrittenLinks("recommends", "recommended_keys")}
    part_types = ("book",)
    fact_tools = {"book.title": "retitle_book"}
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
    def retitle_book(self, book: str, title: str) -> str:
        """Change a book's title."""
        return title


def _missing() -> list[str]:
    return NodeToolCoverage(_Library()).missing()


with description("the node tool coverage of a practice"):
    with context("whose node class has the tools the convention gives its facts"):
        with it("should find its name, description and order covered"):
            expect(" ".join(_missing())).not_to(contain("shelf.name", "shelf.description", "shelf.sequential_order"))

        with it("should find a fact of its editable fields covered by edit_field"):
            expect(" ".join(_missing())).not_to(contain("shelf.colour"))

        with it("should find a relation its class links by, and the fact that holds its links, covered by its link tools"):
            expect(" ".join(_missing())).not_to(contain("shelf.recommends", "shelf.recommended_keys"))

        with it("should find a relation covered by the tool that adds a node it leads to"):
            expect(" ".join(_missing())).not_to(contain("shelf.books"))

    with context("whose node class lacks a tool for a relation"):
        with it("should name the relation and the class it is missing on"):
            expect(_missing()).to(contain("shelf.loans on Shelf"))

    with context("whose node class marks a fact no tool edits"):
        with it("should leave the marked fact out"):
            expect(" ".join(_missing())).not_to(contain("shelf.shelvedBy"))

    with context("whose node class edits another type as a part of it"):
        with it("should find the part's fact covered by the tool the class names for it"):
            expect(" ".join(_missing())).not_to(contain("book.title"))

        with it("should not give the part the class's own tools by the convention"):
            expect(_missing()).to(contain("book.name on Shelf", "book.belongsTo on Shelf", "book.borrowedBy on Shelf"))

    with context("whose schema names a type no node class edits"):
        with it("should name each of its facts as having no node toolset"):
            expect(_missing()).to(contain("note.text (no node toolset)"))

    with context("whose node class names the schema types it edits"):
        with before.all:
            class Ledger(_LibraryNode):
                schema_types = ("note",)

            self.ledger = Ledger

        with it("should edit those types instead of the type named as the class"):
            expect(_Library().node_tools.edited_types(self.ledger)).to(equal(("note",)))
