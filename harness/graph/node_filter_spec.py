"""A filter collecting the nodes a view asks for from a practice's explorer tree: a chain of relationship edges, such as
operations each invoking the next, runs deeper than Python's call stack, as it does in a graph of a whole repository,
and the filter still walks it to the end (Ledger-5, card d81edcc29f06)."""

import json
import sys

from expects import be_below, contain, equal, expect
from mamba import before, description, it

from harness.graph.graph import Graph
from harness.graph.node_filter import Filter, _placed_above
from harness.installation.data_class import data_of
import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds

# Deeper than the call stack a walk visiting each node's children by calling itself could reach.
_CHAIN = sys.getrecursionlimit() * 2
# The most one operation's answer takes, but the texts of the rules it is the first of the answer to name, which come
# once an answer: about 2.8 KB a node on harness/chat's 326 nodes, where the chain of ancestors made it 0.5 to 1 MB
# on a whole repository.
_ONE_NODE_CHARACTERS = 10_000


with description("a filter of a practice's explorer tree"):
    with description("with a chain of operations each invoking the next"):
        with before.all:
            self.graph = Graph()
            self.part = self.graph.practices.named("clean_engineering").reading.in_graph
            cart = self.part.add_file("OoadClass", "shop/cart.py", "Cart")
            self.graph.edges.link("owns", self.part.root, cart)
            operations = [self.part.add_file("Operation", f"shop/step{index}.py") for index in range(_CHAIN)]
            for caller, called in zip(operations, operations[1:]):
                self.graph.edges.link("owns", cart, caller)
                self.graph.edges.relate("invokes", caller, called)
            self.graph.edges.link("owns", cart, operations[-1])
            self.part.root.tree.rebuild()
            self.cart = cart
            self.last = operations[-1]

        with description("that collects the nodes read from the last operation's file"):
            with before.all:
                kept = Filter(self.graph, {"paths": [f"shop/step{_CHAIN - 1}.py"]})
                self.found = kept.collect([self.part.root])

            with it("should collect the last operation"):
                expect([found.node for found in self.found]).to(equal([self.last]))

            # Card 9357b8d8d4e1: the walk reached the last operation through every invokes before it, and named that
            # whole chain as its ancestors, so return_nodes answered 0.5 to 1 MB a node on a whole repository.
            with it("should name as its ancestors only the nodes its tree places it under"):
                expect(self.found[0].ancestors).to(equal([self.part.root.node_id, self.cart.node_id]))

            with it("should answer what the operation carries of its own in a few kilobytes"):
                own = {key: value for key, value in data_of(self.found[0]).items() if key != "rule_texts"}
                expect(len(json.dumps(own))).to(be_below(_ONE_NODE_CHARACTERS))

        with description("that collects every operation"):
            with before.all:
                self.found = Filter(self.graph, {"types": ["Operation"]}).collect([self.part.root])

            with it("should collect each operation once"):
                expect(len(self.found)).to(equal(_CHAIN))

            with it("should name the class above the first operation as the way to it"):
                expect(self.found[0].ancestors[-1]).to(equal(self.cart.node_id))


def _cart_and_till() -> tuple[Graph, object, dict]:
    """A graph of a cart holding its add and a till holding its charge: the graph, the practice's part and the nodes by name."""
    graph = Graph()
    part = graph.practices.named("clean_engineering").reading.in_graph
    nodes = {
        "Cart": part.add_file("OoadClass", "shop/cart.py", "Cart"),
        "Till": part.add_file("OoadClass", "shop/till.py", "Till"),
        "add": part.add_file("Operation", "shop/cart_add.py", "add"),
        "charge": part.add_file("Operation", "shop/till_charge.py", "charge"),
    }
    for parent, child in ((part.root, "Cart"), (part.root, "Till"), ("Cart", "add"), ("Till", "charge")):
        graph.edges.link("owns", parent if not isinstance(parent, str) else nodes[parent], nodes[child])
    return graph, part, nodes


with description("a node's ancestors in a tree whose nodes relate to each other"):
    with description("that invoke each other in a loop"):
        with before.all:
            graph, part, nodes = _cart_and_till()
            graph.edges.relate("invokes", nodes["add"], nodes["charge"])
            graph.edges.relate("invokes", nodes["charge"], nodes["add"])
            part.root.tree.rebuild()
            self.root, self.nodes = part.root, nodes
            self.found = Filter(graph, {"types": ["Operation"]}).collect([part.root])

        with it("should end, collecting each operation once"):
            expect(sorted(found.node.name for found in self.found)).to(equal(["add", "charge"]))

        with it("should name as the ancestors of each the nodes its tree places it under"):
            expect({found.node.name: found.ancestors for found in self.found}).to(
                equal({"add": [self.root.node_id, self.nodes["Cart"].node_id], "charge": [self.root.node_id, self.nodes["Till"].node_id]})
            )

    with description("where one operation invokes another of a class of its own"):
        with before.all:
            graph, part, nodes = _cart_and_till()
            graph.edges.relate("invokes", nodes["add"], nodes["charge"])
            part.root.tree.rebuild()
            self.root, self.nodes = part.root, nodes
            self.found = Filter(graph, {"name": "charge"}).collect([part.root])

        with it("should name as the invoked operation's ancestors its own place in the tree, not the invoker's"):
            expect(self.found[0].ancestors).to(equal([self.root.node_id, self.nodes["Till"].node_id]))

    with description("of a practice's root, which sits above every node"):
        with it("should be none"):
            _, part, _ = _cart_and_till()
            expect(_placed_above(part.root)).to(equal([]))


def _shop() -> tuple[Graph, object, object]:
    """A graph of a shop module holding a cart with its total and a till with its charge, each read from a file of its own:
    the graph, the practice's root and the cart."""
    graph = Graph()
    part = graph.practices.named("clean_engineering").reading.in_graph
    shop = part.add_file("Module", "shop", "shop")
    cart = part.add_file("OoadClass", "shop/cart.py", "Cart")
    total = part.add_file("Operation", "shop/cart_total.py", "total")
    till = part.add_file("OoadClass", "shop/till.py", "Till")
    charge = part.add_file("Operation", "shop/till_charge.py", "charge")
    for parent, child in ((part.root, shop), (shop, cart), (cart, total), (shop, till), (till, charge)):
        graph.edges.link("owns", parent, child)
    part.root.tree.rebuild()
    return graph, part.root, cart


with description("a filter narrowed to a session's areas"):
    with before.all:
        self.graph, self.root, self.cart = _shop()

    with description("whose area names the cart class"):
        with before.all:
            kept = Filter(self.graph, {"areas": {"clean_engineering": [self.cart.path]}})
            self.found = [found.node.name for found in kept.collect([self.root])]

        with it("should keep the cart and the total it holds"):
            expect(self.found).to(equal(["Cart", "total"]))

    with description("whose areas name only another practice"):
        with before.all:
            kept = Filter(self.graph, {"areas": {"stories": ["sell-books"]}})
            self.found = kept.collect([self.root])

        with it("should keep no node of the practice no area names"):
            expect(self.found).to(equal([]))

    with description("whose areas name no path"):
        with before.all:
            kept = Filter(self.graph, {"areas": {"clean_engineering": []}})
            self.found = [found.node.name for found in kept.collect([self.root])]

        with it("should keep every node, as a session holding no area shows the whole graph"):
            expect(self.found).to(equal(["shop", "Cart", "total", "Till", "charge"]))


# A guidance panel with Specification off and Implementation on lists the story map and the story tests: a scenario of
# a scenarios file sits under a story the story map lists, so only the files its nodes are written in leave it out
# (card f8e72a7139ba part 2).
with description("a filter naming the files its nodes are written in"):
    with before.all:
        self.graph, self.root, _ = _shop()

    with description("that names the cart's file and the charge's"):
        with before.all:
            kept = Filter(self.graph, {"written_in": ["shop/cart.py", "shop/till_charge.py"]})
            self.found = [found.node.name for found in kept.collect([self.root])]

        with it("should keep the cart and the charge, and not the total read under the cart from a file not named"):
            expect(self.found).to(equal(["Cart", "charge"]))


# A chat names a practice as the guidance writes it and a node type as a tool's name does, so graph.return_nodes found
# nothing for practice "BDD" and type "description" while the graph held the describe (card 43239d6315c9).
_DESCRIBE = "a file written whole by staging its text beside it"
_SPEC_FILE = "harness/process/file_swap_spec.py"


with description("a filter naming its practice and node type as a person writes them"):
    with before.all:
        self.graph = Graph()
        bdd = self.graph.practices.named("bdd").reading.in_graph
        spec = bdd.add_file("Spec", _SPEC_FILE, "file_swap_spec")
        described = bdd.add_file("Description", f"{_SPEC_FILE}#describe", _DESCRIBE)
        self.graph.edges.link("owns", bdd.root, spec)
        self.graph.edges.link("descriptions", spec, described)
        bdd.root.tree.rebuild()
        clean = self.graph.practices.named("clean_engineering").reading.in_graph
        cart = clean.add_file("OoadClass", "shop/cart.py", "Cart")
        self.graph.edges.link("owns", clean.root, cart)
        clean.root.tree.rebuild()
        self.roots = [bdd.root, clean.root]

    with description("that finds a describe by its name"):
        with before.all:
            kept = Filter(self.graph, {"practice": "BDD", "type": "description", "name": _DESCRIBE})
            self.found = [found.node.name for found in kept.collect(self.roots)]

        with it("should find the describe"):
            expect(self.found).to(equal([_DESCRIBE]))

    with description("that finds a describe by the file it is written in"):
        with before.all:
            kept = Filter(self.graph, {"practices": ["BDD"], "types": ["Description"], "paths": [_SPEC_FILE]})
            self.found = [found.node.name for found in kept.collect(self.roots)]

        with it("should find the describe"):
            expect(self.found).to(equal([_DESCRIBE]))

    with description("that names its practice by its title and its node type as a tool's name writes it"):
        with before.all:
            kept = Filter(self.graph, {"practice": "Clean Engineering", "type": "ooad-class"})
            self.found = [found.node.name for found in kept.collect(self.roots)]

        with it("should find the class, and no node of another practice"):
            expect(self.found).to(equal(["Cart"]))


class _AskedFilter(Filter):
    """A filter that keeps the name of each node it is asked whether it keeps."""

    def __init__(self, graph: Graph, request: dict) -> None:
        super().__init__(graph, request)
        self.asked: list[str] = []

    def matches(self, node) -> bool:
        self.asked.append(node.name)
        return super().matches(node)


# graph.return_nodes for harness/chat walked every node of every practice's tree, about 250,000, to answer the 600 under
# that folder, and sent every rule no check had run with no violation: 3.3 MB, 7-11 s (card bdf717056bba).
with description("a filter naming one file of a practice's tree"):
    with before.all:
        self.graph, self.root, self.cart = _shop()
        # Opened by names, as a session's graph is, a node whose rules no check has run holds them unchecked.
        self.graph.reads.opened_by_names = True
        self.kept = _AskedFilter(self.graph, {"paths": ["shop/cart.py"]})
        self.found = self.kept.collect([self.root])

    with it("should keep the cart and the total it holds"):
        expect([found.node.name for found in self.found]).to(equal(["Cart", "total"]))

    with it("should ask about no node of a file it does not name, nor below one"):
        expect(self.kept.asked).not_to(contain("Till"))

    with it("should send no rule that no check has run and that names no violation"):
        sent = [rule for found in self.found for rule in data_of(found)["rules"]]
        expect([rule["slug"] for rule in sent if rule["status"] == "unchecked" and not rule["violations"]]).to(equal([]))


with description("graph.return_nodes naming one practice"):
    with before.all:
        self.graph, self.root, _ = _shop()
        stories = self.graph.practices.named("stories").reading.in_graph
        epic = stories.add_file("Epic", "story-map.md", "Sell Books")
        self.graph.edges.link("owns", stories.root, epic)
        stories.root.tree.rebuild()
        self.asked: list[str] = []
        matches = Filter.matches

        def asked(filter: Filter, node) -> bool:
            self.asked.append(node.practice.key)
            return matches(filter, node)

        Filter.matches = asked
        try:
            self.graph.return_nodes({"practice": "clean_engineering", "paths": ["shop/cart.py"]})
        finally:
            Filter.matches = matches

    with it("should ask about no node of another practice"):
        expect(self.asked).not_to(contain("stories"))
