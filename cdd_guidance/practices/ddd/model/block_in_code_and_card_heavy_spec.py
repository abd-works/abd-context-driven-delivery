"""A building block that code declares and the domain model draws a card of, edited in a session that writes both files:
each edit is written in both, and the knowledge graph then holds what a read of the files gives it."""

import json

from expects import be_empty, contain, equal, expect, raise_error
from mamba import context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns a graph applies as overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.domain_on_graph import CONTEXT_FILES, BASKET_CODE, BASKET_PY, BOOKSHOP, CODE, DOCUMENT, ORDER_PY
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.ddd.model.building_blocks:DomainClass",
)
_ORDER, _LINE = "ordering/order/order", "ordering/order/order-line"
_AGGREGATE_FOLDER = "ordering/order"


class _Bookshop:
    """A throwaway project of the bookshop's domain model and the code of its orders and baskets, its formats markdown and python."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "bookshop"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "bookshop"}), encoding="utf-8")
        for path, written in {DOCUMENT: BOOKSHOP, CODE: ORDER_PY, BASKET_CODE: BASKET_PY, **CONTEXT_FILES}.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "bookshop", "create": True})
        for fidelity, format in {"model": "markdown", "tactics": "python"}.items():
            self.server.invoke("fidelity-session-output.choose_format", {
                "session": ".sessions/bookshop/session.json", "practice": "ddd", "fidelity": fidelity, "format": format, "is_chosen": True})
        # The session's graph opens by names and reads a file only once a node of it is opened, so it is made to read
        # every file of the bookshop first: what the graph holds after an edit then differs from a read of the files
        # only by what the edit did, not by a file nothing had opened yet, such as the baskets' code.
        self._graph.reads.refresh([str(self.root / file) for file in (DOCUMENT, CODE, BASKET_CODE)], checks=False)

    def edited(self, tool: str, file: str, path: str, **arguments: object) -> "_Bookshop":
        called = ToolCall({"file": file, "read_path": path, **arguments}, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        self.server.answer(tool, called)
        return self

    def edited_for_a_chat(self, tool: str, file: str, path: str, **arguments: object) -> "_Bookshop":
        """This bookshop once tool edited the block at path for a chat: the edit answered, then each other format
        written on the block as the graph holds it by then."""
        called = ToolCall({"file": file, "read_path": path, **arguments}, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(called):
            self.server.answer(tool, called)
        WRITES_AFTER_ANSWER.of(self._graph.changes).write_waiting()
        return self

    @property
    def _graph(self) -> Graph:
        return ToolCall({}, self.root).session.graph

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def drift(self) -> list:
        """What the graph holds after the edit that a read of the files does not give, and the other way round."""
        held = self._nodes()
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / file) for file in (DOCUMENT, CODE, BASKET_CODE)], checks=False)
        read = self._nodes()
        return [each for each in (*held, *read) if each not in held or each not in read]

    @property
    def failed_writes(self) -> list:
        """What each format could not write of the edits made."""
        return [failure for format in self._graph.active_formats if (failure := self._graph.changes.failure_of(format))]

    def _nodes(self) -> list:
        """Each node with its places and its edges, the edges sorted: the order they were added in is the order the
        files were read in, which an edit changes and the files do not say."""
        nodes = ToolCall({}, self.root).session.graph.practices.opened["ddd"].reading.in_graph
        return [
            (node.path, node.type, sorted((each.file, each.line, each.end_line) for each in node.places.values()),
             sorted((kind, edge.child.path) for kind in nodes.edge_index.kinds for edge in nodes.edge_index.from_parent(kind, node)))
            for node in nodes.nodes() if node.source is not None and node.type != "File"
        ]


def edited_from_each(tool: str, path: str, **arguments: object) -> list:
    """The bookshop once tool edited the block at path named by its code, and another once named by its card."""
    return [_Bookshop().edited(tool, file, path, **arguments) for file in (CODE, DOCUMENT)]


with description("a building block code declares and the domain model draws"):
    with context("edited by its tools, named by its code or by its card"):
        with it("should set its identity in both files"):
            for shop in edited_from_each("domain-class.set_identity", _ORDER, declaration="number: OrderNumber"):
                expect(shop.text(DOCUMENT)).to(contain("+ number: OrderNumber"))
                expect(shop.text(CODE)).to(contain("    number: OrderNumber"))
                expect(shop.drift()).to(be_empty)

        with it("should link it to another block in both files"):
            for shop in edited_from_each("domain-class.link", _ORDER, relation="associates", target="ordering/basket/basket"):
                expect((": Basket" in shop.text(DOCUMENT), ": Basket" in shop.text(CODE))).to(equal((True, True)))
                expect(shop.drift()).to(be_empty)

        with it("should declare a member again in both files"):
            for shop in edited_from_each("domain-class.edit_member", _ORDER, member=f"{_ORDER}/order-id", declaration="orderNumber: OrderNumber"):
                expect(("orderNumber: OrderNumber" in shop.text(DOCUMENT), "orderId" not in shop.text(CODE))).to(equal((True, True)))
                expect(shop.drift()).to(be_empty)

        with it("should become another kind of block where it stood"):
            for shop in edited_from_each("domain-class.set_stereotypes", _LINE, stereotypes=["Entity"]):
                expect(shop.text(DOCUMENT)).to(contain("#### OrderLine <<Entity>>"))
                expect(shop.drift()).to(be_empty)

        with it("should become an entity known by an identity called after it in both files, and a value object with none again"):
            for shop in edited_from_each("domain-class.set_stereotypes", _LINE, stereotypes=["Entity"]):
                expect(shop.text(DOCUMENT)).to(contain("#### OrderLine <<Entity>>\n\n------\n+ orderLineId: OrderLineId\n+ title: Title"))
                expect(shop.text(CODE)).to(contain("@entity\nclass OrderLine:\n    \"\"\"Module: Ordering | custom · Order\"\"\"\n\n    orderLineId: OrderLineId\n    title: Title"))
                shop.edited("domain-class.set_stereotypes", DOCUMENT, _LINE, stereotypes=["Value Object"])
                expect((shop.text(DOCUMENT), shop.text(CODE))).to(equal((BOOKSHOP, ORDER_PY)))
                expect(shop.drift()).to(be_empty)

        with it("should refuse an entity added beside it, naming the card that writes a new class in code"):
            for file in (CODE, DOCUMENT):
                shop = _Bookshop()
                expect(lambda: shop.edited("domain-class.new_class_after", file, _ORDER, name="Parcel", stereotypes=["Entity"])).to(raise_error(ValueError, contain("Class tools card 5f6847ca70a3")))
                expect(shop.text(DOCUMENT)).to(equal(BOOKSHOP))

        with it("should make another entity its aggregate's root in both files, the old root kept as an entity"):
            # The aggregate is named by its card in the domain model, and in code by the folder that holds its classes.
            for named_by in (CODE, DOCUMENT):
                shop = _Bookshop().edited("domain-class.set_stereotypes", named_by, _LINE, stereotypes=["Entity"])
                shop.edited("aggregate.change_root", _AGGREGATE_FOLDER if named_by == CODE else DOCUMENT, "ordering/order", entity=_LINE)
                expect(shop.text(DOCUMENT)).to(contain("#### OrderLine <<Aggregate Root>> <<Entity>>", "#### Order <<Entity>>", "#### OrderLineRepository <<Repository>>"))
                expect(shop.text(CODE)).to(contain("@aggregate_root\n@entity\nclass OrderLine:"))
                expect(shop.text(CODE)).not_to(contain("@aggregate_root\n@entity\nclass Order:"))
                expect(shop.drift()).to(be_empty)

        with it("should move to another aggregate with its class, every format written"):
            for file in (CODE, DOCUMENT):
                shop = _Bookshop().edited_for_a_chat("domain-class.move_under", file, _LINE, parent="ordering/basket")
                expect(("class OrderLine" in shop.text(CODE), "class OrderLine" in shop.text(BASKET_CODE))).to(equal((False, True)))
                expect(shop.drift()).to(be_empty)
                expect(shop.failed_writes).to(be_empty)

    with context("with a member added on its card"):
        with it("should declare the member in its code"):
            shop = _Bookshop().edited("domain-class.new_member", DOCUMENT, _ORDER, declaration="+ ship(): void")
            expect(shop.text(CODE)).to(contain("def ship(self) -> None:"))
            expect(shop.drift()).to(be_empty)
