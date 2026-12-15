"""DDD's reading of a working copy into the graph: the context mappings a bounded context lists are DDD's own nodes,
whether or not a pattern is applied, and a graph opened from its save holds them as the build that saved it did."""

import os
import sys
from pathlib import Path
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect  # noqa: E402
from mamba import before, context, description, it  # noqa: E402

from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.ddd.rules import BY_SLUG  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun  # noqa: E402
from harness.graph.schema_conformance import FRAMEWORK_RULES  # noqa: E402

_SALES = {
    "src/.context/bounded-context.md": "# Sales\n\nMappings:\n- Sales · [cart](../cart) → Billing · [invoice](../invoice)\n",
    "src/cart/cart.ts": "export class Cart {\n  total() { return 1; }\n}\n",
    "src/cart/cart_repository.ts": "export class CartRepository {\n  find(id) { return id; }\n}\n",
    "src/invoice/invoice.ts": "export class Invoice {\n  amount() { return 1; }\n}\n",
    "src/invoice/invoice_repository.ts": "export class InvoiceRepository {\n  find(id) { return id; }\n}\n",
}


# A bounded context whose cart calls into the invoice, imported from the invoice's own file.
_CART_CALLS_INVOICE = {
    "src/.context/bounded-context.md": "# Sales\n",
    "src/cart/cart.ts": 'import { Invoice } from "../invoice/invoice";\n\nexport class Cart {\n  total() { return new Invoice().amount(); }\n}\n',
    "src/cart/cart_repository.ts": _SALES["src/cart/cart_repository.ts"],
    "src/invoice/invoice.ts": _SALES["src/invoice/invoice.ts"],
    "src/invoice/invoice_repository.ts": _SALES["src/invoice/invoice_repository.ts"],
}


# A domain model, the only file of its folder: one aggregate whose root and repository no code declares.
_SHOP_DOMAIN_MODEL = (
    "# Domain Model — Shop\n"
    "\n"
    "## Sales | custom\n"
    "\n"
    "### Cart\n"
    "\n"
    "#### Cart <<Aggregate Root>> <<Entity>>\n"
    "\n"
    "------\n"
    "+ total: int\n"
    "----\n"
    "+ add(item: str): Cart\n"
    "\n"
    "#### CartRepository <<Repository>>\n"
    "\n"
    "------\n"
    "----\n"
    "+ load(id: str): Cart\n"
)


def blocks_of(fixture: RuleFixture, kind: str) -> list:
    """The building blocks of kind DDD's graph holds."""
    return fixture.practice.reading.in_graph.nodes(kind)


def cart_aggregate(graph: Graph):
    """The aggregate DDD's part of graph reads from the cart's folder."""
    return next(node for node in graph.practices.named("ddd").reading.in_graph.nodes("Aggregate") if node.name == "cart")


def cart_root(graph: Graph):
    """The Cart root DDD's part of graph holds."""
    return next(node for node in graph.practices.named("ddd").reading.in_graph.nodes("EntityRoot") if node.name == "Cart")

def walked_and_read(reading, files: list[Path]) -> tuple[list[str], int]:
    """Refresh files, answering each folder a walk started from and how many times DDD read its working copy."""
    walked: list[str] = []
    reads: list[int] = []
    walk, read = os.walk, reading.read_working_copy
    reading.read_working_copy = lambda: (reads.append(1), read())[1]
    with patch.object(os, "walk", lambda top, *given, **named: (walked.append(str(top)), walk(top, *given, **named))[1]):
        reading.graph.refresh([str(file) for file in files])
    del reading.read_working_copy
    return walked, len(reads)


def mappings_of(graph: Graph) -> list[tuple]:
    """Each context mapping on graph's DDD practice: its name, its line, the context it sits under, and the aggregates
    its sides name."""
    ddd = graph.practices.named("ddd").reading
    found = []
    for mapping in ddd.in_graph.nodes("ContextMapping"):
        sides = tuple((side, [edge.child.name for edge in graph.edges.from_parent(side, mapping)]) for side in ("local", "remote"))
        found.append((mapping.name, mapping.source.start_line, graph.edges.direct_parent(mapping).name, sides))
    return found


with description("DDD's reading of a working copy into the graph"):
    with context("whose bounded context lists a context mapping"):
        with before.all:
            self.fixture = RuleFixture(Ddd, _SALES)
            self.graph = self.fixture.practice.reading.graph

        with it("should hold the mapping under the bounded context, linked to the aggregates whose folders its sides link to"):
            expect(mappings_of(self.graph)).to(equal([
                ("Sales · [cart](../cart) → Billing · [invoice](../invoice)", 4, "Sales", (("local", ["cart"]), ("remote", ["invoice"]))),
            ]))

        with it("should save the two sides the mapping writes"):
            mapping = self.graph.practices.named("ddd").reading.in_graph.nodes("ContextMapping")[0]
            expect((mapping.get_fact("local"), mapping.get_fact("remote"))).to(equal(("Sales · [cart](../cart)", "Billing · [invoice](../invoice)")))

        with context("that is opened again from its saved graph"):
            with before.all:
                self.graph.save_json()
                self.reopened = Graph()
                self.reopened.reads.open_saved(self.fixture.root)

            with it("should hold the mappings the build that saved it held"):
                expect(mappings_of(self.reopened)).to(equal(mappings_of(self.graph)))

    with context("whose domain model writes a call of one card's operation on another card's class"):
        with before.all:
            model = (_REPO / "cdd_guidance/practices/ddd/model/_examples/trip/domain-model.md").read_text(encoding="utf-8")
            reading = RuleFixture(Ddd, {"src/.context/domain-model.md": model}).practice.reading
            self.invoked = [(edge.parent.name, edge.child.name, edge.child.type) for edge in reading.in_graph.edge_index.of("invokes")]

        with it("should link the operation to the block its call is made on, as the card's class is linked"):
            expect(self.invoked).to(contain(("total", "OrderLine", "ValueObject")))

    with context("whose root a code edit's stereotypes make an entity"):
        with before.all:
            self.fixture = RuleFixture(Ddd, _SALES)
            self.reading = self.fixture.practice.reading
            index = self.reading.in_graph.edge_index
            self.cart = next(node for node in self.reading.in_graph.nodes("EntityRoot") if node.name == "Cart")
            self.aggregate = next(edge.parent for edge in index.of() if edge.child is self.cart and edge.kind == "root")
            self.classes = [edge.child for edge in index.of() if edge.parent is self.cart and edge.kind == "isA"]
            self.reading.block_retyped(self.cart, "Entity")

        with it("should hold the block as the kind, by the id a read of its code gives a block of that kind"):
            expect((self.cart.type, self.cart.node_id)).to(equal(("Entity", "ddd:Entity:src/cart/cart.ts:Cart")))
            expect(self.reading.in_graph.nodes("Entity")).to(contain(self.cart))

        with it("should be one of its aggregate's parts, no longer its root"):
            held = sorted(edge.kind for edge in self.reading.in_graph.edge_index.of() if edge.child is self.cart and edge.parent is self.aggregate)
            expect(held).to(equal(["owns"]))

        with it("should keep the class code declares it as"):
            expect([edge.child for edge in self.reading.in_graph.edge_index.of() if edge.parent is self.cart and edge.kind == "isA"]).to(equal(self.classes))

    # graph_incremental_heavy_spec, renaming a TypeScript file, in a worker: a root read as its class answers the class's
    # facts, so a fact a refresh sets on the class changes the root's too; a reach that noted only the class answered the
    # root as it was before.
    with context("whose root's class has a fact set while a refresh reads"):
        with before.all:
            from harness.graph.answered_graph import AnsweredGraph
            from harness.graph.rule_reach import RuleReach
            from harness.graph.saved_graph import SavedGraph

            fixture = RuleFixture(Ddd, _SALES)
            graph = fixture.practice.reading.graph
            self.cart = cart_root(graph)
            reach = graph.build._reach = RuleReach(graph)
            cart_class = next(edge.child for edge in graph.edges.from_parent("isA", self.cart) if edge.child.type == "OoadClass")
            answered = AnsweredGraph(graph)
            cart_class.set_fact("unresolved_calls_otherwise", 7)
            self.answered = [node.node_id for node in answered.changes().practices["ddd"].nodes]
            self.facts = reach.so_far(fixture.practice).facts
            graph.build._reach = None

        with it("should count the root as changed"):
            expect(self.answered).to(equal([self.cart.node_id]))

        with it("should count the fact among those changed in DDD"):
            expect(self.facts).to(contain("unresolved_calls_otherwise"))

    # Card 2f5349326f11: DDD declares what it reads of Clean Engineering, so a comment added to code DDD holds nothing of
    # leaves it as it is, where it read every bounded context, aggregate and building block again.
    with context("refreshed after a comment is added to code that holds no building block"):
        with before.all:
            fixture = RuleFixture(Ddd, {**_SALES, "lib/format.ts": "export class Formatter {\n  text() { return 1; }\n}\n"})
            reading = fixture.practice.reading
            self.reads = []
            read = reading.read_working_copy
            reading.read_working_copy = lambda: (self.reads.append(1), read())[1]
            code = fixture.root / "lib/format.ts"
            code.write_text("// Formats what a page shows.\n" + code.read_text(encoding="utf-8"), encoding="utf-8")
            reading.graph.refresh([str(code)])
            del reading.read_working_copy

        with it("should leave DDD as it is"):
            expect(self.reads).to(equal([]))

    # CDR 0005, graph_incremental_heavy_spec: a refresh of a bounded context's file read the context again under its new
    # name, but kept each aggregate of its folders, whose edges to the context it was under went with that context, so
    # they stood under no context until a full load.
    with context("whose bounded context is renamed, then refreshed"):
        with before.all:
            self.renamed = RuleFixture(Ddd, _SALES)
            document = self.renamed.root / "src/.context/bounded-context.md"
            document.write_text(_SALES["src/.context/bounded-context.md"].replace("# Sales", "# Selling"), encoding="utf-8")
            self.renamed.practice.reading.graph.refresh([str(document)])

        with it("should hold the aggregates of its folders under the context as it is named now"):
            reading = self.renamed.practice.reading
            selling = next(node for node in reading.in_graph.nodes("BoundedContext") if node.name == "Selling")
            owned = sorted(edge.child.name for edge in reading.graph.edges.from_parent("owns", selling) if edge.child.type == "Aggregate")
            expect(owned).to(equal(["cart", "invoice"]))

    # CDR 0005, graph_incremental_heavy_spec (delete a Python file): a refresh of a deleted file read no class of its
    # folder, so the folder's aggregate kept the deleted class among the classes that are no building block.
    with context("whose aggregate's folder holds a class that is no building block, whose file is deleted, then refreshed"):
        with before.all:
            self.deleted = RuleFixture(Ddd, {**_SALES, "src/cart/cart_note.ts": "export class CartNote {\n  text() { return 1; }\n}\n"})
            note = self.deleted.root / "src/cart/cart_note.ts"
            self.bare_before = cart_aggregate(self.deleted.practice.reading.graph).get_fact("bare_classes")
            note.unlink()
            self.deleted.practice.reading.graph.refresh([str(note)])
            self.fresh = RuleFixture(Ddd, _SALES)

        with it("should have held that class among the aggregate's classes that are no building block"):
            expect(self.bare_before).to(equal(["CartNote"]))

        with it("should hold it there no longer, as a fresh build does not"):
            bare = cart_aggregate(self.deleted.practice.reading.graph).get_fact("bare_classes")
            expect(bare).to(equal(cart_aggregate(self.fresh.practice.reading.graph).get_fact("bare_classes")))

    # Card e4d0abf2ac40: an after-edit check of one code file stood 5 s in DDD's walk of every folder for the files
    # that mark a bounded context, beside a call that held the interpreter: each folder it listed gave the interpreter up
    # and waited to take it back. A refresh walks no folder: it takes the files the last read found, and those it names.
    with context("refreshed after the code of an aggregate's root changes"):
        with before.all:
            self.walked_fixture = RuleFixture(Ddd, {**_SALES, "src/.context/domain-model.md": _SHOP_DOMAIN_MODEL})
            self.walked_reading = self.walked_fixture.practice.reading
            self.documents_before = [document.relative for document in self.walked_reading.domain_documents.held]
            code = self.walked_fixture.root / "src/cart/cart.ts"
            code.write_text("export class Cart {\n  total() { return 1; }\n  clear() { return 0; }\n}\n", encoding="utf-8")
            self.walked, self.ddd_reads = walked_and_read(self.walked_reading, [code])

        with it("should read DDD again"):
            expect(self.ddd_reads).to(equal(1))

        with it("should walk no folder for the files that mark a bounded context or describe the domain"):
            expect(self.walked).to(equal([]))

        with it("should hold the bounded context its folders mark"):
            expect([node.name for node in self.walked_reading.in_graph.nodes("BoundedContext")]).to(contain("Sales"))

        with it("should hold the documents that describe the domain the last read held"):
            expect([document.relative for document in self.walked_reading.domain_documents.held]).to(equal(self.documents_before))

        with context("then after a file marking a bounded context is written in another folder"):
            with before.all:
                marker = self.walked_fixture.root / "lib/.context/bounded-context.md"
                marker.parent.mkdir(parents=True)
                marker.write_text("# Library\n", encoding="utf-8")
                self.walked_again, _reads = walked_and_read(self.walked_reading, [marker])

            with it("should walk no folder"):
                expect(self.walked_again).to(equal([]))

            with it("should hold the bounded context the file marks"):
                expect([node.name for node in self.walked_reading.in_graph.nodes("BoundedContext")]).to(contain("Library"))

    # CDR 0005, graph_incremental_heavy_spec run in workers: a root a refresh kept as a plain node, as a worker or a
    # saved graph holds it, kept the facts its class held before, though the code read again beside it changed them.
    with context("whose saved graph is opened again, then refreshed after the file one of its roots calls into is renamed"):
        with before.all:
            built = RuleFixture(Ddd, _CART_CALLS_INVOICE)
            built.practice.reading.graph.save_json()
            self.reopened = Graph()
            self.reopened.reads.open_saved(built.root)
            self.facts_before = dict(cart_root(self.reopened).facts)
            (built.root / "src/invoice/invoice.ts").rename(built.root / "src/invoice/bill.ts")
            # What the refresh's reach noted, asked as its build finishes: the build lets go of the reach once it is
            # done (card d8e1a081e014).
            build, finish = self.reopened.build, self.reopened.build._finish
            self.noted = set()

            def finished(task) -> None:
                self.noted = build.change_so_far(self.reopened.practices.named("ddd")).facts
                finish(task)

            build._finish = finished
            self.reopened.refresh([str(built.root / "src/invoice/invoice.ts"), str(built.root / "src/invoice/bill.ts")])
            # The fixture keeps the folder the reopened graph reads, which goes when the fixture does.
            self.kept_folder = built
            renamed = {("src/invoice/bill.ts" if file == "src/invoice/invoice.ts" else file): text for file, text in _CART_CALLS_INVOICE.items()}
            self.fresh = RuleFixture(Ddd, renamed)

        with it("should give the kept root the facts a fresh build gives it"):
            expect(cart_root(self.reopened).facts).to(equal(cart_root(self.fresh.practice.reading.graph).facts))

        # A worker answers only the nodes the refresh's reach noted as changed, so a fact renewed without the reach
        # noting it was answered as it was before (graph_incremental_heavy_spec, renaming a TypeScript file).
        with it("should tell the refresh each fact of the kept root it changed"):
            now = cart_root(self.reopened).facts
            changed = {key for key in self.facts_before.keys() | now.keys() if self.facts_before.get(key) != now.get(key)}
            expect((bool(changed), sorted(changed - self.noted))).to(equal((True, [])))


with description("DDD's reading of a building block whose class a Clean Engineering model document describes"):
    with before.all:
        self.fixture = RuleFixture(Ddd, {**_SALES, "src/cart/.context/cart-model.md": "# cart\n\n## Cart\n\n----\n+ total(): int\n"})

    with it("should place the block in its code only, the class's card being the class's own place"):
        expect([place.file for place in cart_root(self.fixture.practice.reading.graph).places.values()]).to(equal(["src/cart/cart.ts"]))

    with context("that is opened again from its saved graph"):
        with before.all:
            self.fixture.practice.reading.graph.save_json()
            self.reopened = Graph()
            self.reopened.reads.open_saved(self.fixture.root)

        with it("should place the block in its code only"):
            expect([place.file for place in cart_root(self.reopened).places.values()]).to(equal(["src/cart/cart.ts"]))


with description("DDD's reading of a domain model no code realizes yet"):
    with context("with a folder whose only file is a domain model"):
        with before.all:
            self.fixture = RuleFixture(Ddd, {"src/.context/domain-model.md": _SHOP_DOMAIN_MODEL})
            self.roots = blocks_of(self.fixture, "EntityRoot")

        with it("should hold the aggregate root the document describes as a building block"):
            expect([root.name for root in self.roots]).to(equal(["Cart"]))

        with it("should keep the stereotypes the document gives the root"):
            expect(self.roots[0].get_fact("stereotypes") if self.roots else None).to(equal(["Aggregate Root", "Entity"]))

        with it("should hold the root and its repository in the aggregate the document names"):
            aggregates = self.fixture.practice.reading.in_graph.nodes("Aggregate")
            edges = self.fixture.practice.reading.graph.edges
            held = [(kind, [edge.child.name for edge in edges.from_parent(kind, aggregates[0])]) for kind in ("root", "owns")] if aggregates else []
            expect(([node.name for node in aggregates], held)).to(equal((["Cart"], [("root", ["Cart"]), ("owns", ["CartRepository"])])))

        with it("should place the root at the document's line that names it"):
            source = self.roots[0].source if self.roots else None
            expect((source.file, source.start_line) if source else None).to(equal(("src/.context/domain-model.md", 7)))


# A domain model whose cards relate their classes: the Cart composes its Lines and associates with a Customer in another
# aggregate; the Coupon is related to nothing.
_RELATED_DOMAIN_MODEL = (
    "# Domain Model — Shop\n"
    "\n"
    "## Sales | custom\n"
    "\n"
    "### Cart\n"
    "\n"
    "#### Cart <<Aggregate Root>> <<Entity>>\n"
    "\n"
    "------\n"
    "+ << composition >> lines: Line[]\n"
    "+ << association >> customer: Customer\n"
    "\n"
    "#### CartRepository <<Repository>>\n"
    "\n"
    "------\n"
    "+ << aggregation >> carts: Collection<Cart>\n"
    "\n"
    "#### Line <<Entity>>\n"
    "\n"
    "------\n"
    "+ nickname: string\n"
    "\n"
    "#### Coupon <<Value Object>>\n"
    "\n"
    "------\n"
    "+ code: string\n"
    "\n"
    "### Customer\n"
    "\n"
    "#### Customer <<Aggregate Root>> <<Entity>>\n"
    "\n"
    "------\n"
    "+ name: string\n"
    "\n"
    "#### CustomerRepository <<Repository>>\n"
    "\n"
    "------\n"
    "+ << aggregation >> customers: Collection<Customer>\n"
)


def orphaned_in(fixture: RuleFixture) -> list[str]:
    """The building blocks no-orphaned-objects reports, by name."""
    rule = next(rule for rule in fixture.practice.reading.graph_checks.values() if getattr(rule, "slug", "") == "no-orphaned-objects")
    run = SchemaRuleRun(rule, fixture.context)
    return sorted(node.name for node in fixture.context.nodes() if run.node_hits(node))


with description("DDD's reading of the relationships a domain model's cards declare"):
    with before.all:
        self.fixture = RuleFixture(Ddd, {"src/.context/domain-model.md": _RELATED_DOMAIN_MODEL})
        self.edges = self.fixture.practice.reading.graph.edges
        self.cart = next(iter(blocks_of(self.fixture, "EntityRoot")), None)

    with it("should relate the root to the class it composes and the class it associates with"):
        related = sorted(edge.child.name for edge in self.edges.from_parent("dependsOn", self.cart)) if self.cart else []
        expect(related).to(equal(["Customer", "Line"]))

    with it("should report no class the document relates to another as orphaned, only the one it relates to none"):
        expect(orphaned_in(self.fixture)).to(equal(["Coupon"]))


# A bookshop of three bounded contexts as its two documents write it, after the templates: the bounded-context map
# with integrations and events, and the domain model whose roots hold one another by identity.
_THREE_CONTEXTS = Path(__file__).resolve().parents[1] / "model" / "_examples" / "trip" / "three-contexts"
_BOOKSHOP_DOCUMENTS = {
    ".context/bounded-context-map.md": (_THREE_CONTEXTS / "bounded-context-map.md").read_text(encoding="utf-8"),
    ".context/domain-model.md": (_THREE_CONTEXTS / "domain-model.md").read_text(encoding="utf-8"),
}


def ddd_nodes(fixture: RuleFixture, kind: str) -> list:
    return fixture.practice.reading.in_graph.nodes(kind)


def reached(fixture: RuleFixture, kind: str, node) -> list[str]:
    """The names of the nodes an edge of kind leads to from node, in order of name."""
    return sorted(edge.child.name for edge in fixture.practice.reading.graph.edges.from_parent(kind, node))


def held_in(fixture: RuleFixture, kind: str) -> dict:
    """The nodes of kind, by the name of the node each sits under."""
    edges = fixture.practice.reading.graph.edges
    held: dict = {}
    for node in ddd_nodes(fixture, kind):
        held.setdefault(edges.direct_parent(node).name, []).append(node.name)
    return {parent: sorted(names) for parent, names in held.items()}


with description("DDD's reading of a bounded context map and a domain model no code realizes yet"):
    with before.all:
        self.fixture = RuleFixture(Ddd, _BOOKSHOP_DOCUMENTS)

    with it("should hold each bounded context the documents head, and no context for the folder"):
        expect(sorted(node.name for node in ddd_nodes(self.fixture, "BoundedContext"))).to(equal(["Catalogue", "Fulfilment", "Ordering"]))

    with it("should hold each aggregate once, under the bounded context that heads it"):
        expect(held_in(self.fixture, "Aggregate")).to(equal({"Ordering": ["Cart", "Order"], "Catalogue": ["Book"], "Fulfilment": ["Shipment"]}))

    with it("should hold each integration as a context mapping from its aggregate to the aggregate it reaches, with its pattern"):
        mappings = [
            (reached(self.fixture, "local", node), reached(self.fixture, "remote", node), node.get_fact("pattern"))
            for node in ddd_nodes(self.fixture, "ContextMapping")
        ]
        expect(sorted(mappings)).to(equal([
            (["Cart"], ["Book"], "Customer/Supplier"),
            (["Order"], ["Shipment"], "Open Host / Published Language"),
            (["Shipment"], ["Order"], "Conformist"),
        ]))

    with it("should hold each mapping under the bounded context of the aggregate that has the dependency"):
        expect({parent: len(names) for parent, names in held_in(self.fixture, "ContextMapping").items()}).to(equal({"Ordering": 2, "Fulfilment": 1}))

    with it("should hold each event of the event map, with the aggregate that emits it and the aggregates that consume it"):
        events = [
            (node.name, reached(self.fixture, "producer", node), reached(self.fixture, "consumers", node))
            for node in ddd_nodes(self.fixture, "DomainEvent")
        ]
        expect(sorted(events)).to(equal([("CartCheckedOut", ["Cart"], ["Order"]), ("OrderPaid", ["Order"], ["Shipment"])]))

    with it("should associate each root with the root its aggregate's integration reaches"):
        associated = {root.name: reached(self.fixture, "associates", root) for root in ddd_nodes(self.fixture, "EntityRoot")}
        expect(associated).to(equal({"Cart": ["Book"], "Order": ["Shipment"], "Book": [], "Shipment": ["Order"]}))

    with it("should relate a root to the classes its members are typed by and the classes its operations call"):
        cart = next(root for root in ddd_nodes(self.fixture, "EntityRoot") if root.name == "Cart")
        expect(reached(self.fixture, "dependsOn", cart)).to(equal(["Book", "CartLine"]))

    with it("should find the model conforms to the schema: a root is not required to associate with another"):
        expect(SchemaRuleRun(FRAMEWORK_RULES["conforms-to-schema"], self.fixture.context).hits()).to(equal([]))


_ORDERING_CODE = {
    "ordering/.context/bounded-context.md": "# Ordering\n\nWhere a Customer fills a Cart.\n\n[Cart](../cart) → Catalogue · [Book](../../catalogue/book)\n",
    "catalogue/.context/bounded-context.md": "# Catalogue\n\nThe books the shop sells.\n",
    "ordering/cart/cart.py": (
        "@aggregate_root\n@entity\nclass Cart:\n"
        '    """Module: Ordering | custom · Cart\n---<<Customer/Supplier>>--> [Book](../../catalogue/book/book.py)\ncontext: Catalogue\naggregate: Book\nentity: Book\nheld_by: BookId"""\n\n'
        "    cartId: CartId\n    # << association >>\n    # held by identity — Book lives in Catalogue · Book\n    bookId: BookId\n\n"
        "    def total(self) -> Money:\n        return 1\n\n\n"
        "@repository\nclass CartRepository:\n    def load(self, cartId: CartId) -> Cart:\n        return cartId\n"
    ),
    "ordering/cart/cart.ts": (
        "/**\n * Module: Ordering | custom · Cart\n * ---<<Customer/Supplier>>--> [Book](../../catalogue/book/book.ts)\n * context: Catalogue\n * aggregate: Book\n * entity: Book\n */\n"
        "@AggregateRoot()\n@Entity()\nclass Cart {\n  cartId: CartId;\n  total(): Money { return 1; }\n}\n\n"
        "@Repository()\nclass CartRepository {\n  load(cartId: CartId): Cart { return cartId; }\n}\n"
    ),
    "catalogue/book/book.py": (
        "@aggregate_root\n@entity\nclass Book:\n    bookId: BookId\n\n    def reprice(self, amount: Money) -> None:\n        return None\n\n\n"
        "@repository\nclass BookRepository:\n    def load(self, bookId: BookId) -> Book:\n        return bookId\n"
    ),
    "catalogue/book/book.ts": (
        "@AggregateRoot()\n@Entity()\nclass Book {\n  bookId: BookId;\n  reprice(amount: Money): void { return; }\n}\n\n"
        "@Repository()\nclass BookRepository {\n  load(bookId: BookId): Book { return bookId; }\n}\n"
    ),
}


def files_reached(fixture: RuleFixture, kind: str, node) -> list[str]:
    return sorted(edge.child.source.file for edge in fixture.practice.reading.graph.edges.from_parent(kind, node))


with description("DDD's reading of aggregates written in two languages, in folders named in lower case"):
    with before.all:
        self.fixture = RuleFixture(Ddd, _ORDERING_CODE)

    with it("should link a mapping's sides to the aggregates whose folders its sides link to"):
        mapping = ddd_nodes(self.fixture, "ContextMapping")[0]
        expect((reached(self.fixture, "local", mapping), reached(self.fixture, "remote", mapping))).to(equal((["cart"], ["book"])))

    with it("should have each repository access the root declared in its own file"):
        repositories = [block for block in ddd_nodes(self.fixture, "Repository") if block.name == "CartRepository"]
        accessed = sorted((block.source.file, files_reached(self.fixture, "accesses", block)) for block in repositories)
        expect(accessed).to(equal([("ordering/cart/cart.py", ["ordering/cart/cart.py"]), ("ordering/cart/cart.ts", ["ordering/cart/cart.ts"])]))

    with it("should associate a root with the root whose file its integration links to, the one written in its own language"):
        roots = [block for block in ddd_nodes(self.fixture, "EntityRoot") if block.name == "Cart"]
        associated = sorted((root.source.file, files_reached(self.fixture, "associates", root)) for root in roots)
        expect(associated).to(equal([("ordering/cart/cart.py", ["catalogue/book/book.py"]), ("ordering/cart/cart.ts", ["catalogue/book/book.ts"])]))

    with it("should join each building block to the Clean Engineering class read from the same file, which it is"):
        root = next(block for block in ddd_nodes(self.fixture, "EntityRoot") if block.source.file == "ordering/cart/cart.py")
        classes = [edge.child.node_id for edge in self.fixture.practice.reading.graph.edges.from_parent("isA", root)]
        expect(classes).to(equal([root.ooad_class.node_id]))


    with it("should join each aggregate to the Clean Engineering package or module of its folder, which it is"):
        cart = next(node for node in ddd_nodes(self.fixture, "Aggregate") if node.source.file == "ordering/cart")
        expect([edge.child.node_id.split(":", 2)[2] for edge in self.fixture.practice.reading.graph.edges.from_parent("isA", cart)]).to(equal(["ordering/cart"]))

    with context("with a bounded context whose folder has a module card"):
        with before.all:
            self.carded = RuleFixture(Ddd, {**_ORDERING_CODE, "ordering/.context/module-context.md": "# ordering\nWhere a Customer fills a Cart.\n"})

        with it("should join the bounded context to the Clean Engineering module of its folder"):
            ordering = next(node for node in ddd_nodes(self.carded, "BoundedContext") if node.name == "Ordering")
            joined = [edge.child.node_id for edge in self.carded.practice.reading.graph.edges.from_parent("isA", ordering)]
            expect(joined).to(equal(["clean_engineering:Module:ordering"]))

        with it("should join no module to a bounded context whose folder Clean Engineering reads nothing from"):
            catalogue = next(node for node in ddd_nodes(self.carded, "BoundedContext") if node.name == "Catalogue")
            expect(self.carded.practice.reading.graph.edges.from_parent("isA", catalogue)).to(equal([]))


with description("DDD's reading of a domain model beside the code of the aggregate it describes, its card naming the code's class"):
    with before.all:
        self.fixture = RuleFixture(
            Ddd,
            {
                "src/.context/domain-model.md": _SHOP_DOMAIN_MODEL,
                "src/cart/cart.py": "@aggregate_root\nclass Cart:\n    def total(self) -> int:\n        return 1\n",
            },
        )
        self.roots = blocks_of(self.fixture, "EntityRoot")
        self.carts = [node for node in ddd_nodes(self.fixture, "Aggregate") if node.name.lower() == "cart"]

    with it("should hold one root, read from the code"):
        expect([root.source.file for root in self.roots]).to(equal(["src/cart/cart.py"]))

    with it("should keep the document's card for the root as the root's place in markdown"):
        expect(self.roots[0].places["markdown"].file if self.roots else None).to(equal("src/.context/domain-model.md"))

    with it("should hold one aggregate, the one the folder at the aggregate's path holds, which keeps the document's section as its place in markdown"):
        expect([(node.source.file, node.places.get("markdown") and node.places["markdown"].file) for node in self.carts]).to(
            equal([("src/cart", "src/.context/domain-model.md")])
        )

    with it("should join no format to another with an edge"):
        expect(list(self.fixture.practice.reading.in_graph.edge_index.of("implements"))).to(equal([]))


# A bounded context's own file names each aggregate as a link to that aggregate's heading in the domain model. Here
# the links say what the names alone would not: Ordering's link is titled Cart and opens the heading Shopping Cart, the
# domain model heads Book under Library while Catalogue's file links it, and Ordering's file links no Order.
_LINK = "../../.context/domain-model.md"
_LINKED_SHOP = {
    "ordering/.context/bounded-context.md": f"# Ordering\n\nAggregates:\n- [Cart]({_LINK}#shopping-cart)\n\n[Cart]({_LINK}#shopping-cart) → Catalogue · [Book]({_LINK}#book)\n",
    "catalogue/.context/bounded-context.md": f"# Catalogue\n\nAggregates:\n- [Book]({_LINK}#book)\n",
    ".context/domain-model.md": (
        "# Domain Model — Bookshop\n\n"
        "## Ordering | custom\n\n"
        "### Shopping Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ cartId: CartId\n----\n+ total(): Money\n\n"
        "### Order\n\n#### Order <<Aggregate Root>> <<Entity>>\n\n------\n+ orderId: OrderId\n----\n+ submit(): void\n\n"
        "## Library | custom\n\n"
        "### Book\n\n#### Book <<Aggregate Root>> <<Entity>>\n\n------\n+ isbn: Isbn\n----\n+ price(): Money\n"
    ),
}


def aggregates_owned_by(fixture: RuleFixture, context_name: str) -> list[str]:
    """The aggregates the graph puts under the bounded context called context_name, in order of name."""
    owner = next(node for node in ddd_nodes(fixture, "BoundedContext") if node.name == context_name)
    owned = fixture.practice.reading.graph.edges.from_parent("owns", owner)
    return sorted(edge.child.name for edge in owned if edge.child.type == "Aggregate")


with description("DDD's reading of bounded contexts whose files link their aggregates to the domain model"):
    with before.all:
        self.fixture = RuleFixture(Ddd, _LINKED_SHOP)

    with it("should give a context the aggregate at the heading its link opens, whatever words the link shows"):
        expect(aggregates_owned_by(self.fixture, "Ordering")).to(equal(["Shopping Cart"]))

    with it("should give a context the aggregate its link opens, though the domain model heads it under another context"):
        expect(aggregates_owned_by(self.fixture, "Catalogue")).to(equal(["Book"]))

    with it("should not give a context that writes links an aggregate its file does not link, though the domain model heads it under the context's name"):
        expect(aggregates_owned_by(self.fixture, "Ordering")).not_to(contain("Order"))

    with it("should link a mapping's sides to the aggregates at the headings its sides link to"):
        mapping = ddd_nodes(self.fixture, "ContextMapping")[0]
        expect((reached(self.fixture, "local", mapping), reached(self.fixture, "remote", mapping))).to(equal((["Shopping Cart"], ["Book"])))

    with context("beside a context whose file names its aggregates in plain words"):
        with before.all:
            plain = {**_LINKED_SHOP, "ordering/.context/bounded-context.md": "# Ordering\n\nAggregates:\n- Shopping Cart\n- Order\n"}
            self.fixture = RuleFixture(Ddd, plain)

        with it("should give that context no aggregate, since a heading of the same name in the domain model is no link"):
            expect(aggregates_owned_by(self.fixture, "Ordering")).to(equal([]))


def _domain_model_naming_root(heading: str) -> str:
    """The shop's domain model, its aggregate root's card headed as heading."""
    return _SHOP_DOMAIN_MODEL.replace("#### Cart <<Aggregate Root>> <<Entity>>", heading)


with description("DDD's reading of a domain model whose card and the code class it describes are named apart"):
    with context("the card naming the class Basket, the code naming it Cart"):
        # The shop read once, its card and its code naming the root apart.
        with before.all:
            self.fixture = RuleFixture(
                Ddd,
                {
                    "src/.context/domain-model.md": _domain_model_naming_root("#### Basket <<Aggregate Root>> <<Entity>>"),
                    "src/cart/cart.py": "@aggregate_root\nclass Cart:\n    def total(self) -> int:\n        return 1\n",
                },
            )

        with it("should hold two roots, the code's and the card's, since a rename in one format alone is a removal and an addition"):
            expect(sorted(root.source.file for root in blocks_of(self.fixture, "EntityRoot"))).to(equal(["src/.context/domain-model.md", "src/cart/cart.py"]))

        with it("should report the aggregate's two roots, so the person renames one format to match the other"):
            expect(" ".join(SchemaRuleRun(BY_SLUG["exactly-one-root"], self.fixture.context).hits())).to(contain("Basket", "Cart", "2 roots"))

    with context("the document's aggregate at a path no folder holds"):
        with it("should hold two aggregates, the document's and the folder's"):
            fixture = RuleFixture(
                Ddd,
                {
                    "src/.context/domain-model.md": _SHOP_DOMAIN_MODEL.replace("### Cart", "### Basket"),
                    "src/cart/cart.py": "@aggregate_root\nclass Cart:\n    def total(self) -> int:\n        return 1\n",
                },
            )
            expect(sorted(node.source.file for node in ddd_nodes(fixture, "Aggregate"))).to(equal(["src/.context/domain-model.md", "src/cart"]))


def _context_document(title: str, heading: str, body: str = "") -> str:
    """A document of the domain titled title that heads one bounded context as heading, with an aggregate Cart under it."""
    return f"# {title}\n\n{heading}\n\n{body}### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ cartId: CartId\n----\n+ total(): Money\n"


with description("DDD's reading of two documents that each head a bounded context of one name"):
    with before.all:
        self.fixture = RuleFixture(Ddd, {
            ".context/bounded-context-map.md": _context_document("Bounded Context Map", "## Ordering | custom"),
            ".context/domain-model.md": _context_document("Domain Model", "## Ordering | custom"),
        })

    with it("should hold one bounded context at the path its name gives, which both documents write"):
        expect([node.path for node in ddd_nodes(self.fixture, "BoundedContext")]).to(equal(["ordering"]))

    with it("should hold one aggregate Cart at the path under it, which both documents write"):
        expect([node.path for node in ddd_nodes(self.fixture, "Aggregate")]).to(equal(["ordering/cart"]))

    with context("one of which heads it under another name"):
        with it("should hold a bounded context at each path"):
            fixture = RuleFixture(Ddd, {
                ".context/bounded-context-map.md": _context_document("Bounded Context Map", "## Orders | custom"),
                ".context/domain-model.md": _context_document("Domain Model", "## Ordering | custom"),
            })
            expect(sorted(node.path for node in ddd_nodes(fixture, "BoundedContext"))).to(equal(["ordering", "orders"]))


_ORDERING_CART_CODE = "@aggregate_root\n@entity\nclass Cart:\n    def total(self) -> int:\n        return 1\n"


def context_of_folder(fixture: RuleFixture, folder: str) -> str:
    """The name of the node the aggregate a folder holds sits under."""
    aggregate = next(node for node in ddd_nodes(fixture, "Aggregate") if node.source.file == folder)
    return fixture.practice.reading.graph.edges.direct_parent(aggregate).name


with description("DDD's reading of a domain model heading a bounded context beside a folder of the code its name spells"):
    with context("whose context names no module"):
        with it("should not place the folder's aggregate under the context, since a name alike is no link"):
            fixture = RuleFixture(Ddd, {
                ".context/domain-model.md": _context_document("Domain Model", "## Ordering | custom"),
                "ordering/cart/cart.py": _ORDERING_CART_CODE,
            })
            expect(context_of_folder(fixture, "ordering/cart")).not_to(equal("Ordering"))

    with context("whose context names the folder as its module"):
        with it("should place the folder's aggregate under the context"):
            fixture = RuleFixture(Ddd, {
                ".context/domain-model.md": _context_document("Domain Model", "## Ordering | custom", "**Module:** `ordering`\n\n"),
                "ordering/cart/cart.py": _ORDERING_CART_CODE,
            })
            expect(context_of_folder(fixture, "ordering/cart")).to(equal("Ordering"))


def _shop_with_event_map(entry: str) -> dict[str, str]:
    """A domain model of a Cart and an Order whose event map lists entry."""
    order = "### Order\n\n#### Order <<Aggregate Root>> <<Entity>>\n\n------\n+ orderId: OrderId\n----\n+ submit(): void\n\n"
    return {".context/domain-model.md": _context_document("Domain Model", "## Ordering | custom").replace("### Cart", order + "### Cart") + f"\n## event map\n\n- {entry}\n"}


def events_read(fixture: RuleFixture) -> list[tuple]:
    """Each event the graph holds, with the aggregates that produce and consume it."""
    return [(node.name, reached(fixture, "producer", node), reached(fixture, "consumers", node)) for node in ddd_nodes(fixture, "DomainEvent")]


with description("DDD's reading of a domain model's event map"):
    with context("whose entry links its producer and its consumer to their headings"):
        with it("should hold the event with the aggregate at each heading as its producer and its consumer"):
            fixture = RuleFixture(Ddd, _shop_with_event_map("CartCheckedOut: emitted by [Cart](#cart); consumed by [Order](#order)"))
            expect(events_read(fixture)).to(equal([("CartCheckedOut", ["Cart"], ["Order"])]))

    with context("whose entry names its consumer in plain words"):
        with it("should give the event no aggregate as its consumer, though an aggregate has that name, since words name no heading"):
            fixture = RuleFixture(Ddd, _shop_with_event_map("CartCheckedOut: emitted by [Cart](#cart); consumed by Order"))
            expect(events_read(fixture)).to(equal([("CartCheckedOut", ["Cart"], [])]))

    with context("whose entry names its producer in plain words"):
        with it("should hold no event, since words name no heading of an aggregate that emits it"):
            fixture = RuleFixture(Ddd, _shop_with_event_map("CartCheckedOut: emitted by Cart; consumed by [Order](#order)"))
            expect(events_read(fixture)).to(equal([]))
