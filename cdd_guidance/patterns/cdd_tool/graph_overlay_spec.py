"""The CDD tool overlay's read of a working copy: the Python side of a CDD tool typed on top of the classes, operations
and properties Clean Engineering reads, as the pattern's schema names them (practices/clean_engineering/model/schema.yaml).
A small package of two annotated classes and a plain one stands for space/session."""

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool among them
from cdd_guidance.patterns.cdd_tool.cdd_tool import CddTool
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import RuleFixture
from harness.graph.schema_conformance import ConformsToSchema

_SHELF = '''from harness.agent_tools.agent_tools import agent_instructions, agent_tool, agent_toolset
from harness.annotations.annotation import hosted_only
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.files import command, skill
from harness.mcp.mcp_annotations import long_call, mcp


@hosted_only
class ShelfLogTools:
    @mcp
    @command(name="mark-shelf")
    @agent_tool
    def mark(self, note: str) -> str:
        return note


class Plain:
    def count(self) -> int:
        return 1


@identity("shelf_file")
@language_adapter(language="typescript")
@agent_toolset
class Shelf(ShelfLogTools, Plain):
    @property
    @data_field
    def title(self) -> str:
        return "t"

    @property
    @data_field(key="count")
    def book_count(self) -> int:
        return 1

    @property
    def hidden(self) -> int:
        return 1

    @long_call
    @mcp
    @agent_tool
    def show(self) -> "Shelf":
        return self

    @agent_tool
    def tidy(self) -> None:
        pass

    @mcp
    @skill
    @agent_instructions
    def guide(self) -> str:
        return ""

    def plain(self) -> None:
        pass
'''


def _typed(fixture: RuleFixture, node_type: str) -> list:
    """The nodes of node_type the overlay put on the fixture's Clean Engineering part of the graph."""
    return fixture.practice.reading.in_graph.nodes(node_type)


def _named(fixture: RuleFixture, node_type: str, name: str):
    found = [node for node in _typed(fixture, node_type) if node.name == name]
    return found[0] if len(found) == 1 else None


def _shared_bases(fixture: RuleFixture, node) -> list[str]:
    """The names of the shared bases node leads to by baseClass, in order."""
    return [edge.child.name for edge in fixture.practice.reading.graph.edges.from_parent("baseClass", node) if edge.child.type == "CddSharedBase"]


def _far_ends(fixture: RuleFixture, kind: str, node) -> list[str]:
    """The names of the nodes the edges of kind leaving node lead to, in order."""
    return [edge.child.name for edge in fixture.practice.reading.graph.edges.from_parent(kind, node)]


with description("the CDD tool overlay reading a package of annotated classes") as self:
    with before.all:
        self.fixture = RuleFixture(CleanEngineering, {"store/__init__.py": "", "store/shop/__init__.py": "", "store/shop/shelf.py": _SHELF})
        graph = self.fixture.practice.reading.graph
        graph.applied_patterns.apply(["cdd_tool"])
        self.overlay = graph.applied_patterns.graph_overlays[0]
        self.overlay.read(graph)

    with after.all:
        self.fixture = None

    with context("that holds a class annotated @agent_toolset"):
        with it("should make the package a domain module, named by its dotted path"):
            expect([node.name for node in _typed(self.fixture, "CddDomainModule")]).to(equal(["store.shop"]))

        with it("should place the class under its domain module"):
            module = _named(self.fixture, "CddDomainModule", "store.shop")
            expect(_far_ends(self.fixture, "domainClasses", module)).to(equal(["Shelf"]))

        with it("should make the class a domain class, and no other class"):
            expect([node.name for node in _typed(self.fixture, "CddDomainClass")]).to(equal(["Shelf"]))

        with it("should link the domain class to the class Clean Engineering read"):
            shelf = _named(self.fixture, "CddDomainClass", "Shelf")
            refined = [edge.child for edge in self.fixture.practice.reading.graph.edges.from_parent("refines", shelf)]
            expect([(node.type, node.name) for node in refined]).to(equal([("OoadClass", "Shelf")]))

        with it("should give the domain class a path of its own, apart from the class it refines"):
            expect(_named(self.fixture, "CddDomainClass", "Shelf").path).to(equal("store-shop/shelf"))

        with it("should leave no two nodes of one file at one path"):
            expect(self.fixture.practice.reading.in_graph.duplicate_paths()).to(equal({}))

        with it("should name its toolset after the class, in kebab case"):
            expect(_named(self.fixture, "CddDomainClass", "Shelf").get_fact("toolset")).to(equal("shelf"))

        with it("should keep the language its @language_adapter names"):
            expect(_named(self.fixture, "CddDomainClass", "Shelf").get_fact("languageAdapter")).to(equal("typescript"))

        with it("should keep what its @identity names"):
            expect(_named(self.fixture, "CddDomainClass", "Shelf").get_fact("identity")).to(equal(["shelf_file"]))

    with context("whose base is annotated @hosted_only and publishes a tool"):
        with it("should make the base a shared base under the domain class"):
            shelf = _named(self.fixture, "CddDomainClass", "Shelf")
            expect(_shared_bases(self.fixture, shelf)).to(equal(["ShelfLogTools"]))

        with it("should type the shared base's operation under the shared base"):
            base = _named(self.fixture, "CddSharedBase", "ShelfLogTools")
            expect(_far_ends(self.fixture, "operations", base)).to(equal(["mark"]))

        with it("should publish the shared base's operation under the domain class's toolset"):
            mark = _named(self.fixture, "CddAgenticOperation", "mark")
            expect(_far_ends(self.fixture, "publishes", mark)).to(equal(["shelf.mark", "/mark-shelf"]))

    with context("whose base is no shared base"):
        with it("should link it by baseClass as Clean Engineering read it, after the shared base"):
            shelf = _named(self.fixture, "CddDomainClass", "Shelf")
            expect(_far_ends(self.fixture, "baseClass", shelf)).to(equal(["ShelfLogTools", "Plain"]))

        with it("should leave it at its own place, not under the domain class"):
            plain = [node for node in _typed(self.fixture, "OoadClass") if node.name == "Plain"][0]
            expect(plain.path).to(equal("store/shop/plain"))

        with it("should be reported by the schema check, which narrows a domain class's base classes to shared bases"):
            gaps = [finding.message for finding in ConformsToSchema().check_practice(RuleCheckContext(self.fixture.practice))]
            expect(gaps).to(contain(
                "CddDomainClass 'Shelf' leads by baseClass to OoadClass 'Plain', and the cdd_tool pattern schema narrows baseClass from the base type to cddSharedBase."
            ))

    with context("whose operations are annotated"):
        with it("should type each operation published as a tool, and no plain one"):
            shelf = _named(self.fixture, "CddDomainClass", "Shelf")
            expect(_far_ends(self.fixture, "operations", shelf)).to(equal(["show", "tidy", "guide"]))

        with it("should type an operation annotated @agent_instructions as agentic instructions"):
            expect([node.name for node in _typed(self.fixture, "CddAgenticInstructions")]).to(equal(["guide"]))

        with it("should link an operation to each CDD annotation its decorators name, in the order code writes them"):
            show = _named(self.fixture, "CddAgenticOperation", "show")
            expect(_far_ends(self.fixture, "annotations", show)).to(equal(["@long_call", "@mcp", "@agent_tool"]))

        with it("should type each annotation declared in CDD's harness as a CDD annotation refining the annotation Clean Engineering read"):
            mcp = _named(self.fixture, "CddAnnotation", "@mcp")
            refined = self.fixture.practice.reading.graph.edges.from_parent("refines", mcp)
            expect([edge.child.get_fact("identity") for edge in refined]).to(equal(["harness.mcp.mcp_annotations.mcp"]))

        with it("should say how code spells a CDD annotation"):
            expect(_named(self.fixture, "CddAnnotation", "@mcp").get_fact("spelled")).to(equal("@mcp"))

        with it("should type no annotation of Python's own as a CDD annotation"):
            expect(_named(self.fixture, "CddAnnotation", "@property")).to(equal(None))

        with it("should say an operation annotated @long_call is a long call"):
            expect(_named(self.fixture, "CddAgenticOperation", "show").get_fact("longCall")).to(equal(True))

        with it("should link an operation back to the class that holds it"):
            expect(_far_ends(self.fixture, "belongsTo", _named(self.fixture, "CddAgenticOperation", "show"))).to(equal(["Shelf"]))

        with it("should link an operation to the domain class it answers"):
            returned = self.fixture.practice.reading.graph.edges.from_parent("returns", _named(self.fixture, "CddAgenticOperation", "show"))
            expect([(edge.child.type, edge.child.name) for edge in returned]).to(equal([("CddDomainClass", "Shelf")]))

        with it("should publish an MCP tool for an operation annotated @mcp"):
            show = _named(self.fixture, "CddAgenticOperation", "show")
            expect(_far_ends(self.fixture, "publishes", show)).to(equal(["shelf.show"]))

        with it("should publish no MCP tool for an operation annotated @agent_tool alone"):
            expect(_far_ends(self.fixture, "publishes", _named(self.fixture, "CddAgenticOperation", "tidy"))).to(equal([]))

        with it("should link each MCP tool back to the operation it is published from"):
            tool = _named(self.fixture, "CddMcpTool", "shelf.show")
            expect(_far_ends(self.fixture, "publishedFrom", tool)).to(equal(["show"]))

        with it("should install a skill for an operation annotated @skill"):
            expect(_far_ends(self.fixture, "publishes", _named(self.fixture, "CddAgenticInstructions", "guide"))).to(contain("guide"))

    with context("whose properties are annotated @data_field"):
        with it("should type each as a data field of the class, and no other property"):
            shelf = _named(self.fixture, "CddDomainClass", "Shelf")
            expect(_far_ends(self.fixture, "dataFields", shelf)).to(equal(["title", "book_count"]))

        with it("should keep the key its @data_field names"):
            expect(_named(self.fixture, "CddDataField", "book_count").get_fact("key")).to(equal("count"))

        with it("should keep the type it answers"):
            expect(_named(self.fixture, "CddDataField", "title").get_fact("valueType")).to(equal("str"))

    with context("read again"):
        with before.all:
            self.overlay.read(self.fixture.practice.reading.graph)

        with it("should hold one node of each"):
            expect(len(_typed(self.fixture, "CddAgenticOperation"))).to(equal(3))

        with it("should record each edge once"):
            expect(_far_ends(self.fixture, "operations", _named(self.fixture, "CddDomainClass", "Shelf"))).to(equal(["show", "tidy", "guide"]))

    with context("refreshed after an operation was added to the file"):
        with before.all:
            self.changed = RuleFixture(CleanEngineering, {"store/__init__.py": "", "store/shop/__init__.py": "", "store/shop/shelf.py": _SHELF})
            graph = self.changed.practice.reading.graph
            graph.applied_patterns.apply(["cdd_tool"])
            graph.applied_patterns.graph_overlays[0].read(graph)
            shelf = self.changed.root / "store" / "shop" / "shelf.py"
            shelf.write_text(_SHELF + "\n    @mcp\n    @agent_tool\n    def empty(self) -> None:\n        pass\n", encoding="utf-8")
            graph.refresh([str(shelf)])

        with it("should type the operation added"):
            shelf = _named(self.changed, "CddDomainClass", "Shelf")
            expect(_far_ends(self.changed, "operations", shelf)).to(equal(["show", "tidy", "guide", "empty"]))

        with it("should keep the shared base under the domain class"):
            expect(_shared_bases(self.changed, _named(self.changed, "CddDomainClass", "Shelf"))).to(equal(["ShelfLogTools"]))

    with context("that holds no class annotated @agent_toolset"):
        with before.all:
            self.plain = RuleFixture(CleanEngineering, {"shop/plain.py": "class Plain:\n    def count(self) -> int:\n        return 1\n"})
            CddTool().graph_overlay.read(self.plain.practice.reading.graph)

        with it("should type nothing"):
            expect(_named(self.plain, "CddDomainModule", "shop")).to(be_none)
