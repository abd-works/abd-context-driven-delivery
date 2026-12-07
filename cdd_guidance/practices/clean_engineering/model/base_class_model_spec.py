"""BDD spec for CleanEngineering model nodes - OoadClass, CleanEngineeringModel, translate_from reconciliation."""

import sys
from pathlib import Path

from expects import be, be_true, contain, equal, expect, have_len, raise_error
from mamba import before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from harness.graph.graph import Graph

from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    CleanEngineeringModel,
    Module,
    OoadClass,
    base_type_name_for,
    companion_interface_name,
    example_extension_kind,
)
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.translation import TranslationError
from cdd_guidance.practices.clean_engineering.model.field_types import Relationship
from cdd_guidance.practices.source_code import CallGraph, CallGraphEntry, parse_arrow_line



def _model_of(*classes: OoadClass) -> CleanEngineeringModel:
    """A model of one module, checkout, holding classes."""
    model = CleanEngineeringModel(name="checkout", sequential_order=1)
    module = Module(name="checkout", sequential_order=1)
    module.classes.extend(classes)
    model.modules.append(module)
    return model


def _model_holding(*classes: OoadClass, identity: str = "") -> tuple:
    """A model of one module holding classes, the first carrying identity, and that first class."""
    classes[0].identity = identity
    return _model_of(*classes), classes[0]


with description("Property"):
    with context("constructed with name and type"):
        with before.each:
            self.prop = Property(name="remaining_budget", type_hint="float")

        with it("should store name"):
            expect(self.prop.name).to(equal("remaining_budget"))

        with it("should store type_hint"):
            expect(self.prop.type_hint).to(equal("float"))

        with it("should default description to empty string"):
            expect(self.prop.description).to(equal(""))

        with it("should default invariants to an empty list"):
            expect(self.prop.invariants).to(equal([]))

    with context("given ordered invariant lines"):
        with before.each:

            self.prop = Property(name="verified", type_hint="boolean")
            self.prop.add_invariant("persisted KYC on the party")
            self.prop.add_invariant("flips true on confirmIdentity when PersonaInquiry.verified")

        with it("should keep each line in order"):
            expect([item.sequential_order for item in self.prop.invariants]).to(equal([1, 2]))
            expect([item.text for item in self.prop.invariants]).to(equal([
                "persisted KYC on the party",
                "flips true on confirmIdentity when PersonaInquiry.verified",
            ]))


with description("Operation"):
    with context("constructed with name only"):
        with before.each:
            self.op = Operation(name="calculate_total")

        with it("should store name"):
            expect(self.op.name).to(equal("calculate_total"))

        with it("should default parameters to empty list"):
            expect(self.op.parameters).to(equal([]))

        with it("should default return_type to empty string"):
            expect(self.op.return_type).to(equal(""))

    with context("constructed with parameters and return type"):
        with before.each:
            self.op = Operation(name="apply_discount", return_type="float")
            self.op.take_parameters(["rate: float"])

        with it("should store parameters"):
            expect([parameter.save() for parameter in self.op.parameters]).to(equal(["rate: float"]))

        with it("should store return_type"):
            expect(self.op.return_type).to(equal("float"))


with description("Relationship"):
    with context("constructed with target and kind"):
        with before.each:
            self.rel = Relationship(target="Order", kind="owns")

        with it("should store target"):
            expect(self.rel.target).to(equal("Order"))

        with it("should store kind"):
            expect(self.rel.kind).to(equal("owns"))

        with it("should default cardinality to empty string"):
            expect(self.rel.cardinality).to(equal(""))


def _order_property() -> Property:
    prop = Property(name="order", type_hint="Order")
    prop.stereotype = "association"
    prop.cardinality = "0..1"
    prop.arrow.derive()
    return prop


with description("a property type"):
    with it("should relate a domain class and keep the cardinality on that relationship"):
        customers = Property(name="customers", type_hint="Collection<Customer>")
        customers.stereotype = "aggregation"
        customers.cardinality = "0..*"
        customers.arrow.derive()
        expect(customers.relationship.target).to(equal("Customer"))
        expect(customers.relationship.kind).to(equal("aggregation"))
        expect(customers.relationship.cardinality).to(equal("0..*"))

    with it("should leave a primitive and a third-party type without a relationship"):
        identifier = Property(name="id", type_hint="string")
        cause = Property(name="cause", type_hint="Error")
        identifier.arrow.derive()
        cause.arrow.derive()
        expect(identifier.relationship).to(equal(None))
        expect(cause.relationship).to(equal(None))


with description("OoadClass"):
    with context("constructed with name only"):
        with before.each:
            self.cls = OoadClass(name="Cart", sequential_order=1)

        with it("should store name"):
            expect(self.cls.name).to(equal("Cart"))

        with it("should default intent to empty string"):
            expect(self.cls.intent).to(equal(""))

        with it("should default properties to empty list"):
            expect(self.cls.properties).to(equal([]))

        with it("should default operations to empty list"):
            expect(self.cls.operations).to(equal([]))

        with it("should default relationships to empty list"):
            expect(self.cls.relationships).to(equal([]))

        with it("should default collaborators to empty list"):
            expect(self.cls.collaborators).to(equal([]))

    with context("whose operation was replaced by another of the same name"):
        with before.each:
            self.cls = OoadClass(name="Cart", sequential_order=1)
            self.replaced = Operation("add")
            self.cls.operations = [self.replaced]
            self.cls.declares(self.replaced)
            self.cls.operations = [Operation("add")]

        with it("should no longer declare the operation it replaced"):
            expect(self.cls.declares(self.replaced)).to(equal(False))

    with context("constructed with full attributes"):
        with before.each:
            self.cls = OoadClass(
                name="Cart",
                sequential_order=1,
                intent="Holds line items and places orders on behalf of the owner.",
            )
            self.cls.properties = [_order_property()]
            self.cls.operations = [Operation(name="place_order", return_type="Order")]
            self.cls.collaborators = ["Order", "LineItem"]

        with it("should store intent"):
            expect(self.cls.intent).to(equal("Holds line items and places orders on behalf of the owner."))

        with it("should store properties"):
            expect(self.cls.properties).to(have_len(1))
            expect(self.cls.properties[0].name).to(equal("order"))

        with it("should store operations"):
            expect(self.cls.operations).to(have_len(1))
            expect(self.cls.operations[0].name).to(equal("place_order"))

        with it("should store the relationship on the property"):
            expect(self.cls.relationships).to(have_len(1))
            expect(self.cls.relationships[0].target).to(equal("Order"))
            expect(self.cls.relationships[0].cardinality).to(equal("0..1"))
            expect(self.cls.properties[0].relationship.cardinality).to(equal("0..1"))

        with it("should store collaborators"):
            expect(self.cls.collaborators).to(equal(["Order", "LineItem"]))

    with context("translated from a source OoadClass"):
        with before.each:
            self.cls = OoadClass(name="Cart", sequential_order=1)
            self.source = OoadClass(name="Cart", sequential_order=1, intent="Updated intent.")
            self.source.properties = [Property(name="items", type_hint="list")]
            self.cls.translate_from(self.source)

        with it("should copy intent from source"):
            expect(self.cls.intent).to(equal("Updated intent."))

        with it("should take the source's properties"):
            expect([(prop.name, prop.type_hint) for prop in self.cls.properties]).to(equal([("items", "list")]))

        with it("should hold its own copy of each property"):
            expect(self.cls.properties[0] is self.source.properties[0]).to(equal(False))

    with context("translated from a source of another kind"):
        with it("should refuse, naming both kinds"):
            expect(lambda: OoadClass(name="Cart", sequential_order=1).translate_from(Property(name="items", type_hint="list"))).to(
                raise_error(TranslationError, contain("Cannot translate from Property into OoadClass"))
            )


with description("Module"):
    with context("constructed with modules-fidelity fields"):
        with before.each:
            self.module = Module(name="character", sequential_order=1)
            self.module.description = "Sheet ownership."
            self.module.seam_terms = ["Character", "ISource"]
            self.module.dependencies = ["checks"]

        with it("should store name"):
            expect(self.module.name).to(equal("character"))

        with it("should store description"):
            expect(self.module.description).to(equal("Sheet ownership."))

        with it("should store seam_terms"):
            expect(self.module.seam_terms).to(equal(["Character", "ISource"]))

        with it("should store dependencies"):
            expect(self.module.dependencies).to(equal(["checks"]))

        with it("should default classes to empty list"):
            expect(self.module.classes).to(equal([]))

    with context("public_terms"):
        with it("should prefer explicit seam_terms"):
            module = Module(name="checks", sequential_order=1)
            module.seam_terms = ["Trait", "Check"]
            module.classes.append(OoadClass(name="Ignored", sequential_order=1))
            expect(module.public_terms()).to(equal(["Trait", "Check"]))

        with it("should fall back to thin class names"):
            module = Module(name="checks", sequential_order=1)
            module.classes.append(OoadClass(name="Trait", sequential_order=1))
            module.classes.append(OoadClass(name="Check", sequential_order=2))
            expect(module.public_terms()).to(equal(["Trait", "Check"]))

        with it("should fall back to comma-separated seam string"):
            module = Module(name="checks", sequential_order=1)
            module.seam = "Trait, Check, CheckResult"
            expect(module.public_terms()).to(equal(["Trait", "Check", "CheckResult"]))

    with context("update_self copies modules-fidelity fields"):
        with before.each:
            self.module = Module(name="character", sequential_order=1)
            source = Module(name="character", sequential_order=1)
            source.description = "Updated purpose."
            source.seam = "Character"
            source.seam_terms = ["Character", "ISource"]
            source.dependencies = ["checks"]
            source.constraint = "Callers use ISource only."
            self.module.update_self(source)

        with it("should copy description"):
            expect(self.module.description).to(equal("Updated purpose."))

        with it("should copy seam_terms"):
            expect(self.module.seam_terms).to(equal(["Character", "ISource"]))

        with it("should copy dependencies"):
            expect(self.module.dependencies).to(equal(["checks"]))

        with it("should copy constraint"):
            expect(self.module.constraint).to(equal("Callers use ISource only."))


with description("CleanEngineeringModel"):
    with context("constructed with name only"):
        with before.each:
            self.model = CleanEngineeringModel(name="checkout", sequential_order=1)

        with it("should store name"):
            expect(self.model.name).to(equal("checkout"))

        with it("should default classes to empty list"):
            expect(self.model.every_class()).to(equal([]))

    with context("translate_from with a source that has one new class"):
        with before.each:
            self.model = CleanEngineeringModel(name="checkout", sequential_order=1)
            source = CleanEngineeringModel(name="checkout", sequential_order=1)
            module = Module(name="checkout", sequential_order=1)
            module.classes.append(OoadClass(name="Cart", sequential_order=1))
            source.modules.append(module)
            self.model.translate_from(source)

        with it("should add the new class to model.every_class()"):
            expect(self.model.every_class()).to(have_len(1))
            expect(self.model.every_class()[0].name).to(equal("Cart"))

    with context("translate_from with a class removed from source"):
        with before.each:
            self.model = CleanEngineeringModel(name="checkout", sequential_order=1)
            module = Module(name="checkout", sequential_order=1)
            module.classes.append(OoadClass(name="Cart", sequential_order=1))
            self.model.modules.append(module)
            source = CleanEngineeringModel(name="checkout", sequential_order=1)
            self.model.translate_from(source)

        with it("should remove the class from model.every_class()"):
            expect(self.model.every_class()).to(equal([]))

    with context("translate_from matching an existing class by name"):
        with before.each:
            self.model = CleanEngineeringModel(name="checkout", sequential_order=1)
            module = Module(name="checkout", sequential_order=1)
            module.classes.append(OoadClass(name="Cart", sequential_order=1, intent="old intent"))
            self.model.modules.append(module)
            source = CleanEngineeringModel(name="checkout", sequential_order=1)
            source_module = Module(name="checkout", sequential_order=1)
            source_module.classes.append(
                OoadClass(name="Cart", sequential_order=1, intent="new intent")
            )
            source.modules.append(source_module)
            self.model.translate_from(source)

        with it("should update the existing class in place"):
            expect(self.model.every_class()[0].intent).to(equal("new intent"))

    with context("translate_from a source that renamed a class carrying its identity to the name another class has"):
        with before.each:
            self.model, self.kept = _model_holding(OoadClass(name="Cart", sequential_order=1), OoadClass(name="Basket", sequential_order=2), identity="cl-c4rt01")
            renamed = OoadClass(name="Basket", sequential_order=1)
            renamed.identity = "cl-c4rt01"
            self.model.translate_from(_model_of(renamed))

        with it("should keep the class that carries the identity, under its new name, not the class of that name"):
            expect((self.model.every_class()[0] is self.kept, self.kept.name)).to(equal((True, "Basket")))


with description("interface naming"):
    with context("Fake / Isolated / Production prefixes"):
        with it("should detect FakeCart as Fake"):
            expect(example_extension_kind("FakeCart")).to(equal("Fake"))

        with it("should detect IsolatedCart as Isolated"):
            expect(example_extension_kind("IsolatedCart")).to(equal("Isolated"))

        with it("should detect ProductionCart as Production"):
            expect(example_extension_kind("ProductionCart")).to(equal("Production"))

        with it("should not treat Cart as an extension"):
            expect(example_extension_kind("Cart")).to(equal(None))

        with it("should strip FakeCart to Cart"):
            expect(base_type_name_for("FakeCart")).to(equal("Cart"))

    with context("companion_interface_name for example extensions"):
        with before.each:
            self.known = ["ICart", "FakeCart", "IsolatedCart", "ProductionCart"]

        with it("should resolve FakeCart to ICart"):
            expect(companion_interface_name("FakeCart", self.known)).to(equal("ICart"))

        with it("should resolve IsolatedCart to ICart"):
            expect(companion_interface_name("IsolatedCart", self.known)).to(equal("ICart"))

        with it("should resolve ProductionCart to ICart"):
            expect(companion_interface_name("ProductionCart", self.known)).to(equal("ICart"))


with description("a clean engineering model on a graph"):
    # A graph reads every practice's guidance when it is made, so one model on one graph is built for every example to read.
    with before.all:
        self.graph = Graph()
        self.model = CleanEngineeringModel("orders", graph=self.graph)
        self.module = Module("orders", 0)
        self.model.modules.append(self.module)
        self.order = OoadClass("Order", 0)
        self.module.classes.append(self.order)
        self.place = Operation("place")
        self.order.operations.append(self.place)

    with it("should be the graph node for the class"):
        expect(self.order.node).to(be(self.order))

    with it("should keep the class on the model graph"):
        expect(self.order.graph).to(be(self.graph))
        expect(self.place.graph).to(be(self.graph))

    with it("should record participants and belongsTo"):
        practice = self.graph.practices.named("clean_engineering")
        participants = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("participants")]
        belongs = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("belongsTo")]
        expect(participants).to(contain(("orders", "Order"), ("Order", "place")))
        expect(belongs).to(contain(("Order", "orders"), ("place", "Order")))


with description("a clean engineering model on a graph not read from a working copy, whose words name other classes"):
    # Requirement 8b: a node links to another only through an explicit link, never because its words name it.
    with before.all:
        self.graph = Graph()
        model = CleanEngineeringModel("orders", graph=self.graph)
        module = Module("orders", 0)
        model.modules.append(module)
        customer, order = OoadClass("Customer", 0), OoadClass("Order", 1)
        order.collaborators = ["Customer"]
        order.properties.append(Property(name="owner", type_hint="Customer"))
        notify = Operation("notify")
        notify.callees = ["Customer.notify"]
        customer.operations.append(Operation("notify"))
        order.operations.append(notify)
        module.classes.extend([customer, order])
        self.edges = self.graph.practices.named("clean_engineering").reading.in_graph.edge_index

    with it("should record no type, dependency or call between them by the names their hints and calls write"):
        kinds = ("hasType", "dependsOn", "invokes")
        expect([(edge.kind, edge.parent.name, edge.child.name) for kind in kinds for edge in self.edges.of(kind)]).to(equal([]))

with description("call graph lines"):
    with it("should parse outbound and return arrows"):
        expect(parse_arrow_line("-> payment.charge()")).to(equal(("out", "payment.charge()")))
        expect(parse_arrow_line("<- receipt")).to(equal(("in", "receipt")))

    with it("should round-trip an indented graph"):
        text = "cart.checkout()\n  -> payment.charge()\n  <- receipt\n"
        entries = CallGraph().read(text)
        expect(entries[0].kind).to(equal("call"))
        expect(entries.callees()).to(equal(["payment.charge()"]))
        expect(entries.block()).to(equal(text.strip()))


with description("a class's property list reconciling itself with another class's"):
    with before.each:
        self.target = OoadClass("Cart", 1)
        self.target.properties = [Property("items", 1), Property("owner", 2)]
        self.kept = self.target.properties[0]
        self.source = OoadClass("Cart", 1)
        self.source.properties = [Property("items", 1, type_hint="list[Item]")]
        self.target.properties.reconcile(self.source.properties, self.target.load_property)

    with it("should keep the property of the same name"):
        expect(self.target.properties[0]).to(be(self.kept))

    with it("should take what the source says of it"):
        expect(self.kept.type_hint).to(equal("list[Item]"))

    with it("should drop the property the source does not hold"):
        expect([prop.name for prop in self.target.properties]).to(equal(["items"]))


with description("a class read from its file"):
    with before.each:
        self.oclass = OoadClass("Cart", 1)
        self.oclass.line = 2
        self.oclass.end_line = 3
        self.oclass.stereotypes = ["Aggregate Root"]
        self.oclass.source_facts.take_lines(["# head", "class Cart:", "    # Interaction: total", "tail"])

    with it("should keep the lines it spans"):
        expect(self.oclass.source_facts.span.text).to(equal("class Cart:\n    # Interaction: total"))

    with it("should compose its peers as an aggregate root"):
        expect(self.oclass.composes_peers).to(be_true)


with description("a model of each format translating another model"):
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

        source = CleanEngineeringModel("Shop", 1)
        cart_module = Module("cart", 1)
        cart_module.description = "The cart."
        source.modules = [cart_module]
        cart = OoadClass("Cart", 1)
        cart.intent = "Holds the lines."
        source.modules[0].classes = [cart]
        formats = CleanEngineering().formats
        self.translated = {}
        for key in formats:
            model = formats.adapter_class(key)()
            model.translate_from(source)
            self.translated[key] = model

    with it("should hold modules of the kind its format names"):
        kinds = {key: type(model.modules[0]) is model.module_type for key, model in self.translated.items()}
        expect(kinds).to(equal({key: True for key in self.translated}))

    with it("should hold classes of the kind its modules name"):
        kinds = {key: type(model.modules[0].classes[0]) is model.modules[0].class_type for key, model in self.translated.items()}
        expect(kinds).to(equal({key: True for key in self.translated}))

    with it("should fill each class it loads from the class it translates"):
        described = {key: model.modules[0].classes[0].intent for key, model in self.translated.items()}
        expect(described).to(equal({key: "Holds the lines." for key in self.translated}))
