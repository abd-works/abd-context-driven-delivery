"""BDD spec for DDD practice model nodes."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be, contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.agent_tools.agent_tools import ToolsetMembers
from harness.graph.graph import Graph

from cdd_guidance.practices.clean_engineering.model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import Operation
from cdd_guidance.practices.clean_engineering.model import Property
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, Entity, NoBuildingBlockNamed, ValueObject
from cdd_guidance.practices.ddd.model.markdown.class_cards import CardSection
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext
from cdd_guidance.practices.ddd.model.stereotypes import TacticalClass


def _class(name: str, stereotypes: list[str]) -> TacticalClass:
    oclass = OoadClass(name, 1)
    oclass.stereotypes = stereotypes
    return TacticalClass(oclass)


with description("a class as DDD reads it"):
    with it("should name the aggregate root its heading marks"):
        expect(TacticalClass(DomainClass.from_heading("**ShoppingCart** <<Aggregate Root>> <<Entity>>")).kind()).to(equal("EntityRoot"))

    with it("should name the value object its heading marks"):
        expect(TacticalClass(DomainClass.from_heading("**CartItem** <<Value Object>>")).kind()).to(equal("ValueObject"))

    with it("should name the repository its heading marks"):
        expect(TacticalClass(DomainClass.from_heading("**ShoppingCartRepository** <<Repository>>")).kind()).to(equal("Repository"))

    with it("should read the repository stereotype the graph reads from a @repository decorator"):
        expect(_class("CartRepository", ["Repository"]).kind()).to(equal("Repository"))

    with it("should not infer a building block for a screen registry class name"):
        expect(_class("OnboardingStepScreen", []).inferred_kind(set())).to(equal(None))

    with it("should not make a capitalised class with no stereotype an entity"):
        expect(_class("Invoice", []).inferred_kind({"Invoice", "Customer"})).to(equal(None))

    with it("should name an aggregate root by the repository beside it"):
        expect(_class("Invoice", []).inferred_kind({"Invoice", "InvoiceRepository"})).to(equal("EntityRoot"))

    with it("should say a name follows the value object convention it infers a value object from"):
        tactical = _class("PlanRequirement", [])
        expect((tactical.inferred_kind(set()), tactical.name_says("ValueObject"))).to(equal(("ValueObject", True)))


with description("a new building block's card"):
    with it("should be the building block its stereotypes name"):
        expect(type(DomainClass.from_stereotypes("Discount", ["Value Object"]))).to(equal(ValueObject))

    with it("should write its heading with the stereotypes it carries"):
        expect(CardSection(DomainClass.from_stereotypes("Shipment", ["Entity"])).lines()[0]).to(equal("#### Shipment <<Entity>>"))

    with it("should write what it is under its heading"):
        card = DomainClass.from_stereotypes("Discount", ["Value Object"])
        card.intent = "A price cut on one line."
        expect(CardSection(card).lines()[:4]).to(equal(["#### Discount <<Value Object>>", "", "A price cut on one line.", ""]))

    with it("should be refused when a tool makes it with stereotypes that name no building block"):
        expect(lambda: DomainClass.from_stereotypes("Discount", ["Foo"], building_block=True)).to(raise_error(NoBuildingBlockNamed))

    with it("should be a plain class when a document's card carries stereotypes that name no building block"):
        expect(type(DomainClass.from_stereotypes("Discount", ["Foo"]))).to(equal(DomainClass))

    with it("should be read and written by the DDD document's adapter as the card it is"):
        card = DomainClass.from_stereotypes("Discount", ["Value Object"])
        lines = MarkdownBoundedContextMap().card_rendered(card)
        expect(MarkdownBoundedContextMap().card_rendered(MarkdownBoundedContextMap().card_read(lines))).to(equal(lines))


with description("a building block's card naming an event renamed"):
    with before.each:
        model = (Path(__file__).resolve().parent / "_examples" / "trip" / "domain-model.md").read_text(encoding="utf-8").splitlines()
        start = model.index("#### Order <<Aggregate Root>> <<Entity>>")
        end = next(at for at in range(start + 1, len(model)) if model[at].startswith("####"))
        self.read = MarkdownBoundedContextMap().card_read(model[start:end])
        self.before = MarkdownBoundedContextMap().card_rendered(self.read)

    with it("should write the new name in each type and call that names the class, every other line as it was"):
        self.read.reference_renamed("OrderLine", "Line")
        changed = [(was, now) for was, now in zip(self.before, MarkdownBoundedContextMap().card_rendered(self.read)) if was != now]
        expect(changed).to(equal([("+ << composition >> lines: OrderLine", "+ << composition >> lines: Line"), ("\t-> OrderLine.price", "\t-> Line.price")]))


with description("a DDD class"):
    with before.each:
        self.entity = Entity("ShoppingCart")
        self.entity.stereotypes = ["Aggregate Root", "Entity"]

    with it("should hold one reading of its building block, asked again for each question"):
        expect(self.entity.tactical).to(be(self.entity.tactical))

    with it("should read its own stereotypes through that reading"):
        expect(self.entity.tactical.kind()).to(equal("EntityRoot"))

    with it("should make its card its aggregate's root when its stereotypes mark it the root"):
        aggregate = Aggregate("cart")
        aggregate.take_class(self.entity)
        aggregate.take_root_from_classes()
        expect((aggregate.root.name, aggregate.root is aggregate.root_card, aggregate.root.is_root)).to(equal(("ShoppingCart", True, True)))


with description("a bounded context on a graph"):
    with before.each:
        self.graph = Graph()
        self.context = BoundedContext("orders", graph=self.graph)
        self.aggregate = Aggregate("account")
        self.entity = Entity("Account")
        self.aggregate.classes.append(self.entity)
        self.context.append_aggregate(self.aggregate)

    with it("should be the graph node for the aggregate"):
        expect(self.aggregate.node).to(be(self.aggregate))

    with it("should keep the aggregate on the context graph"):
        expect(self.aggregate.graph).to(be(self.graph))
        expect(self.entity.graph).to(be(self.graph))

    with it("should record the aggregate and belongsTo"):
        practice = self.graph.practices.named("ddd")
        aggregates = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("aggregates")]
        belongs = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("belongsTo")]
        expect(aggregates).to(contain(("orders", "account")))
        expect(belongs).to(contain(("account", "orders"), ("Account", "account")))




with description("a module holding a value object"):
    with before.each:
        self.module = Aggregate("cart")
        money = ValueObject("Money", 1, intent="an amount in one currency")
        money.stereotypes = ["Value Object"]
        money.properties.append(Property("amount", 1, "int"))
        money.operations.append(Operation("add", 1))
        self.module.classes.append(money)

    with context("that is cloned"):
        with before.each:
            self.cloned = self.module.clone().classes[0]

        with it("should keep the value object's stereotypes"):
            expect(self.cloned.stereotypes).to(equal(["Value Object"]))

        with it("should keep the value object's properties"):
            expect([item.name for item in self.cloned.properties]).to(equal(["amount"]))

        with it("should keep the value object's operations"):
            expect([item.name for item in self.cloned.operations]).to(equal(["add"]))


# The tools a module publishes that a context and an aggregate publish too: a tool added to a module is left out of both,
# unless it is added here. Every practice node reads itself with show (PersistentNode.show), so all three publish it.
_SHARED_WITH_A_MODULE = {"edit_description", "edit_field", "move_under", "remove", "rename", "set_dependencies", "set_stereotypes", "show"}


# The tools a context and an aggregate publish of what a module card says: what it keeps true, and what it depends on.
with description("the tools of a DDD section"):
    with context("that is an aggregate"):
        with it("should edit the aggregates it depends on"):
            expect(ToolsetMembers.of(Aggregate).tool_names).to(contain("set_dependencies"))

        with it("should edit what it keeps true"):
            expect(ToolsetMembers.of(Aggregate).tool_names).to(contain("edit_description"))

        with it("should have no other tool of a module, such as one that adds a module or a package in it"):
            expect(ToolsetMembers.of(Aggregate).tool_names & ToolsetMembers.of(Module).tool_names).to(equal(_SHARED_WITH_A_MODULE))

    with context("that is a bounded context"):
        with it("should edit the contexts it depends on"):
            expect(ToolsetMembers.of(BoundedContext).tool_names).to(contain("set_dependencies"))

        with it("should edit what it keeps true"):
            expect(ToolsetMembers.of(BoundedContext).tool_names).to(contain("edit_description"))

        with it("should have no other tool of a module, such as one that adds a module or a package in it"):
            expect(ToolsetMembers.of(BoundedContext).tool_names & ToolsetMembers.of(Module).tool_names).to(equal(_SHARED_WITH_A_MODULE))
