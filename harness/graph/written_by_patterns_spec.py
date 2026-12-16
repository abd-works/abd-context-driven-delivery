"""A relationship a pattern's schema says how a practice's files write as links (its ``written:`` block) is read as the
practice's own are, by the one reader of those blocks (*WrittenBlocks*): the kind of node gets its link tools for it,
the coverage of the schema by node tools counts it, the graph keeps it as written, and the links a node's files write,
which a removal takes out, hold it where the pattern is applied (card 6893aa2b1e4b)."""

from types import SimpleNamespace

from expects import contain, equal, expect, raise_error
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetMembers
from harness.graph.declared_links import WRITTEN, DeclaredLinks
from harness.graph.declared_tools import LinkDeclaredTwice
from harness.graph.fixtures.written_by_patterns.practices.library import library_kinds
from harness.graph.fixtures.written_by_patterns.practices.library.library_kinds import Bookshelf, Library
from harness.graph.node_links import WrittenLinks
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.persistent_node import PersistentNode
from harness.graph.schema_rules import PracticeSchema
from harness.guidance.node_tool_coverage import NodeToolCoverage

_READING_ROOM = GraphOverlay(SimpleNamespace(pattern="reading_room", key="reading_room",
                                             module_dir=library_kinds.LIBRARY_FOLDER.parents[1] / "patterns" / "reading_room"))


def _relationship(practice, key: str, name: str):
    return next(each for each in practice.schema.types[key].relationships if each.name == name)


with description("a relationship a pattern's schema writes as links of a practice's type") as self:
    with before.all:
        self.library = Library()
        self.library.reading = SimpleNamespace(writers_named={})

    with it("should give the kind that edits the type a link tool for it, beside those of the practice's own schema"):
        expect({"link", "unlink", "relink"} - ToolsetMembers.of(Bookshelf).tool_names).to(equal(set()))
        expect(Bookshelf.link.__doc__).to(contain("by relation, one of recommends or visits"))

    with it("should be counted by the coverage of the schema as one its link tools edit"):
        expect([each for each in NodeToolCoverage(self.library).missing() if each.startswith("shelf.visits ")]).to(equal([]))

    with it("should be kept as written"):
        expect(DeclaredLinks([self.library]).how_kept(self.library, "shelf", _relationship(self.library, "shelf", "visits"))).to(equal(WRITTEN))

    with it("should be written by a node's files where the pattern is applied"):
        expect(PracticeSchema(self.library, (_READING_ROOM,)).written_links("Shelf")).to(equal({"recommends": "recommended_keys", "visits": "visitor_keys"}))

    with it("should not be written by a node's files where the pattern is not applied"):
        expect(PracticeSchema(self.library, ()).written_links("Shelf")).to(equal({"recommends": "recommended_keys"}))


with description("a kind of node that declares in its own table a link its practice's schema declares"):
    with it("should be refused as it is declared, naming the relation"):
        declared = {"__module__": library_kinds.__name__, "schema_types": ("shelf",), "_semantic_type_name": "Shelf",
                    "editable_links": {"recommends": WrittenLinks("recommends", "recommended_keys")}}
        expect(lambda: type("TwiceDeclaredShelf", (PersistentNode,), declared)).to(raise_error(LinkDeclaredTwice, contain("recommends")))
