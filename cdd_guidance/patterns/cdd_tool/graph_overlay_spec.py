"""The CDD tool overlay's read of a working copy: the Python side of a CDD tool typed on top of the classes, operations
and properties Clean Engineering reads, as the pattern's schema names them (practices/clean_engineering/model/schema.yaml).
A small package of two annotated classes and a plain one stands for space/session."""

import tempfile
from pathlib import Path

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool among them
from cdd_guidance.patterns.cdd_tool.cdd_tool import CddTool
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.graph import Graph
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


# The installer's classes as harness writes them, cut down: each Installation names the annotation class it publishes
# with in its class statements (destination = Mcp), as McpInstallation, SkillInstallation and CommandInstallation do.
_HARNESS = {
    "harness/__init__.py": "",
    "harness/annotations/__init__.py": "",
    "harness/annotations/annotation.py": "class Annotation:\n    flag = ''\n\n\nclass Destination(Annotation):\n    channel = ''\n\n\nclass HostedOnly(Annotation):\n    flag = '_hosted_only'\n\n\nhosted_only = HostedOnly\n",
    "harness/agent_tools/__init__.py": "",
    "harness/agent_tools/agent_tools.py": "from harness.annotations.annotation import Annotation\n\n\nclass AgentToolset(Annotation):\n    flag = '_toolset'\n\n\nclass AgentTool(Annotation):\n    flag = '_tool'\n\n\nagent_toolset = AgentToolset\nagent_tool = AgentTool\n",
    "harness/mcp/__init__.py": "",
    "harness/mcp/mcp_annotations.py": "from harness.annotations.annotation import Destination\n\n\nclass Mcp(Destination):\n    channel = 'mcp'\n\n\nmcp = Mcp\n",
    "harness/mcp/mcp_server.py": "from harness.installation.destination import RegisteredChannel\nfrom harness.mcp.mcp_annotations import Mcp\n\n\nclass McpInstallation(RegisteredChannel):\n    destination = Mcp\n\n    def write(self, tool) -> None:\n        pass\n",
    "harness/installation/__init__.py": "",
    "harness/installation/destination.py": "class InstallPlace:\n    def wrote(self, written) -> None:\n        pass\n\n\nclass Installation(InstallPlace):\n    destination = None\n\n    def write(self, tool) -> None:\n        raise NotImplementedError\n\n\nclass RegisteredChannel(Installation):\n    server = None\n",
    "harness/installation/files.py": "from harness.annotations.annotation import Destination\nfrom harness.installation.destination import Installation\n\n\nclass Command(Destination):\n    channel = 'command'\n\n\nclass Skill(Destination):\n    channel = 'skill'\n\n\nskill = Skill\ncommand = Command\n\n\nclass FileInstallation(Installation):\n    def write(self, tool) -> None:\n        pass\n\n\nclass SkillInstallation(FileInstallation):\n    destination = Skill\n\n\nclass CommandInstallation(FileInstallation):\n    destination = Command\n",
    "harness/installation/installer.py": "class Installer:\n    def install(self) -> None:\n        pass\n",
    "harness/installation/language_adapter.py": "from harness.installation.destination import InstallPlace\n\n\nclass GeneratedPlaces:\n    def place(self, name: str) -> str:\n        return name\n\n\nclass TypeScriptToolset:\n    def render(self) -> dict:\n        return {}\n\n\nclass TypeScriptViews:\n    def render(self) -> list:\n        return []\n\n\nclass LanguageAdapters(InstallPlace):\n    def write_all(self) -> list:\n        return []\n",
    "store/__init__.py": "",
    "store/shop/__init__.py": "",
    "harness/installation/data_class.py": "from harness.annotations.annotation import Annotation\n\n\nclass LanguageAdapter(Annotation):\n    flag = '_language_adapter'\n\n\nlanguage_adapter = LanguageAdapter\n",
    "store/shop/shelf.py": "from harness.agent_tools.agent_tools import agent_tool, agent_toolset\nfrom harness.installation.data_class import language_adapter\nfrom harness.installation.files import command, skill\nfrom harness.mcp.mcp_annotations import mcp\n\n\n@language_adapter(language='typescript')\n@agent_toolset\nclass Shelf:\n    @mcp\n    @command\n    @agent_tool\n    def show(self) -> None:\n        pass\n\n    @skill\n    @agent_tool\n    def guide(self) -> str:\n        return ''\n\n\n@agent_toolset\nclass Counter:\n    @mcp\n    @agent_tool\n    def count(self) -> int:\n        return 1\n",
}


# A package whose tool takes its operations from a shared base declared in another of its files, as Session takes most of
# its own from SessionExplorer and the other tools of space/session's sub-packages, beside a file that holds no tool.
_STOCK = {
    "store/stock/__init__.py": "",
    "store/stock/stock_log.py": "from harness.agent_tools.agent_tools import agent_tool\nfrom harness.annotations.annotation import hosted_only\nfrom harness.mcp.mcp_annotations import mcp\n\n\n@hosted_only\nclass StockLogTools:\n    @mcp\n    @agent_tool\n    def mark(self, note: str) -> str:\n        return note\n",
    "store/stock/stock.py": "from harness.agent_tools.agent_tools import agent_tool, agent_toolset\nfrom harness.mcp.mcp_annotations import mcp\nfrom store.stock.stock_log import StockLogTools\n\n\n@agent_toolset\nclass Stock(StockLogTools):\n    @mcp\n    @agent_tool\n    def count(self) -> int:\n        return 1\n",
    "store/stock/plain.py": "class Plain:\n    def count(self) -> int:\n        return 1\n",
}


# The hand-written TypeScript beside a CDD tool: an app of panel/apps/ whose root makes the generated client, whose page
# draws the generated view and whose server runs the generated routes, and a class that sub-types the generated client.
_HAND_WRITTEN = {
    "panel/apps/shop_app/shop-root.ts": "import { ShelfClientGenerated } from '../../../store/shop/web/generated/shelf'\n\nexport class ShopRoot {\n  shelf(api: string): ShelfClientGenerated {\n    return ShelfClientGenerated.named(api, 'front')\n  }\n}\n",
    "panel/apps/shop_app/shop-page.tsx": "import { ShelfViewGenerated } from '../../../store/shop/web/generated/shelf-views'\n\nexport function ShopPage(props: { client: string }) {\n  return <ShelfViewGenerated client={props.client} />\n}\n",
    "panel/apps/shop_app/server/shop-routes.ts": "import { shelfRoutes } from '../../../../store/shop/web/generated/shelf'\n\nexport const shopRoutes = [...shelfRoutes]\n",
    "panel/apps/shop_app/server.ts": "export async function answer(route: { run: (request: string) => Promise<string> }, request: string): Promise<string> {\n  return route.run(request)\n}\n",
    "store/shop/web/shelf-client.ts": "import { ShelfClientGenerated } from './generated/shelf'\n\nexport class ShelfClient extends ShelfClientGenerated {\n  count(): number {\n    return 1\n  }\n}\n",
}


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


def _package(fixture: RuleFixture, folder: str):
    """The package Clean Engineering read for folder, named from the fixture's root."""
    return next(node for node in _typed(fixture, "Package") if node.source_file == folder)


def _class(fixture: RuleFixture, name: str):
    return next(node for node in _typed(fixture, "OoadClass") if node.name == name)


def _top(fixture: RuleFixture) -> list[tuple[str, str]]:
    """The label and type of each entry straight under the top of the practice's tree, as graph.explorer_trees answers it."""
    return [(child.label, child.node.type) for child in fixture.practice.reading.graph.explorer_trees()[0].children]


def _area(fixture: RuleFixture, name: str) -> list[tuple[str, str]]:
    """The label and type of each entry the area called name holds at the top of the practice's tree."""
    area = next(child for child in fixture.practice.reading.graph.explorer_trees()[0].children if child.label == name)
    return [(child.label, child.node.type) for child in area.children]


def _branch(fixture: RuleFixture, node) -> list[tuple[str, str]]:
    """The label and type of each entry the explorer tree shows straight under node, at its home, as a person opening it
    is answered (graph.explorer_branch)."""
    entry = fixture.practice.reading.graph.explorer_branch(node.node_id)
    return [(child.label, child.node.type) for child in entry.children if child.edge is None]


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

        with it("should give the domain class a path of its own, under its domain module, apart from the class it refines"):
            expect(_named(self.fixture, "CddDomainClass", "Shelf").path).to(equal("store/shop/store-shop/shelf"))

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
            rule, checked = ConformsToSchema(), RuleCheckContext(self.fixture.practice)
            gaps = [finding.message for node in self.fixture.practice.reading.in_graph.nodes() for finding in rule.check(node, checked)]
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

    with context("whose class is annotated @language_adapter"):
        with it("should place under the domain class the generated model of the same name"):
            expect(_far_ends(self.fixture, "generates", _named(self.fixture, "CddDomainClass", "Shelf"))).to(equal(["Shelf"]))

        with it("should name the data type of the generated model"):
            expect(_named(self.fixture, "CddGeneratedModel", "Shelf").get_fact("dataType")).to(equal("ShelfData"))

        with it("should give the generated model the file the installer writes it in"):
            expect(_named(self.fixture, "CddGeneratedModel", "Shelf").get_fact("path")).to(equal("store/shop/web/generated/shelf.ts"))

        with it("should say the generated model is generated"):
            expect(_named(self.fixture, "CddGeneratedModel", "Shelf").get_fact("isGenerated")).to(equal(True))

        with it("should link the generated model to the Python class it mirrors and its data fields"):
            model = _named(self.fixture, "CddGeneratedModel", "Shelf")
            expect((_far_ends(self.fixture, "mirrors", model), _far_ends(self.fixture, "fields", model))).to(equal((["Shelf"], ["title", "book_count"])))

        with it("should place the generated adapter and client under the generated model they extend"):
            expect(_far_ends(self.fixture, "extendedBy", _named(self.fixture, "CddGeneratedModel", "Shelf"))).to(equal(["ShelfAdapter", "ShelfClientGenerated"]))

        with it("should link the generated client to the generated model as its base class, without moving the model"):
            client = _named(self.fixture, "CddGeneratedClient", "ShelfClientGenerated")
            model = _named(self.fixture, "CddGeneratedModel", "Shelf")
            expect((_far_ends(self.fixture, "baseClass", client), self.fixture.practice.reading.graph.edges.direct_parent(model).name)).to(equal((["Shelf"], "Shelf")))

        with it("should link each generated node to the Python class it is generated from"):
            generated = [node for kind in ("CddGeneratedModel", "CddGeneratedAdapter", "CddGeneratedRoutes", "CddGeneratedClient", "CddGeneratedEdits", "CddGeneratedViewState", "CddGeneratedView") for node in _typed(self.fixture, kind)]
            expect({name for node in generated for name in _far_ends(self.fixture, "generatedFrom", node)}).to(equal({"Shelf"}))

        with it("should link the generated adapter to every MCP tool of the class"):
            expect(_far_ends(self.fixture, "calls", _named(self.fixture, "CddGeneratedAdapter", "ShelfAdapter"))).to(equal(["shelf.mark", "shelf.show", "shelf.guide"]))

        with it("should place the generated routes under the adapter they run"):
            adapter = _named(self.fixture, "CddGeneratedAdapter", "ShelfAdapter")
            expect((_far_ends(self.fixture, "runBy", adapter), _far_ends(self.fixture, "runs", _named(self.fixture, "CddGeneratedRoutes", "shelfRoutes")))).to(equal((["shelfRoutes"], ["ShelfAdapter"])))

        with it("should link the generated client to the routes it posts to"):
            expect(_far_ends(self.fixture, "postsTo", _named(self.fixture, "CddGeneratedClient", "ShelfClientGenerated"))).to(equal(["shelfRoutes"]))

        with it("should place the generated edits under the client, for a class named by its identity"):
            expect(_far_ends(self.fixture, "dependsOn", _named(self.fixture, "CddGeneratedClient", "ShelfClientGenerated"))).to(equal(["ShelfEdits"]))

        with it("should link the generated edits to the MCP tool of each agentic operation"):
            expect(_far_ends(self.fixture, "names", _named(self.fixture, "CddGeneratedEdits", "ShelfEdits"))).to(equal(["shelf.mark", "shelf.show"]))

        with it("should link each MCP tool to the generated adapter and edits that call it"):
            expect(_far_ends(self.fixture, "calledBy", _named(self.fixture, "CddMcpTool", "shelf.show"))).to(equal(["ShelfAdapter", "ShelfEdits"]))

        with it("should link the generated adapter through the connection the installer writes every adapter on"):
            expect(_far_ends(self.fixture, "through", _named(self.fixture, "CddGeneratedAdapter", "ShelfAdapter"))).to(equal(["CddConnection"]))

        with it("should link the generated view to each part of the shared views every generated view draws with"):
            expect(_far_ends(self.fixture, "composes", _named(self.fixture, "CddGeneratedView", "ShelfViewGenerated"))).to(equal(["EditableField", "OperationForm", "ReadOnlyField"]))

        with it("should type each base component once, at the template that declares it, named as a file imports it"):
            connection = _named(self.fixture, "CddBaseComponent", "CddConnection")
            expect((connection.get_fact("path"), connection.get_fact("installedAs"))).to(equal(("harness/installation/templates/typescript/cdd-connection.ts", "@cdd/cdd-connection")))

        with it("should find no fault of the schema in a generated node, which no Clean Engineering node stands behind"):
            generated = ("CddGeneratedModel", "CddGeneratedAdapter", "CddGeneratedClient", "CddGeneratedEdits", "CddGeneratedViewState", "CddGeneratedView", "CddBaseComponent")
            gaps = [finding.message for finding in ConformsToSchema().check_practice(RuleCheckContext(self.fixture.practice)) if finding.node.type in generated]
            expect(gaps).to(equal([]))

        with it("should place the view state and the view under the client they read and show"):
            client = _named(self.fixture, "CddGeneratedClient", "ShelfClientGenerated")
            expect((_far_ends(self.fixture, "readBy", client), _far_ends(self.fixture, "shownBy", client))).to(equal((["useShelf"], ["ShelfViewGenerated"])))

        with it("should give the view the views file the installer writes"):
            expect(_named(self.fixture, "CddGeneratedView", "ShelfViewGenerated").get_fact("path")).to(equal("store/shop/web/generated/shelf-views.tsx"))

        with it("should link the view to the client it shows and the view state it uses"):
            view = _named(self.fixture, "CddGeneratedView", "ShelfViewGenerated")
            expect((_far_ends(self.fixture, "shows", view), _far_ends(self.fixture, "uses", view))).to(equal((["ShelfClientGenerated"], ["useShelf"])))

        with it("should link the view state to the client it reads"):
            expect(_far_ends(self.fixture, "reads", _named(self.fixture, "CddGeneratedViewState", "useShelf"))).to(equal(["ShelfClientGenerated"]))

        with it("should leave no two nodes at one path once the generated nodes are added"):
            expect(self.fixture.practice.reading.in_graph.duplicate_paths()).to(equal({}))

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

    with context("read with the installer's classes beside it"):
        with before.all:
            self.installed = RuleFixture(CleanEngineering, _HARNESS)
            graph = self.installed.practice.reading.graph
            graph.applied_patterns.apply(["cdd_tool"])
            graph.applied_patterns.graph_overlays[0].read(graph)

        with it("should type the Installer and each class that publishes or generates for it as an installer, and no other class"):
            expect(sorted(node.name for node in _typed(self.installed, "CddInstaller"))).to(equal([
                "CommandInstallation", "FileInstallation", "GeneratedPlaces", "Installation", "Installer",
                "LanguageAdapters", "McpInstallation", "RegisteredChannel", "SkillInstallation", "TypeScriptToolset",
                "TypeScriptViews",
            ]))

        with it("should link each installer to the class Clean Engineering read"):
            mcp = _named(self.installed, "CddInstaller", "McpInstallation")
            refined = self.installed.practice.reading.graph.edges.from_parent("refines", mcp)
            expect([(edge.child.type, edge.child.name) for edge in refined]).to(equal([("OoadClass", "McpInstallation")]))

        with it("should link the MCP installation to each MCP tool, as its class statements name the class of @mcp"):
            expect(_far_ends(self.installed, "publishes", _named(self.installed, "CddInstaller", "McpInstallation"))).to(equal(["shelf.show", "counter.count"]))

        with it("should link the command installation to each command, as its class statements name the class of @command"):
            expect(_far_ends(self.installed, "publishes", _named(self.installed, "CddInstaller", "CommandInstallation"))).to(equal(["/show"]))

        with it("should link the skill installation to each skill, as its class statements name the class of @skill"):
            expect(_far_ends(self.installed, "publishes", _named(self.installed, "CddInstaller", "SkillInstallation"))).to(equal(["guide"]))

        with it("should link a published node to no installer from its own side"):
            expect(_far_ends(self.installed, "publishedBy", _named(self.installed, "CddMcpTool", "shelf.show"))).to(equal([]))

        with it("should leave a published node under the operation it is published from"):
            tool = _named(self.installed, "CddMcpTool", "shelf.show")
            expect(self.installed.practice.reading.graph.edges.direct_parent(tool).name).to(equal("show"))

        with it("should link the installer to each CDD annotation whose class it names"):
            expect(_far_ends(self.installed, "reads", _named(self.installed, "CddInstaller", "McpInstallation"))).to(equal(["@mcp"]))

        with it("should leave no MCP tool, command or skill that no installer publishes"):
            published = [node for kind in ("CddMcpTool", "CddCommand", "CddSkill") for node in _typed(self.installed, kind)]
            publishing = {id(edge.child) for installer in _typed(self.installed, "CddInstaller") for edge in self.installed.practice.reading.graph.edges.from_parent("publishes", installer)}
            expect([node.name for node in published if id(node) not in publishing]).to(equal([]))

        with it("should link the TypeScript generator to the classes it writes in the class's file"):
            expect(_far_ends(self.installed, "generates", _named(self.installed, "CddInstaller", "TypeScriptToolset"))).to(equal(["Shelf", "ShelfAdapter", "shelfRoutes", "ShelfClientGenerated"]))

        with it("should link the views generator to the view state and the view it writes"):
            expect(_far_ends(self.installed, "generates", _named(self.installed, "CddInstaller", "TypeScriptViews"))).to(equal(["useShelf", "ShelfViewGenerated"]))

        with it("should link the installer that writes the templates into each install to each base component a generated file is written on"):
            expect(_far_ends(self.installed, "installs", _named(self.installed, "CddInstaller", "LanguageAdapters"))).to(equal(["CddConnection", "EditableField", "OperationForm", "ReadOnlyField"]))

        with it("should generate no edits for a class no identity names"):
            expect(_typed(self.installed, "CddGeneratedEdits")).to(equal([]))

        with it("should generate nothing for a domain class not annotated @language_adapter"):
            expect(_far_ends(self.installed, "generates", _named(self.installed, "CddDomainClass", "Counter"))).to(equal([]))

    with context("beside hand-written TypeScript that imports its generated TypeScript"):
        with before.all:
            files = {"store/__init__.py": "", "store/shop/__init__.py": "", "store/shop/shelf.py": _SHELF, **_HAND_WRITTEN}
            self.apps = RuleFixture(CleanEngineering, files)
            graph = self.apps.practice.reading.graph
            graph.applied_patterns.apply(["cdd_tool"])
            graph.applied_patterns.graph_overlays[0].read(graph)

        with it("should type a class that sub-types the generated client as a hand-written client under it"):
            client = _named(self.apps, "CddGeneratedClient", "ShelfClientGenerated")
            expect(_far_ends(self.apps, "extendedBy", client)).to(equal(["ShelfClient"]))

        with it("should link the hand-written client to the generated client as its base class"):
            expect(_far_ends(self.apps, "baseClass", _named(self.apps, "CddHandWrittenClient", "ShelfClient"))).to(equal(["ShelfClientGenerated"]))

        with it("should say the hand-written client is not generated"):
            expect(_named(self.apps, "CddHandWrittenClient", "ShelfClient").get_fact("isGenerated")).to(equal(False))

        with it("should place under the app the root that makes the generated client"):
            expect(_far_ends(self.apps, "root", _named(self.apps, "CddApp", "panel.apps.shop_app"))).to(equal(["ShopRoot"]))

        with it("should link the root to the generated client it instantiates"):
            expect(_far_ends(self.apps, "instantiates", _named(self.apps, "CddAppRoot", "ShopRoot"))).to(equal(["ShelfClientGenerated"]))

        with it("should place under the app the page that draws the generated view"):
            expect(_far_ends(self.apps, "page", _named(self.apps, "CddApp", "panel.apps.shop_app"))).to(equal(["ShopPage"]))

        with it("should link the page to the generated view it draws, and the view back to it"):
            page = _named(self.apps, "CddAppPage", "ShopPage")
            view = _named(self.apps, "CddGeneratedView", "ShelfViewGenerated")
            expect((_far_ends(self.apps, "draws", page), _far_ends(self.apps, "drawnBy", view))).to(equal((["ShelfViewGenerated"], ["ShopPage"])))

        with it("should place under the app the server function that runs a route"):
            expect(_far_ends(self.apps, "server", _named(self.apps, "CddApp", "panel.apps.shop_app"))).to(equal(["answer"]))

        with it("should link the server to the generated routes the files of the app's server import"):
            expect(_far_ends(self.apps, "serves", _named(self.apps, "CddAppServer", "answer"))).to(equal(["shelfRoutes"]))

        with it("should leave no two nodes at one path"):
            expect(self.apps.practice.reading.in_graph.duplicate_paths()).to(equal({}))

    with context("shown in the explorer tree, with the installer's classes and an app beside it"):
        with before.all:
            self.tree = RuleFixture(CleanEngineering, {**_HARNESS, **_HAND_WRITTEN})
            self.tree.practice.reading.graph.set_overlays(["cdd_tool"])

        with it("should show the domain module under the package it refines, beside the package's own classes"):
            expect(_branch(self.tree, _package(self.tree, "store/shop"))).to(contain(("store.shop", "CddDomainModule")))

        with it("should show the domain class under the domain module"):
            expect(_branch(self.tree, _named(self.tree, "CddDomainModule", "store.shop"))).to(equal([("Shelf", "CddDomainClass"), ("Counter", "CddDomainClass")]))

        with it("should show under the domain class its operations and the generated model"):
            expect(_branch(self.tree, _named(self.tree, "CddDomainClass", "Shelf"))).to(contain(("show", "CddAgenticOperation"), ("Shelf", "CddGeneratedModel")))

        with it("should show each installer under the class it refines"):
            expect(_branch(self.tree, _class(self.tree, "McpInstallation"))).to(contain(("McpInstallation", "CddInstaller")))

        with it("should show the app under the package of its folder"):
            expect(_branch(self.tree, _package(self.tree, "panel/apps/shop_app"))).to(contain(("panel.apps.shop_app", "CddApp")))

        with it("should keep the app a root of its own, owned by no node of the tool"):
            parent = self.tree.practice.reading.graph.edges.direct_parent(_named(self.tree, "CddApp", "panel.apps.shop_app"))
            expect((parent.type, parent.source_file)).to(equal(("Package", "panel/apps/shop_app")))

        with it("should show a package that holds no CDD tool as Clean Engineering reads it, the annotation it declares among its entries"):
            expect(_branch(self.tree, _package(self.tree, "harness/annotations"))).to(equal([("Annotation", "OoadClass"), ("Destination", "OoadClass"), ("HostedOnly", "OoadClass"), ("harness.annotations.annotation.hosted_only", "Annotation")]))

        with it("should show the CDD annotations in an area of their own at the top of the tree"):
            expect(_top(self.tree)).to(contain(("CDD annotations", "Area")))

        with it("should hold in that area each CDD annotation harness declares, used or not"):
            expect(sorted(label for label, _type in _area(self.tree, "CDD annotations"))).to(equal(["@agent_tool", "@agent_toolset", "@command", "@hosted_only", "@language_adapter", "@mcp", "@skill"]))

        with it("should show no CDD annotation straight under the top of the tree"):
            expect([label for label, node_type in _top(self.tree) if node_type == "CddAnnotation"]).to(equal([]))

        with it("should leave no two nodes at one path"):
            expect(self.tree.practice.reading.in_graph.duplicate_paths()).to(equal({}))

    with context("of harness, which declares CDD's annotations, and a tool that uses only some of them"):
        with before.all:
            self.declared = RuleFixture(CleanEngineering, _HARNESS)
            self.declared.practice.reading.graph.set_overlays(["cdd_tool"])

        with it("should type each annotation a module of harness declares as a CDD annotation"):
            expect(sorted(node.name for node in _typed(self.declared, "CddAnnotation"))).to(equal(["@agent_tool", "@agent_toolset", "@command", "@hosted_only", "@language_adapter", "@mcp", "@skill"]))

        with it("should refine the annotation Clean Engineering keeps for the declaration, joined by the declaring module's dotted path and its name"):
            refined = self.declared.practice.reading.graph.edges.from_parent("refines", _named(self.declared, "CddAnnotation", "@agent_toolset"))
            expect([edge.child.get_fact("identity") for edge in refined]).to(equal(["harness.agent_tools.agent_tools.agent_toolset"]))

        with it("should link that annotation to the class its declaration assigns"):
            annotation = self.declared.practice.reading.in_graph.node("clean_engineering:Annotation:harness.mcp.mcp_annotations.mcp")
            expect([edge.child.name for edge in self.declared.practice.reading.graph.edges.from_parent("hasType", annotation)]).to(equal(["Mcp"]))

        with it("should type no class that is not an annotation's, such as an installer's, as a CDD annotation"):
            expect(_named(self.declared, "CddAnnotation", "@McpInstallation")).to(be_none)

        with it("should leave no two nodes at one path"):
            expect(self.declared.practice.reading.in_graph.duplicate_paths()).to(equal({}))

    with context("opened by names, as a session's graph is opened, and a package holding a tool then opened"):
        with before.all:
            self.made = tempfile.TemporaryDirectory()
            self.root = root = Path(self.made.name).resolve()
            for path, text in {**_HARNESS, **_STOCK}.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.graph = Graph([CleanEngineering()])
            self.graph.use_patterns_of(root)
            self.graph.overlays = ["cdd_tool"]
            self.graph.reads.open_names(root)
            self.read_before = self.graph.reads.has_read(root / "store/stock/stock.py")
            in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
            stock = next(node for node in in_graph.nodes("Package") if node.source_file == "store/stock")
            self.opened = self.graph.explorer_branch(stock.node_id)
            self.module = next(iter(in_graph.nodes("CddDomainModule")), None)

        with after.all:
            self.graph = None
            self.made.cleanup()

        with it("should read no file of the package before it is opened"):
            expect(self.read_before).to(equal(False))

        with it("should show the domain module under the package"):
            expect([(child.label, child.node.type) for child in self.opened.children if child.edge is None]).to(contain(("store.stock", "CddDomainModule")))

        with it("should show the shared base declared in another file of the package under the domain class"):
            stock = next(child for child in self.graph.explorer_branch(self.module.node_id).children if child.label == "Stock")
            expect([(child.label, child.node.type) for child in self.graph.explorer_branch(stock.node.node_id).children if child.edge is None]).to(contain(("StockLogTools", "CddSharedBase")))

        with it("should read only the files declaring a tool and those declaring its shared bases"):
            expect([self.graph.reads.has_read(self.root / f"store/stock/{name}.py") for name in ("stock", "stock_log", "plain")]).to(equal([True, True, False]))

    with context("opened by names, as a session's graph is opened, before any file is read, and the CDD annotations area then opened"):
        with before.all:
            self.made = tempfile.TemporaryDirectory()
            self.root = root = Path(self.made.name).resolve()
            for path, text in _HARNESS.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.graph = Graph([CleanEngineering()])
            self.graph.use_patterns_of(root)
            self.graph.overlays = ["cdd_tool"]
            self.graph.reads.open_names(root)
            self.area = next(child for child in self.graph.explorer_trees()[0].children if child.label == "CDD annotations")
            self.read_before = [path for path in _HARNESS if self.graph.reads.has_read(root / path)]
            self.opened = self.graph.explorer_branch(self.area.node.node_id)

        with after.all:
            self.graph = None
            self.made.cleanup()

        with it("should show the area at the top of the tree, closed, with entries left out to read on opening"):
            expect((self.area.node.type, self.area.children, self.area.children_left_out > 0)).to(equal(("Area", [], True)))

        with it("should say a CDD annotation may lie below the closed area, in Clean Engineering, not read yet"):
            expect((self.area.below.types, self.area.below.practices, self.area.below.is_whole)).to(equal((["CddAnnotation"], ["clean_engineering"], False)))

        with it("should read no file before the area is opened"):
            expect(self.read_before).to(equal([]))

        with it("should list every CDD annotation once the area is opened"):
            expect(sorted(child.label for child in self.opened.children)).to(equal(["@agent_tool", "@agent_toolset", "@command", "@hosted_only", "@language_adapter", "@mcp", "@skill"]))

        with it("should read only the files that declare an annotation, the file declaring Annotation among them"):
            expect([path for path in _HARNESS if self.graph.reads.has_read(self.root / path)]).to(equal(["harness/annotations/annotation.py", "harness/agent_tools/agent_tools.py", "harness/mcp/mcp_annotations.py", "harness/installation/files.py", "harness/installation/data_class.py"]))

    with context("that holds no class annotated @agent_toolset"):
        with before.all:
            self.plain = RuleFixture(CleanEngineering, {"shop/plain.py": "class Plain:\n    def count(self) -> int:\n        return 1\n"})
            CddTool().graph_overlay.read(self.plain.practice.reading.graph)

        with it("should type nothing"):
            expect(_named(self.plain, "CddDomainModule", "shop")).to(be_none)


# A shared base whose operation answers a domain class that extends it, as StoryNode's rename answers a StoryMap: the
# aisle that extends it is declared, and so typed, before the shelf it answers.
_SHARED_ANSWERING = '''from __future__ import annotations

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.annotations.annotation import hosted_only
from harness.mcp.mcp_annotations import mcp


@hosted_only
class ShelfTools:
    @mcp
    @agent_tool
    def tidy(self) -> Shelf:
        return Shelf()

    @mcp
    @agent_tool
    def move(self) -> Shelf | Aisle:
        return Shelf()


@agent_toolset
class Aisle(ShelfTools):
    pass


@agent_toolset
class Shelf(ShelfTools):
    pass
'''


with description("the CDD tool overlay reading what a shared base's operations answer") as self:
    with context("whose operation answers a domain class typed after it"):
        with before.all:
            self.answering = RuleFixture(CleanEngineering, {"store/__init__.py": "", "store/shop/__init__.py": "", "store/shop/shelf.py": _SHARED_ANSWERING})
            graph = self.answering.practice.reading.graph
            graph.applied_patterns.apply(["cdd_tool"])
            graph.applied_patterns.graph_overlays[0].read(graph)

        with after.all:
            self.answering = None

        with it("should link the operation to the domain class it answers alone, whichever class extending its base is typed first"):
            returned = self.answering.practice.reading.graph.edges.from_parent("returns", _named(self.answering, "CddAgenticOperation", "tidy"))
            expect([(edge.child.type, edge.child.name) for edge in returned]).to(equal([("CddDomainClass", "Shelf")]))

        with it("should link an operation answering a union to each domain class the union names"):
            returned = self.answering.practice.reading.graph.edges.from_parent("returns", _named(self.answering, "CddAgenticOperation", "move"))
            expect(sorted(edge.child.name for edge in returned)).to(equal(["Aisle", "Shelf"]))

        with it("should find no fault of the schema in an operation answering a union"):
            gaps = [finding.message for finding in ConformsToSchema().check_practice(RuleCheckContext(self.answering.practice)) if "by returns" in finding.message]
            expect(gaps).to(equal([]))


# Two apps of panel/apps/: a shop whose entry renders its page, which places the shelf app's pane, a page of an app with
# no entry of its own, as the guidance page places the Knowledge Graph's; neither imports a generated view.
_PAGES = {
    "panel/apps/shop_app/main.tsx": "import { createRoot } from 'react-dom/client'\nimport { ShopPage } from './shop-page'\n\ncreateRoot(document.getElementById('root')!).render(<ShopPage />)\n",
    "panel/apps/shop_app/shop-page.tsx": "import { ShelfPane } from '../shelf_app/shelf-pane'\nimport { useState } from 'react'\n\nexport function ShopPage() {\n  const [count, setCount] = useState(0)\n  return <ShelfPane />\n}\n\nexport function ShopFooter() {\n  return <div />\n}\n",
    "panel/apps/shelf_app/shelf-pane.tsx": "export function ShelfPane() {\n  return <div />\n}\n",
}


with description("the CDD tool overlay reading the pages of the apps of panel/apps/") as self:
    with before.all:
        self.pages = RuleFixture(CleanEngineering, _PAGES)
        graph = self.pages.practice.reading.graph
        graph.applied_patterns.apply(["cdd_tool"])
        graph.applied_patterns.graph_overlays[0].read(graph)

    with after.all:
        self.pages = None

    with it("should type as an app's page the function component its entry renders, and the pane its page places from an app with no entry"):
        expect(sorted((page.name, _far_ends(self.pages, "belongsTo", page)[0]) for page in _typed(self.pages, "CddAppPage"))).to(equal([
            ("ShelfPane", "panel.apps.shelf_app"), ("ShopPage", "panel.apps.shop_app"),
        ]))

    with it("should find no fault of the schema in a page that draws no generated view"):
        gaps = [finding.message for finding in ConformsToSchema().check_practice(RuleCheckContext(self.pages.practice)) if "CddAppPage" in finding.message]
        expect(gaps).to(equal([]))

    with context("with each file's imports kept as a saved graph restores them, as lists"):
        with before.all:
            self.restored = RuleFixture(CleanEngineering, _PAGES)
            graph = self.restored.practice.reading.graph
            held = self.restored.practice.reading.in_graph
            for folder in (*held.nodes("Package"), *held.nodes("Module")):
                if folder.has_fact("imported_classes_by_file"):
                    kept = folder.get_fact("imported_classes_by_file")
                    folder.set_fact("imported_classes_by_file", {file: [list(reference) for reference in references] for file, references in kept.items()})
            graph.applied_patterns.apply(["cdd_tool"])
            graph.applied_patterns.graph_overlays[0].read(graph)

        with after.all:
            self.restored = None

        with it("should type the same pages"):
            expect(sorted(page.name for page in _typed(self.restored, "CddAppPage"))).to(equal(["ShelfPane", "ShopPage"]))
