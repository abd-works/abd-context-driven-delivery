"""The session's filter of its checkout's one graph (CDR 0007 of harness/graph): three areas, each the node paths of a
practice the work touches, kept in its session.json and edited as the work goes on. The graph itself is faked at the
one class the filter asks whether a path is a node's (*GraphNodePaths*), since a unit example reads no graph; the real
graph answers it in session_filter_heavy_spec.py."""
import json
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a published session tool makes its session with
from harness.agent_tools.agent_tools import ToolsetReference
from harness.guidance.practice_catalogue import UnknownPractice
from space.session import Session, Sessions
from space.session.session_filter import AREAS, AreaNode, GraphNodePaths, MisshapenFilterError, NotANodePathError, UnknownAreaError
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


class HeldNodes:
    """Fake: the nodes one practice of a session's graph holds, asked for all of them or for those at a path."""

    def __init__(self, *nodes: SimpleNamespace) -> None:
        self._nodes = list(nodes)

    def nodes(self) -> list[SimpleNamespace]:
        return list(self._nodes)

    def nodes_at_path(self, path: str) -> list[SimpleNamespace]:
        return [node for node in self._nodes if node.path == path and node.type != "File"]


def node_of(name: str, path: str, type_label: str, type: str = "") -> SimpleNamespace:
    return SimpleNamespace(name=name, path=path, type_label=type_label, type=type or type_label, is_group=False)


class NamesFirstReads:
    """Fake: the reads of a graph opened by names, which holds a node under a story or a module only once its path is
    opened (``GraphReads.open_path``), noting each path opened."""

    def __init__(self, not_read_yet: dict[str, list[SimpleNamespace]] | None = None) -> None:
        self._not_read_yet = not_read_yet or {}
        self.held: dict[str, HeldNodes] = {}
        self.opened: list[tuple[str, str]] = []

    def open_path(self, practice_key: str, read_path: str) -> None:
        self.opened.append((practice_key, read_path))
        held = self.held[practice_key]
        held._nodes += [node for node in self._not_read_yet.pop(practice_key, []) if read_path.startswith(node.path) or node.path.startswith(read_path)]


def session_on(reads: NamesFirstReads | None = None, **nodes_by_practice: HeldNodes) -> SimpleNamespace:
    """Fake: a session whose graph holds these practices' nodes, read by reads."""
    reads = reads or NamesFirstReads()
    reads.held = nodes_by_practice
    opened = {key: SimpleNamespace(key=key, reading=SimpleNamespace(in_graph=held)) for key, held in nodes_by_practice.items()}
    return SimpleNamespace(graph=SimpleNamespace(practices=SimpleNamespace(opened=opened, named=lambda key: opened[key]), reads=reads))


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
    """Fake: the edge index of a graph where each of linking links to one node, and the tree holds no node under another."""

    def __init__(self, linked: SimpleNamespace, *linking: SimpleNamespace) -> None:
        self._linked = linked
        self._edges = [SimpleNamespace(parent=node, child=linked, display="reference") for node in linking]

    def reaching(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return self._edges if node is self._linked else []

    def leaving(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return []

    def direct_parent(self, node: SimpleNamespace) -> None:
        return None

    def direct_children(self, node: SimpleNamespace) -> list[SimpleNamespace]:
        return []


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
