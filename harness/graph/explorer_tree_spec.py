"""A practice's explorer tree, built from its edges: a long chain of relationship edges, such as operations each
invoking the next, is placed whole, however much deeper it runs than Python's call stack."""

import gc
import json
import sys
import threading
import time
from collections.abc import Callable
from unittest.mock import patch

from expects import be_above, be_below, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.graph.graph import Graph, Node, NodeTree
from harness.graph.graph_rules_collection import GraphRule
from harness.graph.location import Location
from harness.graph.node_filter import Filter
from harness.graph.settled_heap import SETTLED_HEAP
from harness.installation.data_class import data_of
import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds

# Deeper than the call stack a node placing its children by calling itself could reach.
_CHAIN = sys.getrecursionlimit() * 2
# A unit example's budget, in seconds.
_UNIT_BUDGET_SECONDS = 0.1
# How long the tree placed in the background holds a call reading it, in seconds.
_HELD_FOR_SECONDS = 0.05


with description("a practice's explorer tree"):
    with description("with a class of many operations, each running the same rules, read as one branch"):
        with before.all:
            graph = Graph()
            part = graph.practices.named("clean_engineering").reading.in_graph
            cart = part.add_file("OoadClass", "cart.py", "Cart")
            graph.edges.link("owns", part.root, cart)
            for index in range(20):
                graph.edges.link("owns", cart, part.add_file("Operation", f"step{index}"))
            part.root.tree.rebuild()
            self.branch = data_of(graph.explorer_branch(cart.node_id))
            self.text = json.dumps(self.branch)
            self.operation = self.branch["children"][0]

        with it("should name each rule an operation runs by its slug, with its status there"):
            expect(sorted(self.operation["rules"][0])).to(equal(["slug", "status", "violations"]))

        with it("should hold each rule's text once, however many operations run it"):
            texts = [body for body in self.branch["rule_texts"].values() if body]
            expect([self.text.count(json.dumps(body)) for body in texts]).to(equal([1] * len(texts)))

        with it("should hold the text of every rule an entry of the branch names"):
            named = {rule["slug"] for entry in [self.branch, *self.branch["children"]] for rule in entry["rules"]}
            expect(sorted(set(self.branch["rule_texts"]) & named)).to(equal(sorted(named)))

    # Card 60058fc5eccd: py-spy on a one-file check found the server rebuilding the explorer trees of the graph it took
    # the changes into for 5 s: each node sorted its practice's edge kinds and looked its edges up kind by kind, leaf or
    # not, and each relationship edge looked for the group it goes under along the node's children.
    with description("with a class owning thousands of operations and depending on thousands of classes, rebuilt"):
        with before.all:
            graph = Graph()
            part = graph.practices.named("clean_engineering").reading.in_graph
            self.cart = part.add_file("OoadClass", "cart.py", "Cart")
            graph.edges.link("owns", part.root, self.cart)
            for index in range(2000):
                graph.edges.link("owns", self.cart, part.add_file("Operation", f"step{index}"))
            for index in range(2000):
                other = part.add_file("OoadClass", f"other{index}.py", f"Other{index}")
                graph.edges.link("owns", part.root, other)
                graph.edges.relate("depends_on", self.cart, other)
            # The cdd server settles its heap once a graph is built, so the collections a rebuild sets off walk only
            # what the rebuild made, never the graph or what the rest of the process holds.
            SETTLED_HEAP.settle_held()
            started = time.perf_counter()
            part.root.tree.rebuild()
            self.seconds = time.perf_counter() - started

        with after.all:
            gc.unfreeze()

        with it("should place every class it depends on under one group for the kind"):
            groups = [child for child in self.cart.children if child.is_group]
            expect([(group.name, len(group.children)) for group in groups]).to(equal([("depends_on", 2000)]))

        with it("should rebuild within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

    with description("with fifty thousand operations under five hundred classes, rebuilt"):
        with before.all:
            graph = Graph()
            part = graph.practices.named("clean_engineering").reading.in_graph
            self.classes = []
            for number in range(500):
                held = part.add_file("OoadClass", f"c{number}.py", f"C{number}")
                graph.edges.link("owns", part.root, held)
                for index in range(100):
                    graph.edges.link("owns", held, part.add_file("Operation", f"c{number}step{index}"))
                self.classes.append(held)
            # The cdd server settles its heap once a graph is built, so the collections a rebuild sets off walk only
            # what the rebuild made, never the graph or what the rest of the process holds.
            SETTLED_HEAP.settle_held()
            started = time.perf_counter()
            part.root.tree.rebuild()
            self.seconds = time.perf_counter() - started

        with after.all:
            gc.unfreeze()

        with it("should place each class's operations under it"):
            expect({len(held.children) for held in self.classes}).to(equal({100}))

        with it("should rebuild within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

    with description("with a chain of operations each invoking the next"):
        with before.all:
            graph = Graph()
            practice = graph.practices.named("clean_engineering")
            self.part = practice.reading.in_graph
            cart = self.part.add_file("OoadClass", "cart.py", "Cart")
            graph.edges.link("owns", self.part.root, cart)
            operations = [
                self.part.add_file("Operation", f"step{index}")
                for index in range(_CHAIN)
            ]
            for caller, called in zip(operations, operations[1:]):
                graph.edges.link("owns", cart, caller)
                graph.edges.relate("invokes", caller, called)
            graph.edges.link("owns", cart, operations[-1])
            self.part.root.tree.rebuild()
            self.last = operations[-1]
            self.cart = cart

        with it("should place the last operation of the chain under its class"):
            expect(self.last.parent).to(equal(self.cart))

    with description("with parts of two kinds its practice lists in source order, written in turn in one file"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("stories").reading.in_graph
            story = self.part.add_file("Story", "order.md", "Place Order")
            graph.edges.link("owns", self.part.root, story)
            placed = [("Scenario", "scenarios", "first", 2), ("Background", "background", "shared", 5), ("Scenario", "scenarios", "second", 8)]
            for type, kind, name, line in placed:
                node = self.part.add_file(type, f"{name}.md", name)
                node.place(Location("order.md", line, line))
                graph.edges.link(kind, story, node)
            self.part.root.tree.rebuild()
            self.story = story

        with it("should place them in the order the file writes them, whatever their kind"):
            expect([child.name for child in self.story.children]).to(equal(["first", "shared", "second"]))

    with description("with packages read from folders, some placed at its root and one under another package"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("clean_engineering").reading.in_graph
            self.packages = {}
            for relative in ["src", "bookshop/src", "story_tests"]:
                self.packages[relative] = self.part.add_file("Package", relative, relative.rsplit("/", 1)[-1])
                graph.edges.link("owns", self.part.root, self.packages[relative])
            confirm = self.part.add_file("Package", "story_tests/check-out/confirm-order", "confirm-order")
            graph.edges.link("owns", self.packages["story_tests"], confirm)
            self.part.root.tree.rebuild()
            self.top = self.part.root.tree.serialize().children
            self.confirm = confirm

        with it("should label each package at the root by its path from the root"):
            expect([entry.label for entry in self.top]).to(equal(["src", "bookshop/src", "story_tests"]))

        with it("should label a package under another by its path from that package's folder"):
            expect(self.top[2].children[0].label).to(equal("check-out/confirm-order"))

        with it("should keep the label when its branch is read on its own"):
            expect(self.confirm.tree.serialize(via=self.confirm.parent).label).to(equal("check-out/confirm-order"))

    with description("with two classes of one name in two files and a class whose name no other shares"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("clean_engineering").reading.in_graph
            for relative, name in [("ordering/order.py", "Order"), ("ordering/order.ts", "Order"), ("ordering/cart.py", "Cart")]:
                graph.edges.link("owns", self.part.root, self.part.add_file("OoadClass", relative, name))
            self.part.root.tree.rebuild()
            self.labels = [entry.label for entry in self.part.root.tree.serialize().children]

        with it("should label each of the two by its name and its file"):
            expect(self.labels[:2]).to(equal(["Order (order.py)", "Order (order.ts)"]))

        with it("should label the class no other shares a name with by its name alone"):
            expect(self.labels[2]).to(equal("Cart"))

    with description("with two classes of one name in two files of one name"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("clean_engineering").reading.in_graph
            for relative in ["catalogue/views.py", "ordering/views.py"]:
                graph.edges.link("owns", self.part.root, self.part.add_file("OoadClass", relative, "_module"))
            self.part.root.tree.rebuild()
            self.labels = [entry.label for entry in self.part.root.tree.serialize().children]

        with it("should label each by its name and its file's path"):
            expect(self.labels).to(equal(["_module (catalogue/views.py)", "_module (ordering/views.py)"]))

    with description("with a step whose text links a term to its definition"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("stories").reading.in_graph
            step = self.part.add_file("Step", "submit_order_story.test.py", "given the Customer has [Cart](../../.context/domain-model.md#cart) cart with Tiny Tales")
            graph.edges.link("owns", self.part.root, step)
            self.part.root.tree.rebuild()
            self.entry = self.part.root.tree.serialize().children[0]

        with it("should label the step by its sentence, with the link's text in place of the link"):
            expect(self.entry.label).to(equal("given the Customer has Cart cart with Tiny Tales"))

        with it("should keep the step's name as its text holds it"):
            expect(self.entry.node.name).to(equal("given the Customer has [Cart](../../.context/domain-model.md#cart) cart with Tiny Tales"))

    with description("with a class named for its own type, as this repository's class OoadClass is (Flick-1, card c47c13bbf6e4)"):
        with before.all:
            graph = Graph()
            self.part = graph.practices.named("clean_engineering").reading.in_graph
            self.named = self.part.add_file("OoadClass", "harness/graph/ooad.py", "OoadClass")
            graph.edges.link("owns", self.part.root, self.named)
            self.operation = self.part.add_file("Operation", "harness/graph/ooad_operations.py", "fields")
            graph.edges.link("owns", self.named, self.operation)
            self.part.root.tree.rebuild()
            self.graph = graph

        with it("should write the class with its operation under it"):
            entry = self.part.root.tree.serialize().children[0]
            expect([child.node.name for child in entry.children]).to(equal(["fields"]))

        with it("should let a filter keep the class"):
            kept = Filter(self.graph, {"types": ["OoadClass"]}).collect([self.part.root])
            expect([found.node for found in kept]).to(equal([self.named]))


def _shop(with_till: bool, with_add: bool) -> tuple:
    """A practice's graph of a shop module holding a cart, with its add and total operations when asked, and a till whose
    charge invokes the cart's total when asked; answers the graph, its practice's part, and its nodes by name."""
    graph = Graph()
    part = graph.practices.named("clean_engineering").reading.in_graph
    nodes = {"shop": part.add_file("Module", "shop", "shop"), "Cart": part.add_file("OoadClass", "shop/cart.py", "Cart")}
    graph.edges.link("owns", part.root, nodes["shop"])
    graph.edges.link("owns", nodes["shop"], nodes["Cart"])
    for name in ("add", "total") if with_add else ("total",):
        nodes[name] = part.add_file("Operation", f"shop/cart_{name}.py", name)
        graph.edges.link("owns", nodes["Cart"], nodes[name])
    if with_till:
        _add_till(graph, part, nodes)
    return graph, part, nodes


def _add_till(graph: Graph, part, nodes: dict) -> None:
    nodes["Till"] = part.add_file("OoadClass", "shop/till.py", "Till")
    nodes["charge"] = part.add_file("Operation", "shop/till_charge.py", "charge")
    graph.edges.link("owns", nodes["shop"], nodes["Till"])
    graph.edges.link("owns", nodes["Till"], nodes["charge"])
    graph.edges.relate("invokes", nodes["charge"], nodes["total"])


def _placed(part) -> list[tuple]:
    """Each node of part with the node it sits under and its children, and the children of each group under it."""
    found = []
    for node in [part.root, *part.nodes()]:
        groups = [[held.node_id for held in child.children] for child in node.children if child.is_group]
        found.append((node.node_id, node.parent.node_id if node.parent is not None else None, [child.node_id for child in node.children], groups))
    return sorted(found)


with description("a practice's explorer tree placed again after its edges changed under some of its nodes"):
    with before.all:
        graph, self.part, nodes = _shop(with_till=False, with_add=True)
        self.part.root.tree.rebuild()
        self.part.drop([nodes["add"]])
        self.part.edge_index.drop_touching([nodes["add"]])
        _add_till(graph, self.part, nodes)
        self.placing = []
        placements = NodeTree._placements

        def counted(tree, offered):
            self.placing.append(tree._node.name)
            return placements(tree, offered)

        NodeTree._placements = counted
        try:
            self.part.root.tree.rebuild()
        finally:
            NodeTree._placements = placements
        _whole, self.whole, _nodes = _shop(with_till=True, with_add=False)
        self.whole.root.tree.rebuild()

    with it("should place every node where a tree placed whole from the same edges places it"):
        expect(_placed(self.part)).to(equal(_placed(self.whole)))

    with it("should leave the nodes whose edges did not change as they were placed"):
        expect([name for name in self.placing if name in (self.part.root.name, "total")]).to(equal([]))


def _priced_cart(gathered: bool) -> tuple:
    """A cart owning its add and total operations and a pricing concept, which gathers total when asked."""
    graph, part, nodes = _shop(with_till=False, with_add=True)
    nodes["Pricing"] = part.add_file("Concept", "shop/cart_pricing.py", "Pricing")
    graph.edges.link("owns", nodes["Cart"], nodes["Pricing"])
    if gathered:
        graph.edges.gather("gathers", nodes["Pricing"], nodes["total"])
    return graph, part, nodes


with description("a practice's explorer tree placed again after a part of a class came to gather one of its members"):
    with before.all:
        graph, self.part, nodes = _priced_cart(gathered=False)
        self.part.root.tree.rebuild()
        graph.edges.gather("gathers", nodes["Pricing"], nodes["total"])
        self.part.root.tree.rebuild()
        _whole, self.whole, _nodes = _priced_cart(gathered=True)
        self.whole.root.tree.rebuild()

    with it("should place the member under the part, where a tree placed whole from the same edges places it"):
        expect(_placed(self.part)).to(equal(_placed(self.whole)))


def _screen_showing_a_story() -> tuple:
    """A graph whose UX screen shows a story of the Stories practice, both trees placed: the graph, the screen, the
    story, and the edge between them."""
    graph = Graph()
    ux = graph.practices.named("ux").reading.in_graph
    stories = graph.practices.named("stories").reading.in_graph
    screen = ux.add_file("Screen", "ux.json", "Guidance page")
    graph.edges.link("owns", ux.root, screen)
    story = stories.add_file("Story", "story-map.md", "Toggle Pane")
    graph.edges.link("owns", stories.root, story)
    graph.edges.relate("shows_stories", screen, story)
    graph.practices.rebuild_trees()
    graph.explorer_branch(screen.node_id)
    return graph, screen, story, graph.edges.from_parent("shows_stories", screen)[0]


# Issue #261: a refresh of a story file read the story again and led the edge a UX screen keeps into it to the story
# read again (``PracticeLoading.carry_edges``), but placed again only the Stories tree: the screen's group still listed
# the story as first read, which no edge led to any more, and opening the screen in the Graph app failed with a KeyError.
with description("a node of one practice that shows a node of another, once a refresh read the node it shows again"):
    with before.all:
        graph, self.screen, story, edge = _screen_showing_a_story()
        stories = graph.practices.named("stories")
        stories.reading.in_graph.drop([story])
        self.again = stories.reading.in_graph.add_file("Story", "story-map.md", "Toggle Pane")
        stories.reading.in_graph.loading.carry(graph.practices.named("ux"), edge)
        stories.reading.in_graph.loading.carry_edges()
        graph.practices.rebuild_trees([stories])
        self.shown = graph.explorer_branch(self.screen.node_id).children

    with it("should list the node read again under the group of the edge that leads to it"):
        expect([entry.node for entry in self.shown]).to(equal([self.again]))

    with it("should carry the edge that leads to the node read again"):
        expect([entry.edge.child for entry in self.shown]).to(equal([self.again]))


# #216: graph.return_nodes, the first read of the explorer trees after the cdd server restored this repository's saved
# graph, placed every practice's tree on the call's own thread, about 8 s of Python every other call waited behind. The
# warm read places them in the background instead, a practice at a time, giving way to the calls beside it, and a call
# that reads a tree while it is placed waits for it, counted as waiting, not as holding the interpreter.
_OPERATIONS_OF_A_CLASS = 300


def _class_of_many_operations() -> tuple[Graph, Node]:
    """A graph whose Clean Engineering practice holds a class of many operations, its tree still to place."""
    graph = Graph()
    part = graph.practices.named("clean_engineering").reading.in_graph
    cart = part.add_file("OoadClass", "cart.py", "Cart")
    graph.edges.link("owns", part.root, cart)
    for index in range(_OPERATIONS_OF_A_CLASS):
        graph.edges.link("owns", cart, part.add_file("Operation", f"step{index}"))
    graph.practices.rebuild_trees()
    return graph, cart


def _in_the_background(placing: Callable[[], None]) -> threading.Thread:
    """placing run on a thread of its own as a run in the background, as the warm read runs, started."""
    def placed() -> None:
        with BACKGROUND_RUNS.running("placing the explorer trees"):
            placing()

    thread = threading.Thread(target=placed, name="placing the explorer trees")
    thread.start()
    return thread


with description("a graph's explorer trees placed in the background, as the warm read after a restore places them"):
    with context("given a class of many operations"):
        with before.all:
            graph, self.cart = _class_of_many_operations()
            self.gave_way = []
            self.placed_on = []
            rebuild = NodeTree.rebuild

            def rebuilt(tree) -> None:
                self.placed_on.append(threading.current_thread().name)
                rebuild(tree)

            with patch("harness.agent_tools.thread_waits.GIVE_WAY_EVERY", 10), \
                    patch.object(BACKGROUND_RUNS, "_give_way", side_effect=lambda *_: self.gave_way.append(1)), \
                    patch.object(NodeTree, "rebuild", rebuilt):
                _in_the_background(graph.practices.place_each_tree).join()
                self.children = list(self.cart.children)

        with it("should give way to the calls beside it as it places"):
            expect(len(self.gave_way)).to(be_above(_OPERATIONS_OF_A_CLASS // 10 - 1))

        with it("should place the tree on the run in the background alone, leaving none for a call to place"):
            expect(self.placed_on).to(equal(["placing the explorer trees"]))

        with it("should place the class's operations under it"):
            expect(len(self.children)).to(equal(_OPERATIONS_OF_A_CLASS))

    with context("given a call reading a node's place while the tree is placed"):
        with before.all:
            graph, self.cart = _class_of_many_operations()
            placing, go_on = threading.Event(), threading.Event()
            rebuild = NodeTree.rebuild

            def rebuilt_once_told(tree) -> None:
                placing.set()
                go_on.wait(5)
                rebuild(tree)

            with patch.object(NodeTree, "rebuild", rebuilt_once_told):
                background = _in_the_background(graph.practices.place_each_tree)
                placing.wait(5)
                threading.Timer(_HELD_FOR_SECONDS, go_on.set).start()
                thread = threading.get_ident()
                waited = THREAD_WAITS.seconds_waited(thread)
                self.children = list(self.cart.children)
                self.waited = THREAD_WAITS.seconds_waited(thread) - waited
                background.join()

        with it("should count its wait for the tree as waiting"):
            expect(self.waited).to(be_above(_HELD_FOR_SECONDS / 2))

        with it("should read the node's place once the tree is placed"):
            expect(len(self.children)).to(equal(_OPERATIONS_OF_A_CLASS))


# The person, 2026-12-16: "violations should show on graph nodes and aggregate up".
# Card 9b39e3b56078: the trees are read whole and kept to what the guidance panel chose in the page, so a closed entry the
# panel did not choose needs to say what lies below it, or the page keeps it with nothing below to show.
with description("an explorer entry that leaves out the entries below it"):
    with before.all:
        graph = Graph()
        part = graph.practices.named("stories").reading.in_graph
        part.offer_node_types(["Epic", "Story", "Scenario", "Step"])
        # An epic comes opened with the tree (types_opened_with_tree, d1370a794), so the entry closed is a story,
        # whose scenarios files are read on the server.
        epic = part.add_file("Epic", ".context/story-map.md", "Sell Books")
        story = part.add_file("Story", ".context/story-map.md", "Add Book")
        scenario = part.add_file("Scenario", "story_tests/sell-books/add-book.md", "Add one book")
        graph.edges.link("owns", part.root, epic)
        graph.edges.link("owns", epic, story)
        graph.edges.link("scenarios", story, scenario)
        graph.edges.link("steps", scenario, part.add_file("Step", "story_tests/sell-books/add-book.md", "Given a shopper"))
        graph.edges.link("scenarios", story, part.add_file("Scenario", "story_tests/sell-books/add-books.md", "Add two books"))
        part.root.tree.rebuild()
        self.part, self.epic_node, self.scenario = part, epic, scenario
        self.story = data_of(graph.explorer_branch(epic.node_id))["children"][0]
        self.graph = graph

    with it("should name the node types of every entry below it, every level down"):
        expect(sorted(self.story["below"]["types"])).to(equal(["Scenario", "Step"]))

    with it("should name the format groups of the files the nodes below it are read from"):
        expect(self.story["below"]["format_groups"]).to(equal(["markdown"]))

    with it("should name the practices of the nodes below it"):
        expect(self.story["below"]["practices"]).to(equal(["stories"]))

    with it("should name the files the nodes below it are read from, while they are few"):
        expect(sorted(self.story["below"]["files"])).to(equal(["story_tests/sell-books/add-book.md", "story_tests/sell-books/add-books.md"]))

    with it("should say that is all that lies below it, while every file below is read"):
        expect(self.story["below"]["is_whole"]).to(equal(True))

    with it("should name nothing below an entry that leaves nothing out"):
        scenario = data_of(self.graph.explorer_branch(self.scenario.node_id))
        expect([child["below"] for child in scenario["children"]]).to(equal([None]))

    with context("with a file below it the graph has not read yet"):
        with before.all:
            reading = type(self.graph.practices.named("stories").reading)
            with patch.object(reading, "is_unread", lambda _reading, node: node.name == "Add two books"):
                self.unread = data_of(self.graph.explorer_branch(self.epic_node.node_id))["children"][0]["below"]

        with it("should say it may not be all that lies below it"):
            expect(self.unread["is_whole"]).to(equal(False))

        with it("should name every node type its practice offers, any of which the file may hold"):
            expect(set(self.unread["types"]) >= {"Scenario", "Step"}).to(equal(True))


def _entry_labelled(entries: list[dict], label: str) -> dict:
    """The entry labelled label among entries or any entry below them."""
    for entry in entries:
        if entry["label"] == label:
            return entry
        found = _entry_labelled(entry["children"], label) if entry["children"] else None
        if found is not None:
            return found
    return None


with description("a story map of epics holding sub-epics, answered as one tree"):
    with before.all:
        graph = Graph()
        part = graph.practices.named("stories").reading.in_graph
        part.offer_node_types(["Epic", "SubEpic", "Story", "Scenario", "Step"])
        epic = part.add_file("Epic", ".context/story-map.md", "Sell Books")
        # A node of a type made for a whole file is one per file, so each sub-epic is given a file of its own.
        outer = part.add_file("SubEpic", ".context/fill-cart.md", "Fill Cart")
        inner = part.add_file("SubEpic", ".context/add-items.md", "Add Items")
        story = part.add_file("Story", ".context/story-map.md", "Add Book")
        graph.edges.link("owns", part.root, epic)
        graph.edges.link("owns", epic, outer)
        graph.edges.link("owns", outer, inner)
        graph.edges.link("owns", inner, story)
        graph.edges.link("scenarios", story, part.add_file("Scenario", "story_tests/sell-books/add-book.md", "Add one book"))
        part.root.tree.rebuild()
        asked: dict[str, int] = {}
        matches = Filter.matches

        def counted(wanted: Filter, node: Node) -> bool:
            asked[node.node_id] = asked.get(node.node_id, 0) + 1
            return matches(wanted, node)

        with patch.object(Filter, "matches", counted):
            self.trees = data_of(graph.explorer_trees({"practices": ["stories"]}))
        self.asked = asked

    with it("should ask the filter of each node once, walking the tree once, however deep its sub-epics nest"):
        # Each epic and sub-epic the tree comes holding open walked its own nodes again: 185 walks of 346,117 entries
        # for one answer on this repository, 3.9-13 s (card bdf717056bba).
        expect(max(self.asked.values())).to(equal(1))

    with it("should come holding each epic and sub-epic open, down to the story"):
        inner = _entry_labelled(self.trees, "Add Items")
        expect([child["label"] for child in inner["children"]]).to(equal(["Add Book"]))

    with it("should leave the story closed, with what lies below it named"):
        story = _entry_labelled(self.trees, "Add Book")
        expect((story["children"], story["children_left_out"], story["below"]["types"])).to(equal(([], 1, ["Scenario"])))


with description("an explorer entry totalling the violations of its node and every node under it"):
    with before.all:
        from harness.graph.explorer import ViolationTotals
        from harness.graph.violation import FoundBy, FoundOn, Violation

        graph = Graph()
        part = graph.practices.named("clean_engineering").reading.in_graph
        cart = part.add_file("OoadClass", "cart.py", "Cart")
        graph.edges.link("owns", part.root, cart)
        pay = part.add_file("Operation", "pay")
        refund = part.add_file("Operation", "refund")
        graph.edges.link("owns", cart, pay)
        graph.edges.link("owns", cart, refund)
        part.root.tree.rebuild()
        broken = lambda node: Violation(FoundBy("keep-operations-small-focused", "clean_engineering", FoundOn(node.node_id)), "too long")  # noqa: E731
        held = [broken(pay), broken(pay), broken(cart), Violation(FoundBy("source-parses", "clean_engineering"), "names no node")]
        totals = ViolationTotals(graph.node, held, lambda practice: part.root if practice == "clean_engineering" else None)
        self.branch = data_of(graph.explorer_branch(cart.node_id).totalled(totals))
        self.root = data_of(graph.explorer_branch(part.root.node_id).totalled(totals))

    with it("should give a node with violations its own count"):
        expect({child["node"]["name"]: child["violation_total"] for child in self.branch["children"]}).to(equal({"pay": 2, "refund": 0}))

    with it("should give a parent the total of its own violations and those of every node under it"):
        expect(self.branch["violation_total"]).to(equal(3))

    with it("should give a node whose children the answer leaves out the total of the nodes under it all the same"):
        expect(self.root["children"][0]["violation_total"]).to(equal(3))

    with it("should count a violation that names no node on its practice's root, as the guidance panel's chip counts it"):
        expect(self.root["violation_total"]).to(equal(4))


# Card d2118d625561: a chat's graph.batch of 13 edits filled much of a robot's context, each edit sending the whole
# explorer entry of the node it made, about 4,000 characters, most of them every rule the node runs, none finding anything.
with description("a node an edit made, as a chat is sent it"):
    with before.all:
        graph = Graph()
        part = graph.practices.named("clean_engineering").reading.in_graph
        cart = part.add_file("OoadClass", "cart.py", "Cart")
        graph.edges.link("owns", part.root, cart)
        self.operations = [part.add_file("Operation", f"step{index}") for index in range(2)]
        for operation in self.operations:
            graph.edges.link("owns", cart, operation)
        part.root.tree.rebuild()
        self.cart, self.placed = cart, graph.made_in_tree([self.operations[1]])[0]
        self.sent = data_of(self.placed.for_chat())
        self.slug = self.placed.entry.rules[0].slug

    with it("should name the node by its identity"):
        expect(self.sent["node"]).to(equal(data_of(self.placed.entry)["node"]))

    with it("should name the entry it sits under and the one before it"):
        expect((self.sent["under"], self.sent["after"])).to(equal((self.cart.node_id, self.operations[0].node_id)))

    with it("should send none of the rules it runs that found nothing on it"):
        expect((sorted(self.sent), self.sent["findings"])).to(equal((["after", "findings", "node", "under"], [])))

    with context("that a rule it runs found something on"):
        with before.all:
            found = property(lambda rule: ["found here"] if rule.slug == self.slug else [])
            with patch.object(GraphRule, "violations", found):
                self.sent = data_of(self.placed.for_chat())

        with it("should send that rule alone, with what it found"):
            expect([(rule["slug"], rule["violations"]) for rule in self.sent["findings"]]).to(equal([(self.slug, ["found here"])]))
