"""A graph saved to its folder's .context and read back holds the same nodes, edges, and violations, each by name."""

import json
import shutil
from pathlib import Path

from expects import be_a, be_none, contain, equal, expect, raise_error
from unittest.mock import patch

from mamba import after, before, context, description, it

from harness.graph.graph import Graph, Node, NodeTree
from harness.graph.spec_support import GraphsMade
from harness.installation.data_class import data_of
from harness.installation.json_file import JsonFileBusy
from harness.process.lock_file import LockFile
from harness.graph.graph_manifest import GraphKey, GraphManifest, GraphManifestUnreadable
from harness.graph.edge import Edge, EdgeType
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, NodeIdentity, PracticeChanges, SavedGraph, SavedGraphFile, SavedGraphOutdated, SavedGraphUnusable, SavedPractice
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
import harness.graph.saved_graph as saved_graph_module
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.graph.pattern_overlays import PatternOverlays
from harness.graph.render_stamps import RenderedBy, RenderStamp, SavedStamps
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
# A till handed the cart it charges: its dependency on the cart is an edge that keeps how the till reaches it.
_TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"


def _nodes(graph: Graph) -> list[tuple]:
    practice = graph.practices.named("clean_engineering")
    found = practice.reading.in_graph.nodes()
    return sorted((node.node_id, node.name, node.type, node.source.file, node.source.start_line, node.source.end_line, node.stage) for node in found)


def _edges(graph: Graph) -> list[tuple]:
    practice = graph.practices.named("clean_engineering")
    return sorted((edge.parent.node_id, edge.child.node_id, edge.kind, edge.type.order, edge.display) for edge in practice.reading.in_graph.edge_index.of())


def _parents(graph: Graph) -> list[tuple]:
    """Each node of Clean Engineering with the node its explorer tree places it under, and the nodes under it."""
    practice = graph.practices.named("clean_engineering")
    found = practice.reading.in_graph.nodes()
    return sorted((node.node_id, node.parent.node_id if node.parent else "", tuple(child.node_id for child in node.children)) for node in found)


def _dependency_facts(graph: Graph) -> dict:
    """The facts the till's dependency on the cart keeps."""
    practice = graph.practices.named("clean_engineering")
    return next((edge.facts for edge in practice.reading.in_graph.edge_index.of("dependsOn") if edge.parent.name == "Till" and edge.child.name == "Cart"), {})


def _cart_lines(graph: Graph) -> tuple:
    """The first and last line the Cart class is held at in its file."""
    cart = next(node for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass") if node.name == "Cart")
    return cart.source.start_line, cart.source.end_line


def _violations(graph: Graph) -> list[tuple]:
    practice = graph.practices.named("clean_engineering")
    found = [violation for node in practice.reading.in_graph.nodes() for violation in node.rules.violations]
    return sorted((violation.rule, violation.node_id, violation.subject, violation.location, violation.line, violation.message) for violation in found)



class _TakesNothing:
    """What takes a saved graph's records a record at a time, taking no practice, so each record is read past."""

    def overlays(self, overlays):
        pass

    def practice(self, key, source_root, root_facts):
        return False

    def node(self, record):
        pass

    def edge(self, record):
        pass

    def violation(self, record):
        pass

with description("a saved graph"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        (self.root / "src" / "till.ts").write_text(_TILL, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        self.text = SavedGraph.from_graph(self.graph).text
        self.restored = Graph()
        self.restored.practices.restore(SavedGraph.from_text(self.text))

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is read back"):
        with it("should hold the same nodes at the same lines and stages"):
            expect(_nodes(self.restored)).to(equal(_nodes(self.graph)))

        with it("should hold the same edges"):
            expect(_edges(self.restored)).to(equal(_edges(self.graph)))

        with it("should hold the same facts on each edge"):
            expect(_dependency_facts(self.restored)).to(equal({"reached": ["handed in as a parameter"], "through": ["charge"], "named_on": ["1", "4"]}))

        with it("should hold the same violations at the same places"):
            expect(_violations(self.restored)).to(equal(_violations(self.graph)))

        with it("should keep the facts about the practice as a whole on its root"):
            expect(self.restored.practices.named("clean_engineering").reading.in_graph.root.data).to(
                equal(self.graph.practices.named("clean_engineering").reading.in_graph.root.facts)
            )

    # Card e48b9d7f40ab: a node saved at line 0, a node no line of its file writes, was read back at line 1, so an edit
    # of it was written over the first line of its file.
    with context("that holds a node at no line of its file, read back"):
        with before.all:
            held = Graph()
            held.practices.restore(SavedGraph.from_text(self.text))
            cart = next(node for node in held.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass") if node.name == "Cart")
            cart.source.start_line = cart.source.end_line = 0
            saved = SavedGraph.from_graph(held)
            self.from_text = Graph()
            self.from_text.practices.restore(SavedGraph.from_text(saved.text))
            self.from_file = Graph()
            self.from_file.practices.hold_file(saved.written_at(self.root / "graph-at-no-line.json"))

        with it("should hold the node at no line, read from the saved text"):
            expect(_cart_lines(self.from_text)).to(equal((0, 0)))

        with it("should hold the node at no line, read from the saved file a record at a time"):
            expect(_cart_lines(self.from_file)).to(equal((0, 0)))

    # A cdd server restarted holds its graph from the file before it answers the first show, which reads no explorer
    # tree: each practice's tree is placed the first time a node's place in it is read, not while the file is held.
    with context("that is read back and not yet asked where any node sits in its explorer tree"):
        with before.all:
            self.placed = []
            populate = NodeTree.populate

            def recorded(tree, parent=None):
                self.placed.append(tree)
                populate(tree, parent)

            NodeTree.populate = recorded
            try:
                self.held = Graph()
                self.held.practices.restore(SavedGraph.from_text(self.text))
                self.placed_while_held = list(self.placed)
            finally:
                NodeTree.populate = populate

        with it("should have placed no node in its explorer tree"):
            expect(self.placed_while_held).to(equal([]))

        with it("should place each node under the parent the graph it was saved from places it under, once asked"):
            expect(_parents(self.held)).to(equal(_parents(self.graph)))

    # Card 6f44516a7acf: a read of one node's place placed every practice's tree, so a rule that walked a code node's
    # ancestors paid for placing the Stories and BDD trees too, seconds of a one-file check.
    with context("that holds two practices, read back, when one node's place is read"):
        with before.all:
            both = Graph()
            both.load_files(str(self.root), ["clean_engineering", "ddd"], ["src"])
            self.both = Graph()
            self.both.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(both).text))
            self.placed = []
            populate = NodeTree.populate

            def recorded(tree, parent=None):
                self.placed.append(tree._node.practice.key)
                populate(tree, parent)

            NodeTree.populate = recorded
            try:
                code = next(node for node in self.both.practices.named("clean_engineering").reading.in_graph.nodes() if node.name == "Cart")
                self.parent = code.parent
            finally:
                NodeTree.populate = populate

        with it("should place only the tree of the node's own practice"):
            expect(sorted(set(self.placed))).to(equal(["clean_engineering"]))

        with it("should place the node under its parent there"):
            expect(self.parent is not None).to(equal(True))

    # Card 2f5349326f11: the nodes an after-edit check writes for its files asked every node of the graph whether a node
    # above it is written in them, which placed each practice's tree first: seconds of a one-file check, though no node
    # of a code file is written in any other file.
    with context("read back, when the nodes read from one of its files are saved, no node being written in another file"):
        with before.all:
            self.held = Graph()
            self.held.practices.restore(SavedGraph.from_text(self.text))
            self.placed = []
            populate = NodeTree.populate

            def recorded(tree, parent=None):
                self.placed.append(tree)
                populate(tree, parent)

            NodeTree.populate = recorded
            try:
                self.saved = SavedGraph.from_graph(self.held, ["src/cart.ts"])
            finally:
                NodeTree.populate = populate

        with it("should place no node in its explorer tree"):
            expect(self.placed).to(equal([]))

        with it("should keep the folders of the files it leaves out"):
            expect(self.saved.held_beside).to(equal([".", "src"]))

    with context("read back, when a class is written in a document besides its own file, and the document's nodes are saved"):
        with before.all:
            from harness.graph.location import Location
            self.held = Graph()
            self.held.practices.restore(SavedGraph.from_text(self.text))
            nodes = self.held.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")
            next(node for node in nodes if node.name == "Till").written_at(Location("docs/till.md", 1, 4))
            self.saved = {node.name for practice in SavedGraph.from_graph(self.held, ["docs/till.md"]).practices.values() for node in practice.nodes}

        with it("should keep the class written there"):
            expect(self.saved).to(contain("Till"))

        with it("should leave out a class written in no file saved"):
            expect(self.saved).not_to(contain("Cart"))

    # Card 2f5349326f11: a one-file check saves the nodes of that file, and asking every edge of the graph whether the
    # save keeps it took half a second on this repository.
    with context("read back, when the nodes read from one of its files are saved, its edges asked about"):
        with before.all:
            from harness.graph.saved_graph import SavedFiles

            held = Graph()
            held.practices.restore(SavedGraph.from_text(self.text))
            asked = []
            keeps = SavedFiles.keeps

            def counted(files, edge):
                asked.append(edge)
                return keeps(files, edge)

            SavedFiles.keeps = counted
            try:
                self.saved = SavedGraph.from_graph(held, ["src/cart.ts"])
            finally:
                SavedFiles.keeps = keeps
            self.asked = {(edge.parent.source.file, edge.child.source.file) for edge in asked}
            self.whole = SavedGraph.from_graph(held)

        with it("should ask only about the edges of the nodes read from that file"):
            expect([files for files in self.asked if "src/cart.ts" not in files]).to(equal([]))

        with it("should keep each edge between two nodes of that file"):
            kept = {(edge.parent, edge.child) for edge in self.saved.practices["clean_engineering"].edges}
            whole = self.whole.practices["clean_engineering"]
            cart = {node.node_id for node in whole.nodes if node.is_in(["src/cart.ts"])}
            expect(kept).to(equal({(edge.parent, edge.child) for edge in whole.edges if edge.parent in cart and edge.child in cart}))

    # Card 2f5349326f11: an operation read from code names its class, as its owner, by the class that declares it: the
    # check of a refresh saved them with its practice's tree still to place, and placing it took seconds.
    with context("read from its files again, its trees still to place, when the nodes read from one of them are saved"):
        with before.all:
            self.read = Graph()
            self.read.load_files(str(self.root), ["clean_engineering"], ["src"])
            self.read.practices.rebuild_trees()
            self.placed = []
            populate = NodeTree.populate

            def recorded(tree, parent=None):
                self.placed.append(tree)
                populate(tree, parent)

            NodeTree.populate = recorded
            try:
                self.saved = SavedGraph.from_graph(self.read, ["src/cart.ts"])
            finally:
                NodeTree.populate = populate

        with it("should place no node in its explorer tree"):
            expect(self.placed).to(equal([]))

        with it("should name each operation's class as its owner"):
            nodes = self.saved.practices["clean_engineering"].nodes
            expect(sorted({node.facts.get("owner") for node in nodes if node.type == "Operation"})).to(equal(["Cart", "Till"]))

    with context("as its document"):
        with it("should name each node's fields"):
            node = json.loads(self.text)["practices"]["clean_engineering"]["nodes"][0]
            expect(sorted(node)).to(equal(["end_line", "facts", "file", "line", "name", "node_id", "practice", "stage", "type"]))

        with it("should name each edge's fields"):
            edge = json.loads(self.text)["practices"]["clean_engineering"]["edges"][0]
            expect(sorted(edge)).to(equal(["child", "display", "kind", "order", "parent"]))

        with it("should keep each violation as the data a returned node's rule lists"):
            saved = json.loads(self.text)["practices"]["clean_engineering"]["violations"][0]
            returned = data_of(self.graph.return_nodes({"violations": True}))
            hit = next(hit for node in returned for rule in node["rules"] for hit in rule["violations"] if hit["rule"] == saved["rule"])
            expect(saved).to(equal(hit))

        with it("should answer its violations by practice"):
            expect(len(SavedGraph.from_text(self.text).violations(["clean_engineering"]))).to(equal(len(_violations(self.graph))))

    with context("saved with the manifest of what it was made from"):
        with before.all:
            files = [self.root / "src" / "cart.ts", self.root / "src" / "till.ts"]
            self.manifest = GraphManifest.made(self.root, GraphKey(SAVED_SHAPE_VERSION, {"clean_engineering": self.root.as_posix()}, []), files)
            self.saved = SavedGraph.from_graph(self.graph).with_manifest(self.manifest)
            self.file = SavedGraphFile(self.root / "kept", lambda message: None)
            self.file.save(self.saved)

        with it("should keep the manifest beside the practices in its document"):
            expect(json.loads(self.saved.text)["manifest"]).to(equal(self.manifest.record))

        with it("should read back with the same manifest"):
            expect(SavedGraph.from_text(self.saved.text).manifest.record).to(equal(self.manifest.record))

        with it("should read back from its file with the same manifest"):
            expect(self.file.read().manifest.record).to(equal(self.manifest.record))

        with it("should keep the manifest it is saved with over the one an older save kept"):
            newer = GraphManifest.made(self.root, GraphKey(SAVED_SHAPE_VERSION, {"clean_engineering": self.root.as_posix()}, ["lern_domain_driven"]), [])
            self.file.save(SavedGraph.from_graph(self.graph).with_manifest(newer))
            expect(self.file.read().manifest.graph_key.overlays).to(equal(["lern_domain_driven"]))

    # Card 264a2f807953: a kept worker's graph has stamped no drawing, so its save says nothing of the stamps and keeps
    # the record the file holds, never writing an empty one over the cdd server's. Card 24d58cf0409a: the stamps are
    # kept beside the manifest, so a save with no manifest keeps them too, and stamps taken before the saved ones were
    # restored go over the file's.
    with context("saved with the render stamps of a drawing"):
        with before.all:
            self.key = GraphKey(SAVED_SHAPE_VERSION, {"clean_engineering": self.root.as_posix()}, [])
            self.project = (self.root / "stamped").resolve()
            self.drawing = self.project / "ux" / "book-details.drawio"
            self.other = self.project / "ux" / "cart.drawio"
            self.gone = self.project / "ux" / "deleted.drawio"
            self.drawing.parent.mkdir(parents=True, exist_ok=True)
            self.drawing.write_text("<mxfile/>", encoding="utf-8")
            self.other.write_text("<mxfile/>", encoding="utf-8")
            self.stamp = RenderStamp(42, 1_700_000_000_000_000_000, b"\x01" * 16, False, RenderedBy("ux", "mockup"))
            self.newer = RenderStamp(43, 1_700_000_000_000_000_001, b"\x02" * 16, False, RenderedBy("ux", "mockup"))
            self.stamps = SavedStamps(self.project, {self.drawing: self.stamp})

        with before.each:
            self.server = SavedGraphFile(self.project, lambda message: None)
            self.server.save(SavedGraph.from_graph(self.graph).with_manifest(GraphManifest.made(self.root, self.key, [])).with_rendered(self.stamps))

        with it("should keep them beside its manifest in its document"):
            expect(json.loads(self.server.path.read_text(encoding="utf-8"))["rendered"]).to(equal(self.stamps.record))

        with it("should keep the stamps the file holds when a worker's file, which never read it, saves"):
            SavedGraphFile(self.project, lambda message: None).save(SavedGraph.from_graph(self.graph).with_manifest(GraphManifest.made(self.root, self.key, [])))
            expect(self.server.read().rendered).to(equal(self.stamps))

        with it("should keep the stamps the file holds when the file that last wrote it saves again"):
            self.server.save(SavedGraph.from_graph(self.graph).with_manifest(GraphManifest.made(self.root, self.key, [])))
            expect(self.server.read().rendered).to(equal(self.stamps))

        with it("should keep the stamps the file holds when a graph that keeps no manifest saves"):
            self.server.save(SavedGraph.from_graph(self.graph))
            expect(self.server.read().rendered).to(equal(self.stamps))

        with it("should put the stamps a graph took before it restored any over those the file holds"):
            self.server.save(SavedGraph.from_graph(self.graph).with_rendered(SavedStamps(self.project, {self.other: self.newer}, whole=False)))
            expect(self.server.read().rendered.stamps).to(equal({self.drawing: self.stamp, self.other: self.newer}))

        with it("should put them over those the file holds when a file that never read it saves them"):
            SavedGraphFile(self.project, lambda message: None).save(SavedGraph.from_graph(self.graph).with_rendered(SavedStamps(self.project, {self.other: self.newer}, whole=False)))
            expect(self.server.read().rendered.stamps).to(equal({self.drawing: self.stamp, self.other: self.newer}))

        # Card 8ccf373dd0e5: the stamp of a drawing deleted from disk was kept by every save, so the record only grew.
        with it("should drop the stamp of a drawing gone from disk when it saves"):
            self.server.save(SavedGraph.from_graph(self.graph).with_rendered(SavedStamps(self.project, {self.drawing: self.stamp, self.gone: self.stamp})))
            expect(self.server.read().rendered.stamps).to(equal({self.drawing: self.stamp}))

        with it("should write no stamps once a graph that holds every stamp it keeps has none"):
            self.server.save(SavedGraph.from_graph(self.graph).with_rendered(SavedStamps(self.project, {})))
            expect(self.server.read().rendered.stamps).to(equal({}))

        # Card 8ccf373dd0e5: the stamps were read under the project the record names, so a graph.json copied to another
        # checkout restored the old checkout's drawings, which match no file of the checkout reading it.
        with context("copied to another checkout"):
            with before.each:
                self.copy = (self.root / "copied").resolve()
                (self.copy / ".context").mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.server.path, self.copy / ".context" / "graph.json")

            with it("should read its stamps back under the checkout reading it"):
                expect(SavedGraphFile(self.copy, lambda message: None).read().rendered.stamps).to(equal({self.copy / "ux" / "book-details.drawio": self.stamp}))

            with it("should carry its stamps under the checkout reading it when it refuses the copy as made under another key"):
                try:
                    SavedGraphFile(self.copy, lambda message: None).kept_for(GraphKey(SAVED_SHAPE_VERSION, {"clean_engineering": self.copy.as_posix()}, []))
                except SavedGraphUnusable as unusable:
                    self.refused = unusable
                expect(self.refused.rendered.stamps).to(equal({self.copy / "ux" / "book-details.drawio": self.stamp}))

    with context("saved again by the same file, holding every practice it saved before"):
        with before.all:
            self.file = SavedGraphFile(self.root / "again", lambda message: None)
            self.file.save(SavedGraph.from_graph(self.graph))
            with patch.object(SavedGraphFile, "read", autospec=True, side_effect=SavedGraphFile.read) as self.read:
                self.file.save(SavedGraph.from_graph(self.graph))

        with it("should not read the file it writes over"):
            expect(self.read.call_count).to(equal(0))

    with context("saved again after another save added a practice to its file"):
        with before.all:
            self.file = SavedGraphFile(self.root / "shared", lambda message: None)
            saved = SavedGraph.from_graph(self.graph)
            self.file.save(saved)
            other = SavedGraphFile(self.root / "shared", lambda message: None)
            other.save(SavedGraph(saved.overlays, {**saved.practices, "other_practice": saved.practices["clean_engineering"]}))
            self.file.save(SavedGraph.from_graph(self.graph))

        with it("should keep the practice the other save added"):
            expect(sorted(self.file.read().practices)).to(equal(["clean_engineering", "other_practice"]))

    # GitHub #194: two servers' workers, one ending and one starting, built and saved one session's graph.json at once,
    # and the one reading the file held it open past the other's swap, so Windows refused the swap with WinError 5.
    with context("saved while another writer holds its file"):
        with before.all:
            self.file = SavedGraphFile(self.root / "held", lambda message: None)
            self.file.save(SavedGraph.from_graph(self.graph))
            self.before = self.file.path.read_bytes()
            self.other = LockFile(self.file.path.with_name(f"{self.file.path.name}.lock"), 0)
            self.other.claim()
            with patch("harness.installation.json_file._HOLD_SECONDS", 0.01):
                self.save = lambda: self.file.save(SavedGraph(["lern_domain_driven"], SavedGraph.from_graph(self.graph).practices))
                self.refused = _raised(self.save)
                self.read_refused = _raised(self.file.read)
            self.other.release()

        with it("should wait its turn, and refuse once the wait is over"):
            expect(self.refused).to(be_a(JsonFileBusy))

        with it("should leave the file as the other writer left it"):
            expect(self.file.path.read_bytes()).to(equal(self.before))

        with it("should not read it either while the other writer holds it, refusing it as a saved graph the next load builds again"):
            expect(self.read_refused).to(be_a(SavedGraphUnusable))

        with it("should save once the other writer lets go"):
            self.save()
            expect(self.file.read().overlays).to(equal(["lern_domain_driven"]))

    # Card 09397f680bfb: the save of the changes a graph held for the file, made before the read, ran outside the read's
    # refusal of a busy file, so JsonFileBusy escaped the read in place of a saved graph the next load builds again.
    with context("read while the graph saved in it waits to be written, and another writer holds its file"):
        with before.all:
            self.file = SavedGraphFile(self.root / "waiting", lambda message: None)
            self.file.save(SavedGraph.from_graph(self.graph))
            self.waiting = _SaveKeptBusy(self.file.path)
            UNSAVED_GRAPHS.keep(self.file.path, self.waiting)
            self.read_refused = _raised(self.file.read)
            self.waiting = None

        with it("should refuse it as a saved graph the next load builds again"):
            expect(self.read_refused).to(be_a(SavedGraphUnusable))

    # Card 09397f680bfb: a read held the file for the whole parse of up to a hundred megabytes, so every other reader
    # queued behind it, and one that waited past its turn built the whole graph again.
    with context("read while another holder may want its file"):
        with before.all:
            self.file = SavedGraphFile(self.root / "parsed", lambda message: None)
            self.file.save(SavedGraph.from_graph(self.graph))
            self.taken_while_parsing = []
            parse = SavedGraph.from_document
            other = LockFile(self.file.path.with_name(f"{self.file.path.name}.lock"), 0)

            def parsed(document, source=""):
                took = other.try_claim()
                self.taken_while_parsing.append(took)
                if took:
                    other.release()
                return parse(document, source)

            with patch.object(SavedGraph, "from_document", side_effect=parsed):
                self.read = self.file.read()

        with it("should let the other holder take the file while it parses what it read"):
            expect(self.taken_while_parsing).to(equal([True]))

        with it("should read the graph saved"):
            expect(sorted(self.read.practices)).to(equal(["clean_engineering"]))

    with context("saved with no manifest"):
        with it("should read back with none"):
            expect(SavedGraph.from_text(self.text).manifest).to(be_none)

    with context("with a manifest that cannot be read"):
        with before.all:
            self.broken = {**json.loads(self.text), "manifest": {"graph": "not a key"}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.broken, "graph.json")).to(raise_error(GraphManifestUnreadable))

        with it("should refuse its file with the reason, so the next load rebuilds the whole graph and says why"):
            saved = self.root / "broken" / ".context" / "graph.json"
            saved.parent.mkdir(parents=True)
            saved.write_text(json.dumps(self.broken), encoding="utf-8")
            expect(SavedGraphFile(self.root / "broken", lambda message: None).read).to(raise_error(SavedGraphUnusable, contain("the saved graph's manifest cannot be read")))

    # Review of card 24d58cf0409a (card 3eef3c04272b): the refusal of a render stamps record that is not one was proven only
    # on SavedStamps, and a save over such a file wrote over it without a word.
    with context("with a render stamps record that cannot be read"):
        with before.each:
            self.unreadable = self.root / "unreadable"
            saved = self.unreadable / ".context" / "graph.json"
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_text(json.dumps({**json.loads(self.text), "rendered": {"project": self.unreadable.as_posix(), "drawings": {"ux/cart.drawio": {"by": "ab"}}}}), encoding="utf-8")

        with after.each:
            shutil.rmtree(self.unreadable, ignore_errors=True)

        with it("should refuse its file with the reason when read whole"):
            expect(SavedGraphFile(self.unreadable, lambda message: None).read).to(raise_error(SavedGraphUnusable, contain("the saved graph's render stamps cannot be read")))

        with it("should refuse its file with the reason when read a record at a time"):
            expect(lambda: SavedGraphFile(self.unreadable, lambda message: None).restored_into(_TakesNothing())).to(raise_error(SavedGraphUnusable, contain("the saved graph's render stamps cannot be read")))

        with it("should warn, naming the file and why, before a save writes over it"):
            file = SavedGraphFile(self.unreadable, lambda message: None)
            with patch.object(saved_graph_module._LOG, "warning") as warned:
                file.save(SavedGraph.from_graph(self.graph))
            expect(warned.call_args and " ".join(str(each) for each in warned.call_args.args)).to(contain(str(file.path), "the saved graph's render stamps cannot be read"))

    with context("in the shape saved before it kept its manifest"):
        with before.all:
            self.old = {"version": 7, "overlays": [], "practices": {"clean_engineering": {"source_root": ".", "nodes": [], "edges": []}}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.old, "graph.json")).to(raise_error(SavedGraphOutdated))

    with context("in the shape that kept nodes as lists"):
        with before.all:
            self.old = {"overlays": [], "practices": {"clean_engineering": {"source_root": ".", "nodes": [["id", "Cart", "OoadClass"]]}}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.old, "graph.json")).to(raise_error(SavedGraphOutdated))

        with it("should refuse its file with the shape it is in, so the next load rebuilds the whole graph and says why"):
            saved = self.root / "old" / ".context" / "graph.json"
            saved.parent.mkdir(parents=True)
            saved.write_text(json.dumps(self.old), encoding="utf-8")
            expect(SavedGraphFile(self.root / "old", lambda message: None).read).to(raise_error(SavedGraphUnusable, contain(f"the saved graph is in shape None, not {SAVED_SHAPE_VERSION}")))

    with context("in the shape saved before an edge kept facts"):
        with before.all:
            self.old = {"version": 6, "overlays": [], "practices": {"clean_engineering": {"source_root": ".", "nodes": [], "edges": []}}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.old, "graph.json")).to(raise_error(SavedGraphOutdated))

    with context("in the shape saved before the story map's class was named StoryMap"):
        with before.all:
            story_model = {"node_id": "stories:StoryModel", "name": "StoryModel", "type": "StoryModel", "practice": "stories", "facts": {}}
            self.old = {"version": 5, "overlays": [], "practices": {"stories": {"source_root": ".", "nodes": [story_model], "edges": []}}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.old, "graph.json")).to(raise_error(SavedGraphOutdated))

        with it("should refuse its file with the shape it is in, so the next load rebuilds the whole graph and says why"):
            saved = self.root / "story-model" / ".context" / "graph.json"
            saved.parent.mkdir(parents=True)
            saved.write_text(json.dumps(self.old), encoding="utf-8")
            expect(SavedGraphFile(self.root / "story-model", lambda message: None).read).to(raise_error(SavedGraphUnusable, contain(f"the saved graph is in shape 5, not {SAVED_SHAPE_VERSION}")))

    # Card 3c459f46946b: shape 9 kept the relationships Clean Engineering reads from a class's fields with no mark of
    # being read, so a refresh took them for written ones and never made them again after a rename.
    with context("in the shape saved before a relationship read from a field kept that it was read"):
        with before.all:
            line = {"node_id": "clean_engineering:OoadClass:shop/line.py:Line", "name": "Line", "type": "OoadClass", "practice": "clean_engineering", "facts": {}}
            till = {"node_id": "clean_engineering:OoadClass:shop/till.py:Till", "name": "Till", "type": "OoadClass", "practice": "clean_engineering", "facts": {}}
            built = {"parent": till["node_id"], "child": line["node_id"], "kind": "composition", "order": 0, "display": "relationship"}
            self.old = {"version": 9, "overlays": [], "practices": {"clean_engineering": {"source_root": ".", "nodes": [line, till], "edges": [built]}}}

        with it("should be refused by name"):
            expect(lambda: SavedGraph.from_document(self.old, "graph.json")).to(raise_error(SavedGraphOutdated))

        with it("should refuse its file with the shape it is in, so the next load rebuilds the whole graph and says why"):
            saved = self.root / "unmarked" / ".context" / "graph.json"
            saved.parent.mkdir(parents=True)
            saved.write_text(json.dumps(self.old), encoding="utf-8")
            expect(SavedGraphFile(self.root / "unmarked", lambda message: None).read).to(raise_error(SavedGraphUnusable, contain(f"the saved graph is in shape 9, not {SAVED_SHAPE_VERSION}")))

    with context("in a folder where no graph is saved"):
        with it("should refuse to be read, saying no graph is saved there"):
            expect(SavedGraphFile(self.root / "nothing-saved", lambda message: None).read).to(raise_error(SavedGraphUnusable, contain("no graph is saved")))

    with context("in a file that is not JSON"):
        with before.all:
            self.unreadable = self.root / "not-json" / ".context" / "graph.json"
            self.unreadable.parent.mkdir(parents=True)
            self.unreadable.write_text("{ not json", encoding="utf-8")
            self.file = SavedGraphFile(self.root / "not-json", lambda message: None)

        with it("should refuse to be read, naming the file that cannot be read"):
            expect(self.file.read).to(raise_error(SavedGraphUnusable, contain(f"the saved graph {self.unreadable} cannot be read")))

        with it("should be written over by the next save, which holds the graph made from the folder"):
            self.file.save(SavedGraph.from_graph(self.graph))
            expect(sorted(self.file.read().practices)).to(equal(["clean_engineering"]))

    with context("asked for the practices a load reads"):
        with before.all:
            self.file = SavedGraphFile(self.root / "asked", lambda message: None)
            self.file.save(SavedGraph.from_graph(self.graph))
            self.source_root = Path(self.file.read().practices["clean_engineering"].source_root)

        with it("should answer the saved graph when it holds each of them on the same root, with the same overlays"):
            expect(sorted(self.file.holding({"clean_engineering": self.source_root}, []).practices)).to(equal(["clean_engineering"]))

        with it("should refuse a practice it does not hold, naming it"):
            expect(lambda: self.file.holding({"ddd": self.source_root}, [])).to(raise_error(SavedGraphUnusable, contain("the saved graph holds no ddd")))

        with it("should refuse a practice read from another root, naming both"):
            other = self.root / "elsewhere"
            expect(lambda: self.file.holding({"clean_engineering": other}, [])).to(
                raise_error(SavedGraphUnusable, contain(f"the saved graph read clean_engineering from {self.source_root.resolve().as_posix()}, not {other.resolve().as_posix()}"))
            )

        with it("should refuse other overlays, naming both"):
            expect(lambda: self.file.holding({"clean_engineering": self.source_root}, ["lern_domain_driven"])).to(
                raise_error(SavedGraphUnusable, contain("the saved graph applied no overlay, not lern_domain_driven"))
            )

    with context("asked whether it was made for a graph key"):
        with before.all:
            self.key = GraphKey(SAVED_SHAPE_VERSION, {"clean_engineering": self.root.as_posix()}, [])
            self.kept = SavedGraphFile(self.root / "keyed", lambda message: None)
            self.kept.save(SavedGraph.from_graph(self.graph).with_manifest(GraphManifest.made(self.root, self.key, [])))
            self.unkept = SavedGraphFile(self.root / "unkeyed", lambda message: None)
            self.unkept.save(SavedGraph.from_graph(self.graph))

        with it("should answer the saved graph made under the same key"):
            expect(self.kept.kept_for(self.key).manifest.graph_key.record).to(equal(self.key.record))

        with it("should answer a graph saved by a cdd server since repinned onto other code, whose record names that code"):
            document = json.loads(self.kept.path.read_text(encoding="utf-8"))
            document["manifest"]["graph"]["code"] = "the code before a repin"
            repinned = SavedGraphFile(self.root / "repinned", lambda message: None)
            repinned.path.parent.mkdir(parents=True, exist_ok=True)
            repinned.path.write_text(json.dumps(document), encoding="utf-8")
            expect(repinned.kept_for(self.key).manifest.graph_key.record).to(equal(self.key.record))

        with it("should refuse a graph saved in another shape, saying so"):
            other = GraphKey(SAVED_SHAPE_VERSION + 1, {"clean_engineering": self.root.as_posix()}, [])
            expect(lambda: self.kept.kept_for(other)).to(raise_error(SavedGraphUnusable, contain(f"the saved graph is in shape {SAVED_SHAPE_VERSION}")))

        with it("should refuse a graph saved with no manifest, saying so"):
            expect(lambda: self.unkept.kept_for(self.key)).to(raise_error(SavedGraphUnusable, contain("the saved graph keeps no manifest of the files it was made from")))

        with it("should give the reason as a rebuild of the whole graph"):
            try:
                self.unkept.kept_for(self.key)
            except SavedGraphUnusable as unusable:
                self.refused = unusable
            expect(self.refused.rebuilt.progress).to(equal("Rebuilding the whole graph: the saved graph keeps no manifest of the files it was made from"))




with description("a graph's pattern overlays asked which rules a practice checks with the overlays a saved graph keeps"):
    with before.all:
        self.graph = Graph()
        self.practice = self.graph.practices.named("ddd")
        saved = SavedGraph(PatternOverlays(["lern_domain_driven"]).paths, {})
        pattern_class = type(PatternOverlays(["lern_domain_driven"]).patterns[0])
        self.made = []
        made_with = pattern_class.__init__

        def counted(pattern, *arguments, **keywords):
            self.made.append(pattern)
            made_with(pattern, *arguments, **keywords)

        pattern_class.__init__ = counted
        try:
            with GraphsMade() as self.graphs:
                self.checks = self.graph.applied_patterns.checks_of(self.practice, saved.overlays)
                self.again = self.graph.applied_patterns.checks_of(self.practice, saved.overlays)
        finally:
            pattern_class.__init__ = made_with

    with it("should answer the practice's own rules"):
        expect(list(self.checks)).to(contain(*self.practice.reading.graph_checks))

    with it("should answer the rules the overlays it was saved with add"):
        expect(list(self.checks)).to(contain("node-repository-parses-on-read"))

    with it("should make the pattern once for two reports that ask"):
        expect(len(self.made)).to(equal(1))

    with it("should answer the second report as the first"):
        expect(self.again).to(equal(self.checks))

    with it("should read no graph back to answer"):
        expect(self.graphs.made).to(equal(0))

    with it("should leave the graph's own overlays as they were"):
        expect(self.graph.overlays).to(equal([]))


def _node(node_id: str, name: str, type: str, identity: str = "") -> dict:
    return {"node_id": node_id, "name": name, "type": type, "practice": "stories", "identity": identity}


def _edge(parent: str, child: str) -> dict:
    return {"parent": parent, "child": child, "kind": "decomposedInto"}


with description("a saved graph scoping a practice to the work some story paths cover") as self:
    with before.each:
        from harness.graph.saved_graph import SAVED_SHAPE_VERSION
        nodes = [_node("e", "Maintain Tickets", "Epic"), _node("s1", "Add Child Ticket", "Story"), _node("c1", "Add a child", "Scenario"),
                 _node("t1", "then the card holds it", "Then"), _node("s2", "Open Board", "Story"), _node("c2", "Open it", "Scenario"),
                 _node("f", "organize.story.ui.spec.ts", "PlaywrightSpec")]
        edges = [_edge("e", "s1"), _edge("s1", "c1"), _edge("c1", "t1"), _edge("e", "s2"), _edge("s2", "c2"), _edge("e", "f")]
        document = {"version": SAVED_SHAPE_VERSION, "practices": {"stories": {"nodes": nodes, "edges": edges}}}
        self.outside = SavedGraph.from_document(document).practices["stories"].outside(["maintain-tickets/add-child-ticket"], frozenset({"Epic", "Story", "Scenario", "Then"}))

    with it("should leave the story at that path and everything under it inside"):
        expect(self.outside & {"s1", "c1", "t1"}).to(equal(set()))

    with it("should put the other stories, their scenarios, and the epic outside"):
        expect(self.outside).to(equal({"e", "s2", "c2"}))

    with it("should leave nodes of other types to be scoped some other way"):
        expect(self.outside).not_to(contain("f"))


def _practice_holding(stories: list[str]) -> object:
    """The Stories practice saved holding an epic with stories in the order given, and an epic of its own beside it."""
    from harness.graph.saved_graph import SAVED_SHAPE_VERSION
    nodes = [_node("e", "Shop For Books", "Epic"), _node("other", "Buy Books", "Epic"), _node("cart", "Fill Cart", "Story"),
             *[_node(story, story, "Story") for story in stories]]
    edges = [*[_edge("e", story) for story in stories], _edge("other", "cart")]
    document = {"version": SAVED_SHAPE_VERSION, "practices": {"stories": {"nodes": nodes, "edges": edges}}}
    return SavedGraph.from_document(document).practices["stories"]


with description("a practice's changes between two builds"):
    with context("that put the stories under an epic in another order, with the same nodes and edges"):
        with before.all:
            from harness.graph.saved_graph import PracticeChanges
            self.changes = PracticeChanges.between(_practice_holding(["search", "view", "filter"]), _practice_holding(["filter", "search", "view"]))

        with it("should hold the epic's edges again in their new order, so a graph taking the changes lists its stories so"):
            expect([edge.key for edge in self.changes.edges]).to(equal([("decomposedInto", "e", "filter"), ("decomposedInto", "e", "search"), ("decomposedInto", "e", "view")]))

        with it("should drop the epic's edges it held in the old order first"):
            expect(sorted(self.changes.dropped_edges)).to(equal([("decomposedInto", "e", "filter"), ("decomposedInto", "e", "search"), ("decomposedInto", "e", "view")]))

    with context("that put a story under the epic before the stories it held, as a story moved from another epic"):
        with before.all:
            from harness.graph.saved_graph import PracticeChanges
            self.changes = PracticeChanges.between(_practice_holding(["search", "view"]), _practice_holding(["share", "search", "view"]))

        with it("should hold the epic's edges again with the new one first, where a graph appending it would put it last"):
            expect([edge.key for edge in self.changes.edges]).to(equal([("decomposedInto", "e", "share"), ("decomposedInto", "e", "search"), ("decomposedInto", "e", "view")]))

    with context("that put a story under the epic after the stories it held"):
        with before.all:
            from harness.graph.saved_graph import PracticeChanges
            self.changes = PracticeChanges.between(_practice_holding(["search", "view"]), _practice_holding(["search", "view", "share"]))

        with it("should hold only the new edge, which a graph appending it puts last"):
            expect([edge.key for edge in self.changes.edges]).to(equal([("decomposedInto", "e", "share")]))


def _saved_with(identity: str) -> SavedGraph:
    """The Stories practice saved holding one story, written with identity, or none when empty."""
    from harness.graph.saved_graph import SAVED_SHAPE_VERSION
    nodes = [_node("e", "Shop For Books", "Epic"), _node("search", "Search Books", "Story", identity)]
    document = {"version": SAVED_SHAPE_VERSION, "practices": {"stories": {"nodes": nodes, "edges": [_edge("e", "search")]}}}
    return SavedGraph.from_document(document)


with description("a graph taking a practice's changes between two builds"):
    with context("saved when its nodes carried identities, as a graph.json written before nodes were named by their paths"):
        with before.all:
            self.graph = Graph()
            self.graph.practices.restore(_saved_with("st-4k2p9x"))
            self.stories = self.graph.practices.named("stories").reading.in_graph

        with it("should hold the node by its id and name"):
            expect(self.stories.node("search").name).to(equal("Search Books"))

        with it("should write the graph again without the identity"):
            expect(SavedGraph.from_graph(self.graph).text).not_to(contain('"identity"'))


def _sub_epic_with(*stories: str) -> SavedPractice:
    """A stories practice holding the sub-epic Place Orders with stories as its parts, in that order."""
    decomposed = EdgeType("decomposedInto", 1, "direct")
    return SavedPractice.from_fields("stories", ".", {}, [], [Edge(decomposed, "Place Orders", story) for story in stories], [])


# Exploratory testing, quill-01: a graph taking a worker's changes adds each new edge after those it kept, so a story
# renamed between two others moved below its sibling, and the next story map save wrote it there.
with description("the changes a build made to a practice, whose sub-epic's story between two others was renamed"):
    with before.all:
        before_rename = _sub_epic_with("Place Order", "Cancel Order", "Follow Order")
        after_rename = _sub_epic_with("Place Order", "Cancel Order By Hand", "Follow Order")
        self.changes = PracticeChanges.between(before_rename, after_rename)

    with it("should drop every edge the sub-epic kept"):
        expect(sorted(child for _kind, _parent, child in self.changes.dropped_edges)).to(equal(["Cancel Order", "Follow Order", "Place Order"]))

    with it("should hold every edge of the sub-epic again, in the order the build holds them"):
        expect([edge.child for edge in self.changes.edges]).to(equal(["Place Order", "Cancel Order By Hand", "Follow Order"]))

    with context("whose other nodes' edges did not change"):
        with it("should hold no edge of theirs, only the sub-epic's new edge, which a graph appending it puts last"):
            unchanged = SavedPractice.from_fields("stories", ".", {}, [], [Edge(EdgeType("decomposedInto", 1, "direct"), "Pay For Orders", "Pay By Card")], [])
            both = lambda practice: SavedPractice.from_fields("stories", ".", {}, [], [*practice.edges, *unchanged.edges], [])
            changes = PracticeChanges.between(both(_sub_epic_with("Place Order")), both(_sub_epic_with("Place Order", "Cancel Order")))
            expect([edge.parent for edge in changes.edges]).to(equal(["Place Orders"]))


class _SaveKeptBusy:
    """The changes a graph holds for the file at path, whose save waits past its turn, another holder keeping the file."""

    is_waiting = False

    def __init__(self, path: Path) -> None:
        self._path = path

    def wait_until_saved(self) -> None:
        raise JsonFileBusy(self._path, 0, 30.0)


def _raised(call) -> Exception | None:
    """What call raised; none when it raised nothing."""
    try:
        call()
    except Exception as raised:
        return raised
    return None


def _search_renamed() -> SavedGraph:
    """The Stories practice saved as ``_saved_with`` saves it, with its story renamed."""
    from harness.graph.saved_graph import SAVED_SHAPE_VERSION
    nodes = [_node("e", "Shop For Books", "Epic"), _node("search", "Find Books", "Story")]
    return SavedGraph.from_document({"version": SAVED_SHAPE_VERSION, "practices": {"stories": {"nodes": nodes, "edges": [_edge("e", "search")]}}})


class _ParsedStory(Node):
    """A story as a practice parsed it, keeping a fact on its own field: what a node read in process holds."""

    graph_facts = ("title",)


def _takes_in_place(parsed: bool) -> bool:
    """Whether a graph holding the saved story, as a plain node or as a parsed one, takes a worker's changes to it in
    place."""
    from harness.graph.saved_graph import GraphChanges

    graph = Graph()
    graph.practices.restore(_saved_with(""))
    if parsed:
        stories = graph.practices.named("stories").reading.in_graph
        held = stories.node("search")
        stories.release(held)
        stories.hold(_ParsedStory(held.practice, NodeIdentity(type=held.type, node_id=held.node_id, name=held.name), held.source))
    return graph.practices.takes_in_place(GraphChanges.between(_saved_with(""), _search_renamed()))


# Card b9cd2b3b9702: the server took a worker's changes only from an order naming its last answer, so a refresh it sent
# the whole graph, the first after the server opened its saved graph, read back the whole answer (128 MB on this
# repository, about 8 s). Changes can be taken in place on plain nodes; a parsed node keeps facts on fields of its own
# that a change of its data would leave as they were.
with description("a graph asked whether it takes a worker's changes in place"):
    with context("holding every node they change as a plain node, as a graph held from its saved graph holds it"):
        with it("should take them"):
            expect(_takes_in_place(parsed=False)).to(equal(True))

    with context("holding a node they change as a practice parsed it"):
        with it("should not take them, leaving the worker's whole answer to be held"):
            expect(_takes_in_place(parsed=True)).to(equal(False))
