"""A graph opened from the graph saved for its folder, as the cdd server opens a session's graph when it starts: each
node made once, straight from its record as the file is read, and each edge between the two nodes it joins, so the
read never holds the whole file's records beside the graph. Opened from the file read whole, main's graph of 247 MB
peaked at 1.3 GB of private bytes before its records were let go (card b9425cd866d9)."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.edge import Edge, EdgeType
from harness.graph.graph import Graph
from harness.graph.graph_manifest import GraphManifest
from harness.graph.graph_rules_collection import GraphRule
from harness.graph.graph_sources import GraphSources
from harness.graph.rules_code import RULES_OF_PRACTICES
from harness.graph.rules_not_run import RULES_MADE_BY_FACT
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph, SavedNode, SavedPractice
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
from harness.graph.violation import Violation
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY = "stories:Story:.:Fill Cart"
_SCENARIO = "stories:Scenario:.:Fill Cart:Add one book"
_CART = "clean_engineering:OoadClass:src/shop.py:Cart"
_ORDER = "clean_engineering:OoadClass:src/shop.py:Order"
_TOTAL = "clean_engineering:Operation:src/shop.py:total:Cart"
_SHARED_FILE = "tests/fill-cart/fill_cart.story.shared.ts"
_SHARED = f"stories:StoryShared:{_SHARED_FILE}"
_HAS = EdgeType("has", 2, "direct")
_REALIZED = EdgeType("realizedBy", 12, "relationship")
_OWNS = EdgeType("owns", 2, "direct")


def _node(node_id: str, node_type: str, practice: str, facts: dict | None = None) -> SavedNode:
    return SavedNode({"node_id": node_id, "name": node_id.rpartition(":")[2], "type": node_type, "practice": practice, "file": "src/shop.py", "line": 3, "end_line": 9, "stage": "", "facts": facts or {}})


def _saved(folder: Path) -> SavedGraph:
    """Stories, then Clean Engineering, as a saved graph keeps them: a story realized by two classes of the practice
    after it and a scenario of its own between them, and a class owning an operation with a violation on it."""
    stories = SavedPractice.from_fields("stories", str(folder), {}, [_node(_STORY, "Story", "stories", {"description_text": "Fill a cart."}), _node(_SCENARIO, "Scenario", "stories")], [
        Edge(_HAS, _STORY, _SCENARIO),
        Edge(_REALIZED, _STORY, _CART, {"named_on": ["4"]}),
        Edge(_REALIZED, _STORY, _SCENARIO),
        Edge(_REALIZED, _STORY, _ORDER),
    ], [])
    hit = Violation.from_data({"rule": "hide-inner-details", "practice": "clean_engineering", "node_id": _CART, "subject": "Cart", "location": "src/shop.py", "line": 3, "end_line": 9, "message": "Cart shows its insides.", "severity": "error", "scope": "paths", "source": []})
    engineering = SavedPractice.from_fields("clean_engineering", str(folder), {}, [_node(_CART, "OoadClass", "clean_engineering", {"owner": "shop"}), _node(_ORDER, "OoadClass", "clean_engineering", {"owner": "shop"}), _node(_TOTAL, "Operation", "clean_engineering")], [Edge(_OWNS, _CART, _TOTAL)], [hit])
    return SavedGraph([], {"stories": stories, "clean_engineering": engineering})


def _saved_with_overlay(folder: Path) -> SavedGraph:
    """Stories saved with LERN's overlay: a story test's shared steps holding a violation of a rule LERN adds."""
    shared = SavedNode({"node_id": _SHARED, "name": "fill_cart.story.shared.ts", "type": "StoryShared", "practice": "stories", "file": _SHARED_FILE, "line": 1, "end_line": 40, "stage": "", "facts": {}})
    hit = Violation.from_data({"rule": "outline-entries-loop-over-examples", "practice": "stories", "node_id": _SHARED, "subject": "fill_cart.story.shared.ts", "location": _SHARED_FILE, "line": 12, "end_line": 12, "message": "entry 'one book' is written by hand.", "severity": "error", "scope": "paths", "source": []})
    return SavedGraph(["lern_domain_driven"], {"stories": SavedPractice.from_fields("stories", str(folder), {}, [shared], [], [hit])})


def _opened(folder: Path) -> tuple[Graph, int, int]:
    """A graph opened on folder from the graph saved there, with how many saved nodes and how many edges between ids
    were made of the file's records as it was read."""
    graph, nodes_made, edges_made, _ = _opened_counting(folder)
    return graph, nodes_made, edges_made


def _opened_counting(folder: Path) -> tuple[Graph, int, int, int]:
    """A graph opened on folder as ``_opened`` opens it, with how many rule objects the opening made as well."""
    nodes_made, edges_made, rules_made = [], [], []
    node_made, edge_made, rule_made = SavedNode.__init__, Edge.from_record.__func__, GraphRule.__init__

    def node_counted(node: SavedNode, record: dict) -> None:
        nodes_made.append(record)
        node_made(node, record)

    def edge_counted(cls: type, record: dict) -> Edge:
        edges_made.append(record)
        return edge_made(cls, record)

    def rule_counted(rule: GraphRule, *made: object) -> None:
        rules_made.append(made)
        rule_made(rule, *made)

    graph = _graph_of(folder)
    with patch.object(SavedNode, "__init__", node_counted), patch.object(Edge, "from_record", classmethod(edge_counted)), patch.object(GraphRule, "__init__", rule_counted):
        graph.load_json(folder)
    return graph, len(nodes_made), len(edges_made), len(rules_made)


def _graph_of(folder: Path, overlays: tuple[str, ...] = ()) -> Graph:
    """A graph of the practices a saved graph of this spec keeps, Stories alone with overlays, kept in folder, opened on
    nothing yet."""
    keys = ("stories",) if overlays else ("stories", "clean_engineering")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in keys])
    graph.kept_in = folder
    graph.overlays = list(overlays)
    return graph


def _written(saved: SavedGraph, folder: Path, overlays: tuple[str, ...] = ()) -> None:
    """Write saved at folder's graph file with the manifest a graph of its practices and overlays opened on folder
    makes, and the rules it was checked by those of now, so opening the graph the one way (``load_json``) holds it with
    the violations it keeps."""
    graph = _graph_of(folder, overlays)
    graph.reads.open(folder)
    # A save names each overlay as the graph holds it, by its folder.
    saved.overlays = list(graph.overlays)
    for key, practice in saved.practices.items():
        practice.root_facts[RULES_MADE_BY_FACT] = RULES_OF_PRACTICES.with_choices_of(folder, key, frozenset(graph.practices.opened))
    saved.with_manifest(GraphManifest.made(folder, GraphSources(graph).key, [])).written_at(folder / GRAPH_FILE_NAME)


def _children(graph: Graph, node_id: str, kind: str) -> list[str]:
    parent = graph.node(node_id)
    return [edge.child.node_id for edge in graph.edges.from_parent(kind, parent)]


with description("a graph opened from the graph saved for its folder"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        self.file = self.folder / GRAPH_FILE_NAME

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that keeps two practices, the first linked to nodes of the second"):
        with before.all:
            _written(_saved(self.folder), self.folder)
            self.graph, self.nodes_made, self.edges_made = _opened(self.folder)

        with it("should hold every node the file keeps"):
            expect(sorted(node.node_id for node in [*self.graph.practices.named("stories").reading.in_graph.nodes(), *self.graph.practices.named("clean_engineering").reading.in_graph.nodes()])).to(equal(sorted([_STORY, _SCENARIO, _CART, _ORDER, _TOTAL])))

        with it("should hold each node's facts as the file keeps them"):
            expect(self.graph.node(_STORY).data).to(equal({"description_text": "Fill a cart."}))

        with it("should hold an edge from the first practice to a node of the second, with its facts"):
            edge = self.graph.edges.from_parent("realizedBy", self.graph.node(_STORY))[0]
            expect((edge.child.node_id, edge.facts)).to(equal((_CART, {"named_on": ["4"]})))

        with it("should keep a node's edges of one kind in the order the file keeps them, those reaching the second practice among them"):
            expect(_children(self.graph, _STORY, "realizedBy")).to(equal([_CART, _SCENARIO, _ORDER]))

        with it("should hold the edges within the second practice"):
            expect(_children(self.graph, _CART, "owns")).to(equal([_TOTAL]))

        with it("should hold the violations the file keeps on each node"):
            expect([violation.message for violation in self.graph.node(_CART).violations]).to(equal(["Cart shows its insides."]))

        with it("should hold one copy of the file two nodes are read from"):
            cart, order = self.graph.node(_CART), self.graph.node(_ORDER)
            expect(cart.source.file is order.source.file).to(be_true)

        with it("should hold one copy of a fact two nodes keep, its name and its value"):
            (cart_name, cart_value), (order_name, order_value) = (next(iter(self.graph.node(node_id).data.items())) for node_id in (_CART, _ORDER))
            expect((cart_name is order_name, cart_value is order_value)).to(equal((True, True)))

        with it("should make on a node holding a violation the rule of that violation alone, not every rule its type carries"):
            _, _, _, rules_made = _opened_counting(self.folder)
            expect(rules_made).to(equal(1))

        with it("should still give a node holding a violation every rule its type carries once they are asked for"):
            expect(len(self.graph.node(_CART).rules.graph_rules) > 1).to(be_true)

        with it("should make each node straight from its record, never a saved node beside it"):
            expect(self.nodes_made).to(equal(0))

        with it("should make each edge between the nodes it joins, never an edge between their ids beside it"):
            expect(self.edges_made).to(equal(0))

    # Card bdf717056bba: the whole saved graph, 137,000 nodes and 517,000 edges on this repository, was restored before
    # any call was answered, so a story map shown after a restart waited 13 s for every practice. Each practice is now
    # restored on the thread of the call that first names it.
    with context("that keeps two practices, opened for a call that shows the first alone"):
        with before.all:
            _written(_saved(self.folder), self.folder)
            self.graph = _graph_of(self.folder)
            self.graph.reads.open_names(self.folder)
            self.graph.reads.current(["stories"], None, linked=False)
            self.stories_alone = self.graph.node(_STORY), self.graph.node(_CART), sorted(self.graph.practices.opened)

        with it("should hold the nodes of the practice the call names"):
            expect(self.stories_alone[0].node_id).to(equal(_STORY))

        with it("should not restore the practice no call named yet"):
            expect((self.stories_alone[1], self.stories_alone[2])).to(equal((None, ["stories"])))

        with it("should hold the edges within the first practice at once"):
            expect(_children(self.graph, _STORY, "has")).to(equal([_SCENARIO]))

        with context("then for a call that names the second"):
            with before.all:
                self.graph.reads.current(["clean_engineering"], None, linked=False)

            with it("should hold the edges from the first practice to the second, with their facts, each waiting until the second was restored"):
                edges = self.graph.edges.from_parent("realizedBy", self.graph.node(_STORY))
                expect(sorted((edge.child.node_id, edge.facts or {}) for edge in edges)).to(equal(sorted([(_CART, {"named_on": ["4"]}), (_SCENARIO, {}), (_ORDER, {})])))

            with it("should hold the violations the second practice keeps"):
                expect([violation.message for violation in self.graph.node(_CART).violations]).to(equal(["Cart shows its insides."]))

    with context("that keeps two practices, saved again while only the first is restored"):
        with before.all:
            _written(_saved(self.folder), self.folder)
            graph = _graph_of(self.folder)
            graph.reads.open_names(self.folder)
            graph.reads.current(["stories"], None, linked=False)
            graph.save_json()
            self.reopened, _, _ = _opened(self.folder)

        with it("should keep the practice not restored as it was saved"):
            expect(sorted(node.node_id for node in self.reopened.practices.named("clean_engineering").reading.in_graph.nodes())).to(equal(sorted([_CART, _ORDER, _TOTAL])))

        with it("should keep the edges of the restored practice that wait for the other"):
            expect(sorted(_children(self.reopened, _STORY, "realizedBy"))).to(equal(sorted([_CART, _SCENARIO, _ORDER])))

    with context("that keeps two practices, the second asked for by its key before any call names it"):
        with before.all:
            _written(_saved(self.folder), self.folder)
            self.graph = _graph_of(self.folder)
            self.graph.reads.open_names(self.folder)

        with it("should restore it as it is asked for, never answer it empty"):
            expect(sorted(node.node_id for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes())).to(equal(sorted([_CART, _ORDER, _TOTAL])))

    # The overlays a saved graph names are applied before its records are taken, as a load applies them before it
    # reads: a violation of a rule only an overlay adds was dropped when the node holding it carried none of the
    # overlay's rules yet (card 7c0f6f8571de).
    with context("that was saved with a pattern overlay, holding a violation of a rule only the overlay adds"):
        with before.each:
            _written(_saved_with_overlay(self.folder), self.folder, ("lern_domain_driven",))
            self.graph = _graph_of(self.folder, ("lern_domain_driven",))
            self.graph.load_json(self.folder)

        with it("should apply the overlay it was saved with"):
            expect([Path(overlay).name for overlay in self.graph.overlays]).to(equal(["lern_domain_driven"]))

        with it("should hold the violation of the overlay's rule on its node"):
            expect([violation.rule for violation in self.graph.node(_SHARED).violations]).to(equal(["outline-entries-loop-over-examples"]))

    with context("that ends inside a record"):
        with before.each:
            _written(_saved(self.folder), self.folder)
            self.file.write_text(self.file.read_text(encoding="utf-8")[:-200], encoding="utf-8")
            self.graph, _, _ = _opened(self.folder)

        with it("should hold no node of the file"):
            expect(self.graph.node(_STORY)).to(equal(None))

    # A save the graph cannot use is never dropped without a word (card 7ea70c23e3e6): the reason is the load's answer,
    # which a session writes in its log, and the progress the call hears.
    with context("whose saved file will not parse"):
        with before.all:
            self.file.write_text("{ the graph, cut off", encoding="utf-8")
            self.heard = []
            self.graph = _graph_of(self.folder)
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(), reporter=self.heard.append)):
                self.rebuilt = self.graph.load_json(self.folder)

        with it("should answer that the saved graph cannot be read, naming the file"):
            expect(self.rebuilt.reason).to(contain(f"the saved graph {self.file} cannot be read"))

        with it("should tell the call it opens the graph again, and why"):
            expect(self.heard).to(contain(self.rebuilt.progress))

        # The file holds a graph the graph opened cannot use, so it is behind the graph: the put-off save writes the
        # graph opened by names over it, and the next open holds that, instead of dropping the same save at every restart
        # until some view opened a file (graph_restart_heavy_spec, a session laying overlays on a save made with none).
        with context("once its put-off save is made"):
            with before.all:
                UNSAVED_GRAPHS.save_all()
                self.reopened = _graph_of(self.folder).load_json(self.folder)

            with it("should hold the graph saved the next time it opens, saying no reason"):
                expect(self.reopened).to(equal(None))

    with context("with no graph saved"):
        with before.all:
            self.file.unlink(missing_ok=True)
            self.rebuilt = _graph_of(self.folder).load_json(self.folder)

        # A first open drops no save, so it has nothing to tell.
        with it("should answer no reason"):
            expect(self.rebuilt).to(equal(None))
