"""The session's filter of its checkout's one graph (CDR 0007 of harness/graph): three areas, each the node paths of a
practice the work touches, kept in its session.json and edited as the work goes on. The graph itself is faked at the
one class the filter asks whether a path is a node's (*GraphNodePaths*), since a unit example reads no graph; the real
graph answers it in session_filter_heavy_spec.py."""
import json
import shutil
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a published session tool makes its session with
from harness.agent_tools.agent_tools import ToolsetReference
from harness.guidance.practice_catalogue import UnknownPractice
from space.session import Session, Sessions
from space.session.files.session_files import NamedPathNotFoundError
from space.session.session_filter import AREAS, AreaNode, GraphNodePaths, MisshapenFilterError, NotANodePathError, UnknownAreaError
from space.session.session_graph import SessionGraph
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ThrowawayProject

# The node paths the faked graph holds, by practice: a sub-epic and a story of the story map, and a package of the code.
HELD_PATHS = {
    "stories": {"sell-books/fill-cart", "sell-books/fill-cart/add-book-to-cart", "sell-books/pay"},
    "clean_engineering": {"shop/cart", "shop/payment"},
}
FILL_CART = "sell-books/fill-cart"
ADD_BOOK = "sell-books/fill-cart/add-book-to-cart"
PAY = "sell-books/pay"


# What the faked graph's links say of the primary area: the story that uses the cart, and the code the cart uses.
LINKED = {"impacted": {"stories": [PAY]}, "depended_on": {"clean_engineering": ["shop/payment"]}}


def reach_in_faked_graph(node_paths: GraphNodePaths, primary: dict) -> tuple[dict, dict]:
    return (LINKED["impacted"], LINKED["depended_on"]) if primary else ({}, {})


def missing_from_faked_graph(node_paths: GraphNodePaths, practice: str, paths: list[str]) -> list[str]:
    if practice not in HELD_PATHS:
        raise UnknownPractice(practice, tuple(HELD_PATHS))
    return [path for path in paths if path not in HELD_PATHS[practice]]


with description("the three areas a session filters its graph by") as self:
    with before.each:
        self.faked_graph = patch.object(GraphNodePaths, "missing", missing_from_faked_graph)
        self.faked_graph.start()
        self.faked_links = patch.object(GraphNodePaths, "reach", reach_in_faked_graph)
        self.faked_links.start()
        self.project = ThrowawayProject()
        folder = self.project.root / ".sessions" / "fill-cart"
        folder.mkdir(parents=True)
        self.file = folder / "session.json"
        self.file.write_text(json.dumps({"name": "fill-cart", "title": "Fill the cart"}), encoding="utf-8")
        self.session = Sessions(self.project.root).named("fill-cart")

    with after.each:
        self.project.close()
        self.faked_graph.stop()
        self.faked_links.stop()

    def saved(self) -> dict:
        return json.loads(self.file.read_text(encoding="utf-8"))

    with context("in a session.json that holds no filter"):
        with it("should name the three areas in the person's words, primary area of change first"):
            expect(AREAS).to(equal(("primary_area_of_change", "areas_impacted", "areas_depended_on")))

        with it("should read each area as holding nothing yet"):
            expect(self.session.filter.areas).to(equal({area: {} for area in AREAS}))

        with it("should leave the file without a filter when something else is saved"):
            self.session.record.update(lambda fields: setattr(fields, "title", "Fill the whole cart"), "title")
            expect("filter" in self.saved()).to(equal(False))

        with it("should narrow its views to no area, so they show the whole graph"):
            expect(self.session.filter.shown_areas).to(equal({}))

    with context("with the primary area of change set to a sub-epic and a story of the story map"):
        with before.each:
            self.session.filter.set("primary_area_of_change", "stories", [FILL_CART, ADD_BOOK])

        with it("should keep the area in session.json's filter, its node paths under the practice"):
            expect(self.saved()["filter"]).to(equal({"primary_area_of_change": {"stories": [FILL_CART, ADD_BOOK]}}))

        with it("should keep the fields the file already held"):
            expect(self.saved()["title"]).to(equal("Fill the cart"))

        with it("should read the area back from the file in another process's sessions"):
            again = Sessions(self.project.root).named("fill-cart")
            expect(again.filter.of("primary_area_of_change")).to(equal({"stories": [FILL_CART, ADD_BOOK]}))

        with context("then the code it changes added to the same area"):
            with it("should hold each practice's paths apart"):
                self.session.filter.add("primary_area_of_change", "clean_engineering", ["shop/cart"])
                expect(self.session.filter.of("primary_area_of_change")).to(equal({"stories": [FILL_CART, ADD_BOOK], "clean_engineering": ["shop/cart"]}))

        with context("then a path added that the area already holds"):
            with it("should keep it once, in its first place"):
                self.session.filter.add("primary_area_of_change", "stories", [PAY, FILL_CART])
                expect(self.session.filter.of("primary_area_of_change")["stories"]).to(equal([FILL_CART, ADD_BOOK, PAY]))

        with context("then a story removed from it"):
            with it("should keep the rest"):
                self.session.filter.remove("primary_area_of_change", "stories", [ADD_BOOK])
                expect(self.session.filter.of("primary_area_of_change")).to(equal({"stories": [FILL_CART]}))

        with context("then every path of the practice removed"):
            with it("should leave the practice out of the area and the empty area out of the file"):
                self.session.filter.remove("primary_area_of_change", "stories", [FILL_CART, ADD_BOOK])
                expect("filter" in self.saved()).to(equal(False))

        with context("then a path removed that the graph no longer holds, such as one renamed since"):
            with it("should remove it without asking the graph"):
                self.session.filter.add("areas_impacted", "stories", [PAY])
                HELD_PATHS["stories"].discard(PAY)
                try:
                    self.session.filter.remove("areas_impacted", "stories", [PAY])
                finally:
                    HELD_PATHS["stories"].add(PAY)
                expect(self.session.filter.of("areas_impacted")).to(equal({}))

        with context("then the area set again"):
            with it("should hold only the paths set last for that practice"):
                self.session.filter.set("primary_area_of_change", "stories", [PAY])
                expect(self.session.filter.of("primary_area_of_change")).to(equal({"stories": [PAY]}))

        with context("then the areas impacted and the areas depended on set"):
            with it("should keep each area apart"):
                self.session.filter.set("areas_impacted", "stories", [PAY])
                self.session.filter.set("areas_depended_on", "clean_engineering", ["shop/payment"])
                expect(self.session.filter.areas).to(equal({
                    "primary_area_of_change": {"stories": [FILL_CART, ADD_BOOK]},
                    "areas_impacted": {"stories": [PAY]},
                    "areas_depended_on": {"clean_engineering": ["shop/payment"]},
                }))

        with context("then a story the primary area holds also set as an area impacted, and the code it uses as an area depended on"):
            with before.each:
                self.session.filter.set("areas_impacted", "stories", [ADD_BOOK, PAY])
                self.session.filter.set("areas_depended_on", "clean_engineering", ["shop/payment"])

            with it("should narrow its views to every area's paths by practice, each once, in the order the areas come"):
                expect(self.session.filter.shown_areas).to(equal({
                    "stories": [FILL_CART, ADD_BOOK, PAY],
                    "clean_engineering": ["shop/payment"],
                }))

    with context("with the areas worked out from the graph for a primary area of change"):
        with before.each:
            self.session.filter.set("areas_impacted", "clean_engineering", ["shop/cart"])
            self.answered = self.session.filter.work_out({"stories": [FILL_CART]})

        with it("should set the primary area of change as given"):
            expect(self.session.filter.of("primary_area_of_change")).to(equal({"stories": [FILL_CART]}))

        with it("should set the areas impacted to the nodes whose links reach the primary area, in place of those held"):
            expect(self.session.filter.of("areas_impacted")).to(equal({"stories": [PAY]}))

        with it("should set the areas depended on to the nodes the primary area's links reach"):
            expect(self.session.filter.of("areas_depended_on")).to(equal({"clean_engineering": ["shop/payment"]}))

        with it("should answer every area"):
            expect(self.answered).to(equal(self.session.filter.areas))

    with context("asked to work out the areas from a name, not a node's path"):
        with it("should refuse it, naming the path, and keep nothing"):
            expect(lambda: self.session.filter.work_out({"stories": ["Fill Cart"]})).to(raise_error(NotANodePathError, contain("Fill Cart")))

    with context("asked to set an area that is none of the three"):
        with it("should refuse it, naming the area and the three there are"):
            expect(lambda: self.session.filter.set("roots", "stories", [FILL_CART])).to(
                raise_error(UnknownAreaError, contain("roots", "primary_area_of_change, areas_impacted, areas_depended_on"))
            )

    with context("asked to set a name, not a node's path"):
        with it("should refuse it, naming each path no node of the practice is at"):
            expect(lambda: self.session.filter.set("primary_area_of_change", "stories", [FILL_CART, "Add Book To Cart"])).to(
                raise_error(NotANodePathError, contain("Add Book To Cart", "stories"))
            )

        with it("should keep nothing"):
            try:
                self.session.filter.set("primary_area_of_change", "stories", [FILL_CART, "Add Book To Cart"])
            except NotANodePathError:
                pass
            expect(self.session.filter.of("primary_area_of_change")).to(equal({}))

    with context("asked to add paths of a practice the graph does not hold"):
        with it("should refuse it, naming the practice"):
            expect(lambda: self.session.filter.add("areas_impacted", "astrology", ["stars"])).to(raise_error(UnknownPractice, contain("astrology")))

    with context("in a session.json whose filter is wrongly shaped"):
        with it("should refuse an area that is a list, naming the filter"):
            self.file.write_text(json.dumps({"name": "fill-cart", "filter": {"areas_impacted": [PAY]}}), encoding="utf-8")
            session = Sessions(self.project.root).named("fill-cart")
            expect(lambda: session.filter.areas).to(raise_error(MisshapenFilterError, contain("filter", PAY)))

    with context("set and read by calls to the published tools, naming the session's session.json"):
        with before.each:
            self.tools = ToolsetReference.of(Session).made().tools
            self.named = {"session": ".sessions/fill-cart/session.json"}

        with it("should set an area and answer every area"):
            answered = self.tools["set_area"].invoke({**self.named, "area": "areas_impacted", "practice": "stories", "paths": [PAY]}, project=self.project.root)
            expect(answered).to(equal({"primary_area_of_change": {}, "areas_impacted": {"stories": [PAY]}, "areas_depended_on": {}}))

        with it("should add to an area and keep it in session.json"):
            self.tools["add_to_area"].invoke({**self.named, "area": "areas_depended_on", "practice": "clean_engineering", "paths": ["shop/payment"]}, project=self.project.root)
            expect(self.saved()["filter"]).to(equal({"areas_depended_on": {"clean_engineering": ["shop/payment"]}}))

        with it("should remove from an area"):
            self.session.filter.set("areas_impacted", "stories", [PAY, FILL_CART])
            self.tools["remove_from_area"].invoke({**self.named, "area": "areas_impacted", "practice": "stories", "paths": [PAY]}, project=self.project.root)
            expect(self.saved()["filter"]).to(equal({"areas_impacted": {"stories": [FILL_CART]}}))

        with it("should work out the areas from the primary area of change"):
            answered = self.tools["work_out_areas"].invoke({**self.named, "primary_area_of_change": {"stories": [FILL_CART]}}, project=self.project.root)
            expect(answered["areas_depended_on"]).to(equal({"clean_engineering": ["shop/payment"]}))

        with it("should read the areas"):
            self.session.filter.set("primary_area_of_change", "stories", [FILL_CART])
            answered = self.tools["areas"].invoke(self.named, project=self.project.root)
            expect(answered["primary_area_of_change"]).to(equal({"stories": [FILL_CART]}))

        with context("for the nodes a file is read into"):
            with before.each:
                self.cart = [AreaNode("clean_engineering", "shop/cart", "Cart", "Class")]
                self.faked_file = patch.object(GraphNodePaths, "read_from", lambda node_paths, path: self.cart if path.name == "cart.py" else [])
                self.faked_file.start()
                # Interaction: the session's graph made current before the file is looked for in it.
                self.graph_made_current = []
                self.faked_current = patch.object(SessionGraph, "current", lambda graph, call=None, files=None: self.graph_made_current.append(call))
                self.faked_current.start()
                (self.project.root / "shop").mkdir()
                (self.project.root / "shop" / "cart.py").write_text("class Cart: ...\n", encoding="utf-8")

            with after.each:
                self.faked_file.stop()
                self.faked_current.stop()

            def nodes_of_file(self, path: str) -> list[AreaNode]:
                return self.tools["file_nodes"].invoke({**self.named, "path": path}, project=self.project.root)

            with it("should answer them, the graph made current first"):
                expect((self.nodes_of_file("shop/cart.py"), len(self.graph_made_current))).to(equal((self.cart, 1)))

            with it("should refuse a file that is not there, naming it"):
                expect(lambda: self.nodes_of_file("shop/old_cart.py")).to(raise_error(NamedPathNotFoundError, contain("shop/old_cart.py")))

            def added(self, path: str, area: str) -> dict:
                return self.tools["add_file_to_area"].invoke({**self.named, "path": path, "area": area}, project=self.project.root)

            with context("added to an area from the file menu"):
                with it("should add what the file holds and say so"):
                    answered = self.added("shop/cart.py", "areas_impacted")
                    expect((answered.said, self.saved()["filter"])).to(equal(("Cart added to Areas impacted", {"areas_impacted": {"clean_engineering": ["shop/cart"]}})))

                with it("should keep what the area already holds once and say so"):
                    self.session.filter.set("areas_impacted", "clean_engineering", ["shop/cart"])
                    answered = self.added("shop/cart.py", "areas_impacted")
                    expect((answered.said, answered.added, self.saved()["filter"])).to(equal(("Cart is already in Areas impacted", [], {"areas_impacted": {"clean_engineering": ["shop/cart"]}})))

                with it("should add nothing from a file the graph reads nothing from and say why"):
                    (self.project.root / "notes.md").write_text("notes\n", encoding="utf-8")
                    answered = self.added("notes.md", "areas_depended_on")
                    expect((answered.said, self.saved().get("filter", {}))).to(equal(("notes.md was not added to Areas depended on: the knowledge graph reads nothing from it", {})))


class HeldNodes:
    """Fake: the nodes one practice of a session's graph holds, asked for all of them or for those at a path."""

    def __init__(self, *nodes: SimpleNamespace) -> None:
        self._nodes = list(nodes)

    def nodes(self) -> list[SimpleNamespace]:
        return list(self._nodes)

    def named_only(self) -> list[SimpleNamespace]:
        return []

    def nodes_at_path(self, path: str) -> list[SimpleNamespace]:
        return [node for node in self._nodes if node.path == path and node.type != "File"]


def node_of(name: str, path: str, type_label: str, type: str = "") -> SimpleNamespace:
    return SimpleNamespace(name=name, path=path, type_label=type_label, type=type or type_label, is_group=False)


class NamesFirstReads:
    """Fake: the reads of a graph opened by names, which holds a node under a story or a module only once its path is
    opened (``GraphReads.open_path``), noting each path opened, and a spec or a class only once every name is listed
    (``GraphReads.list_every_name``); and notes the files it is asked to read at once."""

    def __init__(self, not_read_yet: dict[str, list[SimpleNamespace]] | None = None, not_listed_yet: dict[str, list[SimpleNamespace]] | None = None) -> None:
        self._not_read_yet = not_read_yet or {}
        self._not_listed_yet = not_listed_yet or {}
        self.read_at_once: list[list[str]] = []
        self.held: dict[str, HeldNodes] = {}
        self.opened: list[tuple[str, str]] = []
        # Whether the caller holds the graph's reads now (``GraphReads.taken``).
        self.is_taken = False

    @contextmanager
    def taken(self):
        self.is_taken = True
        try:
            yield
        finally:
            self.is_taken = False

    def list_every_name(self) -> None:
        for practice_key, nodes in self._not_listed_yet.items():
            self.held[practice_key]._nodes += nodes
        self._not_listed_yet = {}

    def files_toward(self, _practice_key: str, read_path: str) -> list[str]:
        return [f"{read_path.split('/')[0]}.md"]

    def open_files(self, files: list[str]) -> None:
        self.read_at_once.append(files)

    def open_path(self, practice_key: str, read_path: str) -> None:
        self.opened.append((practice_key, read_path))
        held = self.held[practice_key]
        held._nodes += [node for node in self._not_read_yet.pop(practice_key, []) if read_path.startswith(node.path) or node.path.startswith(read_path)]


class FakedGraph:
    """Fake: a session's graph, its practices by key and its reads."""

    def __init__(self, practices: SimpleNamespace, reads: NamesFirstReads) -> None:
        self.practices, self.reads = practices, reads


def session_on(reads: NamesFirstReads | None = None, **nodes_by_practice: HeldNodes) -> SimpleNamespace:
    """Fake: a session whose graph holds these practices' nodes, read by reads."""
    reads = reads or NamesFirstReads()
    reads.held = nodes_by_practice
    opened = {key: SimpleNamespace(key=key, reading=SimpleNamespace(in_graph=held)) for key, held in nodes_by_practice.items()}
    return SimpleNamespace(graph=FakedGraph(SimpleNamespace(opened=opened, named=lambda key: opened[key]), reads))


with description("the nodes a person sees in a session's areas, and those found to add to one") as self:
    with before.each:
        # Pay is held twice, as the story map and its scenarios file each read it.
        self.node_paths = GraphNodePaths(session_on(
            stories=HeldNodes(
                node_of("Sell Books", "sell-books", "Epic"),
                node_of("Fill Cart", FILL_CART, "Sub-epic"),
                node_of("Pay", PAY, "Story"),
                node_of("Pay", PAY, "Story"),
                node_of("Pay by card", f"{PAY}/pay-by-card", "Scenario"),
                node_of("Prepay an order", "sell-books/prepay-an-order", "Story"),
                node_of("payments.md", "sell-books/payments.md", "File"),
            ),
            clean_engineering=HeldNodes(node_of("payment", "shop/payment", "Package")),
        ))

    with context("for an area holding nodes of two practices"):
        with it("should name each node with its practice, path and kind, in the order the area holds them"):
            expect(self.node_paths.nodes_of({"stories": [PAY], "clean_engineering": ["shop/payment"]})).to(equal([
                AreaNode("stories", PAY, "Pay", "Story"),
                AreaNode("clean_engineering", "shop/payment", "payment", "Package"),
            ]))

    with context("for an area holding a path no node is at any more, such as a story renamed since"):
        with it("should answer the path with no name, so a person can take it out"):
            expect(self.node_paths.nodes_of({"stories": ["sell-books/pay-now"]})).to(equal([AreaNode("stories", "sell-books/pay-now", "", "")]))

    with context("for an area holding nodes of a practice the graph does not hold"):
        with it("should answer each path with no name"):
            expect(self.node_paths.nodes_of({"ux": ["cart-screen"]})).to(equal([AreaNode("ux", "cart-screen", "", "")]))

    # Card ff6d88a35590: a session's graph opens by names, epics down to stories (card baf9af6cecfc), so a scenario in an
    # area is held only once its story's scenarios file is read.
    with context("for an area holding a scenario of a story whose scenarios file the graph has not read yet"):
        with before.each:
            self.reads = NamesFirstReads({"stories": [node_of("Pay by voucher", f"{PAY}/pay-by-voucher", "Scenario")]})
            self.node_paths = GraphNodePaths(session_on(self.reads, stories=HeldNodes(node_of("Pay", PAY, "Story"))))

        with it("should open the scenario's path and name it"):
            expect(self.node_paths.nodes_of({"stories": [f"{PAY}/pay-by-voucher"]})).to(equal([AreaNode("stories", f"{PAY}/pay-by-voucher", "Pay by voucher", "Scenario")]))

        with it("should find the scenario there when it is put in an area"):
            expect(self.node_paths.missing("stories", [f"{PAY}/pay-by-voucher"])).to(equal([]))

    # 112 of the 541 nodes of session graph-ui came with no name on 2026-12-15, every spec of BDD among them, as if they
    # were renamed, until the graph had listed the names its files give (card 300fb6bcbc31).
    with context("for an area holding a spec whose name the graph has not listed yet"):
        with before.each:
            self.node_paths = GraphNodePaths(session_on(NamesFirstReads(not_listed_yet={"bdd": [node_of("pay_spec", "pay-spec", "Spec")]}), bdd=HeldNodes()))

        with it("should name the spec"):
            expect(self.node_paths.nodes_of({"bdd": ["pay-spec"]})).to(equal([AreaNode("bdd", "pay-spec", "pay_spec", "Spec")]))

        with it("should find the spec there when it is put in an area"):
            expect(self.node_paths.missing("bdd", ["pay-spec"])).to(equal([]))

    # Read one node at a time, the nodes of that session took over a minute.
    with context("for an area holding many nodes"):
        with it("should read the files that hold them at once, each one time"):
            reads = NamesFirstReads()
            GraphNodePaths(session_on(reads, stories=HeldNodes(node_of("Pay", PAY, "Story")))).nodes_of({"stories": [PAY, FILL_CART, "ship-books/pack"]})
            expect(reads.read_at_once).to(equal([["sell-books.md", "ship-books.md"]]))

    with context("found by a word, whatever its letters' case"):
        with it("should answer the node of that name first, then those whose name starts with it, then those holding it, each once and no file"):
            expect([(node.name, node.path) for node in self.node_paths.matching("pay")]).to(equal([
                ("Pay", PAY),
                ("payment", "shop/payment"),
                ("Pay by card", f"{PAY}/pay-by-card"),
                ("Prepay an order", "sell-books/prepay-an-order"),
            ]))

    with context("found by a node's whole path"):
        with it("should answer that node"):
            expect(self.node_paths.matching(FILL_CART)).to(equal([AreaNode("stories", FILL_CART, "Fill Cart", "Sub-epic")]))

    with context("found by no word"):
        with it("should answer none"):
            expect(self.node_paths.matching("  ")).to(equal([]))

    with context("found by a word many nodes hold"):
        with it("should answer only the first twenty"):
            held = HeldNodes(*(node_of(f"Pay {number}", f"sell-books/pay-{number}", "Story") for number in range(30)))
            expect(GraphNodePaths(session_on(stories=held)).matching("pay")).to(have_len(20))


class LinksInTo:
    """Fake: the edge index of a graph where each of linking links to one node, and the tree holds no node under another but
    the properties of linked, which its class holds by an edge of their own."""

    def __init__(self, linked: SimpleNamespace, *linking: SimpleNamespace, properties: tuple[SimpleNamespace, ...] = ()) -> None:
        self._linked = linked
        self._edges = [SimpleNamespace(parent=node, child=linked, display="reference") for node in linking]
        self._held = [SimpleNamespace(parent=linked, child=node, display="grouped") for node in properties]

    def reaching(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return self._edges if node is self._linked else []

    def leaving(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return self._held if node is self._linked else []

    def belongs_to(self, node: SimpleNamespace) -> SimpleNamespace | None:
        return next((edge.parent for edge in self._held if edge.child is node), None)

    def placed_children(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return [edge.child for edge in self.leaving(node)]


with description("the areas worked out from a graph where a story and the story map's file link to the primary area") as self:
    with before.each:
        fill_cart, pay = node_of("Fill Cart", FILL_CART, "Sub-epic"), node_of("Pay", PAY, "Story")
        story_map = node_of("story-map.md", "story-map-md", "File")
        held = HeldNodes(fill_cart, pay, story_map)
        held.edge_index = LinksInTo(fill_cart, story_map, pay)
        session = session_on(stories=held)
        for node in held.nodes():
            node.practice = session.graph.practices.opened["stories"]
        self.impacted, _ = GraphNodePaths(session).reach({"stories": [FILL_CART]})

    with it("should impact the story and not the file, which holds nodes and is none a person can put in an area"):
        expect(self.impacted).to(equal({"stories": [PAY]}))


class UsersReadLater(NamesFirstReads):
    """Fake: the reads of a graph opened by names, where the link of users to a class is held once their files are read."""

    def __init__(self, links: LinksInTo, users: dict[str, SimpleNamespace]) -> None:
        super().__init__()
        self._links, self._users = links, users

    def open_files(self, files: list[str]) -> None:
        super().open_files(files)
        self._links._edges += [SimpleNamespace(parent=self._users[file], child=self._links._linked, display="reference") for file in files if file in self._users]


# Worked out for session guided-guidance-builder on 2026-12-15, the areas impacted held nothing, though code called the
# class: a graph opened by names holds no link of a file it has not read (card 300fb6bcbc31).
with description("the areas worked out for a class whose users the graph has not read yet") as self:
    with before.each:
        order, total, checkout = (node_of(name, path, kind, type) for name, path, kind, type in (
            ("Order", "shop/order", "Class", "OoadClass"), ("total", "shop/order/total", "Property", "Property"), ("Checkout", "shop/checkout", "Class", "OoadClass")))
        held = HeldNodes(order, total, checkout)
        held.edge_index = LinksInTo(order, properties=(total,))
        session = session_on(UsersReadLater(held.edge_index, {"shop/checkout.py": checkout}), clean_engineering=held)
        practice = session.graph.practices.opened["clean_engineering"]
        practice.reading.files_unread_naming = lambda node: ["shop/checkout.py"] if node is order else None
        for node in held.nodes():
            node.practice = practice
        self.impacted, self.depended_on = GraphNodePaths(session).reach({"clean_engineering": ["shop/order"]})

    with it("should impact the class whose file names it"):
        expect(self.impacted).to(equal({"clean_engineering": ["shop/checkout"]}))

    with it("should depend on none of its own properties"):
        expect(self.depended_on).to(equal({}))


class ReadFiles(HeldNodes):
    """Fake: the nodes of one practice of a graph that names its files from the project's top, each with its parent in
    the tree and the files that name it: the one it is read from, and those it is written or headed in."""

    def __init__(self, project: Path, *nodes: SimpleNamespace) -> None:
        super().__init__(*nodes)
        self.source_root_path = project
        # A property and a parameter hang from their class and operation by an edge of their own, which is no direct one.
        self.edge_index = SimpleNamespace(direct_parent=lambda node: None if node.type in ("Property", "Parameter") else node.parent, belongs_to=lambda node: node.parent)

    def naming_lines_where(self, wanted) -> list[SimpleNamespace]:
        return [node for node in self._nodes if any(map(wanted, [node.source.file, *node.written_in, *node.headed_in]))]


def read_node(name: str, path: str, type_label: str, at: tuple[str, int], parent: SimpleNamespace | None = None, written_in=(), headed_in=(), type: str = "") -> SimpleNamespace:
    """A node of the faked graph read from the line at names of its file, or from a folder."""
    node = node_of(name, path, type_label, type)
    node.source = SimpleNamespace(file=at[0], start_line=at[1])
    node.parent, node.written_in, node.headed_in = parent, written_in, headed_in
    return node


# The files of the faked project, each practice reading its own: a package of code with a spec and a card, two packages in
# a folder that is none, a story map with a story headed in a scenarios file, and notes no practice reads.
_PROJECT_FILES = (
    "shop/__init__.py", "shop/orders.py", "shop/cart_spec.py", "shop/.context/shop-model.md", "src/loose.py", "src/a/one.py", "src/b/two.py",
    ".context/story-map.md", "story_tests/fill_cart_story.test.md", "docs/notes.md",
)
_READ_BY = {"stories": (".md",), "clean_engineering": (".py", "-model.md"), "bdd": ("_spec.py",)}
_SCENARIOS = "story_tests/fill_cart_story.test.md"


with description("the nodes a file or folder a person adds to an area is read into") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="file-nodes-")).resolve()
        for file in _PROJECT_FILES:
            (self.folder / file).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / file).write_text("", encoding="utf-8")

    with before.each:
        shop = read_node("shop", "shop", "Package", ("shop", 1))
        order = read_node("Order", "shop/order", "Class", ("shop/orders.py", 1), shop, written_in=("shop/.context/shop-model.md",))
        refund = read_node("Refund", "shop/refund", "Class", ("shop/orders.py", 9), shop)
        pay = read_node("pay", "shop/order/pay", "Operation", ("shop/orders.py", 2), order)
        sell_books = read_node("Sell Books", "sell-books", "Epic", (".context/story-map.md", 1))
        fill_cart = read_node("Fill Cart", FILL_CART, "Sub-epic", (".context/story-map.md", 3), sell_books, headed_in=(_SCENARIOS,))
        add_book = read_node("Add Book", ADD_BOOK, "Story", (".context/story-map.md", 5), fill_cart, headed_in=(_SCENARIOS,))
        save_cart = read_node("Save Cart", f"{FILL_CART}/save-cart", "Story", (".context/story-map.md", 7), fill_cart, headed_in=(_SCENARIOS,))
        one_book = read_node("Add one book", f"{ADD_BOOK}/add-one-book", "Scenario", (_SCENARIOS, 9), add_book)
        held = {
            "stories": ReadFiles(
                self.folder, sell_books, fill_cart, add_book, save_cart, one_book,
                read_node("given a cart", f"{ADD_BOOK}/add-one-book/step-1", "Given", (_SCENARIOS, 11), one_book),
                read_node("notes.md", "notes-md", "File", ("docs/notes.md", 1)),
            ),
            # The operation and the second class are held first, as a graph may hold them. The parameter's path is its
            # name alone, here the package's path.
            "clean_engineering": ReadFiles(
                self.folder, pay, refund, order, shop,
                read_node("total", "shop/order/total", "Property", ("shop/orders.py", 5), order),
                read_node("shop", "shop", "Parameter", ("shop/orders.py", 2), pay),
                read_node("a", "a", "Package", ("src/a", 1)), read_node("b", "b", "Package", ("src/b", 1)),
                read_node("Loose", "src/loose", "Class", ("src/loose.py", 1)),
            ),
            "bdd": ReadFiles(self.folder, read_node("cart_spec", "cart-spec", "Spec", ("shop/cart_spec.py", 1))),
        }
        self.opened_files: list[str] = []
        session = session_on(**held)
        for key, practice in session.graph.practices.opened.items():
            practice.reading.may_read = lambda files, suffixes=_READ_BY[key]: any(str(file).endswith(suffixes) for file in files)
            practice.reading.headings_of = lambda node: [SimpleNamespace(file=file) for file in node.headed_in]
            for node in held[key].nodes():
                node.practice = practice
        session.graph.reads.open_files = lambda files: self.opened_files.extend(file.relative_to(self.folder).as_posix() for file in files)
        session.session_files = SimpleNamespace(files_at=lambda path: [path] if path.is_file() else sorted(file for file in path.rglob("*") if file.is_file()))
        self.node_paths = GraphNodePaths(session)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    def read_from(self, path: str) -> list[str]:
        return [node.path for node in self.node_paths.read_from(self.folder / path)]

    with it("should name each with its practice, path and kind, for a person to read"):
        expect(self.node_paths.read_from(self.folder / "shop/orders.py")[0]).to(equal(AreaNode("clean_engineering", "shop/order", "Order", "Class")))

    # Adding session_filter.py to an area on 2026-12-15 answered its 8 classes and 31 of their properties and parameters.
    with it("should be each class of a code file, in the file's order, and not the operations, properties and parameters under them"):
        expect(self.read_from("shop/orders.py")).to(equal(["shop/order", "shop/refund"]))

    with it("should be the epic of a story map, and no story under it"):
        expect(self.read_from(".context/story-map.md")).to(equal(["sell-books"]))

    with it("should be a scenarios file's scenarios and each story it heads with none yet, and not the story or sub-epic above a scenario"):
        expect(self.read_from(_SCENARIOS)).to(equal([f"{FILL_CART}/save-cart", f"{ADD_BOOK}/add-one-book"]))

    with it("should be the class a model document has a card of, which the code declares"):
        expect(self.read_from("shop/.context/shop-model.md")).to(equal(["shop/order"]))

    with it("should be none of a file the graph holds only as a file, such as plain notes"):
        expect(self.read_from("docs/notes.md")).to(equal([]))

    with it("should read the file before answering, since a graph opened by names may not have read it"):
        self.read_from("shop/orders.py")
        expect(self.opened_files).to(equal(["shop/orders.py"]))

    # Card a0340078e944: the File Explorer, following the Knowledge Graph, was handed the path 'toggle-formats' for the
    # story Toggle Formats, with no epic or sub-epic, while the read of every file had read its file and not yet placed
    # it under them.
    with it("should read the nodes' paths while it holds the graph's reads, so a read under way on another thread never shows a node it has not placed yet"):
        reads, stories = self.node_paths._session.graph.reads, self.node_paths._session.graph.practices.opened["stories"].reading.in_graph
        held_when_read: list[bool] = []
        naming = stories.naming_lines_where
        stories.naming_lines_where = lambda wanted: held_when_read.append(reads.is_taken) or naming(wanted)
        self.read_from(_SCENARIOS)
        expect(set(held_when_read)).to(equal({True}))

    with context("for a folder that is a package"):
        with it("should be the package with nothing under it, then what another practice reads from its files"):
            expect(self.read_from("shop")).to(equal(["shop", "cart-spec"]))

        with it("should read only the files the package does not already stand for"):
            self.read_from("shop")
            expect(self.opened_files).not_to(contain("shop/orders.py"))

    with context("for a folder that is no package and holds two"):
        with it("should be both packages and the class of the file beside them"):
            expect(self.read_from("src")).to(equal(["a", "b", "src/loose"]))


class CountedNodes(ReadFiles):
    """Fake: nodes that note each path they are asked for, so an example sees whether an answer was worked out again."""

    def __init__(self, project: Path, *nodes: SimpleNamespace) -> None:
        super().__init__(project, *nodes)
        self.source_root = project
        self.edge_index.direct_children = lambda node: []
        self.asked: list[str] = []

    def nodes_at_path(self, path: str) -> list[SimpleNamespace]:
        self.asked.append(path)
        return super().nodes_at_path(path)


# Card 0bcd3fe6578c: gathering the files of the 499 paths in one session's areas took seconds of every list.
with description("the files a session's areas are written in") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="area-files-")).resolve()
        for file in ("orders.py", "refunds.py"):
            (self.folder / file).write_text("", encoding="utf-8")

    with before.each:
        self.code = CountedNodes(
            self.folder,
            read_node("Order", "shop/order", "Class", ("orders.py", 1)),
            read_node("Refund", "shop/refund", "Class", ("refunds.py", 1)),
        )
        self.session = session_on(clean_engineering=self.code)
        practice = self.session.graph.practices.opened["clean_engineering"]
        practice.reading.headings_of = practice.reading.files_behind = lambda node: []
        for node in self.code.nodes():
            node.practice = practice
            node.written_files = {self.folder / node.source.file}
        self.session.graph.build = SimpleNamespace(revision=1)
        self.session.graph.reads.opened_by_names = False
        self.session.graph.reads.has_read = lambda file: True
        self.listed = [self.folder / "orders.py"]
        self.session.session_files = SimpleNamespace(files_at=lambda root: list(self.listed), stamps_at=lambda root: {}, whole_paths_at=lambda root: {})
        self.session.checkout = SimpleNamespace(root=self.folder)
        self.session.repo = SimpleNamespace(path_from_top=lambda path: path.relative_to(self.folder).as_posix())
        self.node_paths = GraphNodePaths(self.session)
        self.first = self.files_of("shop/order")
        self.code.asked.clear()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    def files_of(self, *paths: str) -> list[str]:
        return self.node_paths.files_of({"clean_engineering": list(paths)}).within("")

    with it("should be the file of a class the areas hold"):
        expect(self.first).to(equal(["orders.py"]))

    with context("asked for again with nothing changed"):
        with it("should be the same, without gathering them again"):
            expect((self.files_of("shop/order"), self.code.asked)).to(equal((["orders.py"], [])))

    with context("asked for once the areas hold another class"):
        with it("should hold its file too"):
            expect(self.files_of("shop/order", "shop/refund")).to(equal(["orders.py", "refunds.py"]))

    with context("asked for once the graph holds the class in another file"):
        with it("should be that file"):
            self.code.nodes()[0].written_files = {self.folder / "refunds.py"}
            self.session.graph.build.revision = 2
            expect(self.files_of("shop/order")).to(equal(["refunds.py"]))

    with context("asked for once the practice is switched off"):
        with it("should be none"):
            del self.session.graph.practices.opened["clean_engineering"]
            expect(self.files_of("shop/order")).to(equal([]))

    with context("asked for once a file is added on the disk"):
        with it("should be gathered again"):
            self.listed.append(self.folder / "refunds.py")
            self.files_of("shop/order")
            expect(self.code.asked).to(equal(["shop/order"]))
