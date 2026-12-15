"""A graph build, run in the process that holds the graph (cdr/0008)."""

from collections.abc import Callable
from pathlib import Path

import shutil
from contextlib import contextmanager
from unittest.mock import PropertyMock, patch

from mamba import after, before, context, describe, it
from expects import contain, equal, expect

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph, NodeTree
from harness.graph.graph_build import BuildStep, BuildTask
from harness.graph.graph_reads import GraphReads
from harness.graph.load_scope import LoadScope
from harness.graph.settled_heap import SETTLED_HEAP
from harness.installation.json_file import JsonFileBusy
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _where_built(graph: Graph) -> list[str]:
    """Each place a build of graph ran, in order, with the work of each place stood in for, so the spec reads where a
    build would run without reading files."""
    places: list[str] = []
    graph.build._run_in_process = lambda task, state: places.append("in process")
    return places


def _checking_while_read(graph: Graph, checks: bool) -> list[bool]:
    """Whether graph's build says it runs the rules, asked while a refresh that runs them as checks says reads its files,
    and once it is done; the read is stood in for, so no file is read."""
    said: list[bool] = []
    with patch.object(graph.build, "_carry_out", lambda task: said.append(graph.build.checking)):
        graph.build._build(BuildTask(BuildStep.REFRESH, checks=checks), None)
    return [*said, graph.build.checking]


# Card 4cf85933af2c: a body changed by hand measured every file of its module, though no rule was to read the measures.
with describe("a graph build asked, while it reads, whether it then runs the rules"):
    with it("should say so of a refresh that runs them, and no longer once it is done"):
        expect(_checking_while_read(Graph(), checks=True)).to(equal([True, False]))

    with it("should say it does not of a refresh that runs none"):
        expect(_checking_while_read(Graph(), checks=False)).to(equal([False, False]))


# One graph, in the cdd server, with no helper process (card baf9af6cecfc): a build runs in this process whatever call
# asks for it, and a graph opened by names reads only the files a node opened names.
with describe("a graph build"):
    with before.each:
        self.graph = Graph()
        self.places = _where_built(self.graph)
        self.task = BuildTask(BuildStep.READ, apart=False)

    with context("with no call being answered on its thread"):
        with it("runs in this process"):
            self.graph.build.run(self.task)
            expect(self.places).to(equal(["in process"]))

    with context("while a chat's call is being answered on its thread"):
        with it("runs in this process, since there is no helper process"):
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.places).to(equal(["in process"]))


class _RecordingOverlay:
    """A supplement's overlay that notes each graph it reads, and writes no fact on the practices' nodes."""

    writes_facts: frozenset[str] = frozenset()

    def __init__(self) -> None:
        self.reads = 0

    def read(self, graph: Graph) -> None:
        self.reads += 1


# Issue #165: an edit that read its story map again after an outside change ran the TDD supplement's overlay over the
# whole graph, which records what the rules read, for a refresh that runs no rule, holding the server for seconds.
with describe("a refresh of a few files that runs no rules"):
    with before.each:
        self.graph = Graph()
        self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.md"])
        self.overlay = _RecordingOverlay()
        self.graph.applied_patterns.supplement_overlays_of = lambda practices: [self.overlay]

    with it("reads no supplement's overlay, since only the rules read what it records"):
        self.graph.build.run(BuildTask(BuildStep.REFRESH, checks=False))
        expect(self.overlay.reads).to(equal(0))

    with context("that runs the rules"):
        with it("reads each supplement's overlay"):
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(1))


# Card 0a45fcb26c4c: each batch of the rules a catch-up runs is a refresh of no file, and it read
# every overlay over the whole graph again, the TDD supplement's and the CDD architecture pattern's, about 0.1 s of a
# batch whose rules took 0.05 s, though nothing they read had changed.
with describe("a refresh of no file that runs the rules, as a batch of the rules not yet run is"):
    with before.each:
        self.graph = Graph()
        self.graph.scope = LoadScope(Path.cwd()).refreshing([])
        self.overlay = _RecordingOverlay()
        self.graph.applied_patterns.supplement_overlays_of = lambda practices: [self.overlay]
        self.graph.build.run(BuildTask(BuildStep.REFRESH))

    with context("with nothing changed in the graph since its overlays last read it"):
        with it("reads no overlay again, since each would record what it recorded"):
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(1))

    with context("with the graph changed since its overlays last read it"):
        with it("reads each overlay again"):
            self.graph.build.changed()
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(2))

    with context("with a file named since"):
        with it("reads each overlay again"):
            self.graph.scope = LoadScope(Path.cwd()).refreshing(["a.md"])
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(2))

    with context("after a refresh that ran no rules, which reads no supplement's overlay"):
        with it("reads the supplements' overlays"):
            fresh = Graph()
            fresh.scope = LoadScope(Path.cwd()).refreshing([])
            overlay = _RecordingOverlay()
            fresh.applied_patterns.supplement_overlays_of = lambda practices: [overlay]
            fresh.build.run(BuildTask(BuildStep.REFRESH, checks=False))
            fresh.build.run(BuildTask(BuildStep.REFRESH))
            expect(overlay.reads).to(equal(1))


def _practices_read(graph: Graph) -> list[str]:
    """The key of each practice whose read of the working copy a build runs, in order, with each read itself stood in
    for, so the spec reads which practices a refresh reads again without parsing or linking anything."""
    read: list[str] = []
    for practice in graph.practices.held.values():
        practice.reading.read = lambda key=practice.key: read.append(key)
    return read


@contextmanager
def _reading_adds_a_node(graph: Graph, key: str, read: list[str], node_type: str = "Module"):
    """While the block runs, the read of the practice called key, stood in for as ``_practices_read`` stands it in,
    holds a node it did not hold, as a read that changed what the practice holds does; the node goes once it ends."""
    practice = graph.practices.held[key]
    stood_in = practice.reading.read
    added = []

    def adding() -> None:
        stood_in()
        added.append(practice.reading.in_graph.add_file(node_type, f"src/added-{len(read)}", "added"))

    practice.reading.read = adding
    try:
        yield
    finally:
        practice.reading.read = stood_in
        practice.reading.in_graph.drop(added)


@contextmanager
def _class_read_again(graph: Graph, read: list[str], file: str, name: str):
    """While the block runs, Clean Engineering holds a class of file, which its read, stood in for as
    ``_practices_read`` stands it in, reads again under the same identity, as a comment added to the file leaves it; and
    Stories holds an example. Yields both; both go once it ends."""
    clean = graph.practices.held["clean_engineering"]
    stories = graph.practices.held["stories"].reading.in_graph
    stood_in = clean.reading.read

    def reading_again() -> None:
        stood_in()
        clean.reading.in_graph.add_file("OoadClass", file, name)

    cart = clean.reading.in_graph.add_file("OoadClass", file, name)
    example = stories.add_file("Example", "tests/cart.examples.ts", "fullCart")
    clean.reading.read = reading_again
    try:
        yield cart, example
    finally:
        clean.reading.read = stood_in
        clean.reading.in_graph.drop([node for node in clean.reading.in_graph.nodes() if node.source.file == file])
        stories.drop([example])


# Defect #127: in pml-web, a render that wrote one drawio file refreshed the session's graph, and the refresh ran every
# practice's read again. Clean Engineering reads nothing from a drawio, yet its read linked every call and statement of
# the whole working copy's code again, for over three minutes while validate calls waited on the graph.
with describe("a refresh of the files an action wrote, on a graph that holds the whole working copy"):
    with before.all:
        from pathlib import Path

        from harness.graph.load_scope import LoadScope

        self.folder = Path(SPEC_FOLDERS.made(prefix="refresh-reads-")).resolve()
        (self.folder / ".context").mkdir()
        (self.folder / ".context" / "bounded-context-map.drawio").write_text('<mxfile><diagram name="Contexts"/></mxfile>\n', encoding="utf-8")
        (self.folder / ".context" / "story-map.md").write_text("# Story Map\n", encoding="utf-8")
        (self.folder / ".context" / "story-map.drawio").write_text('<mxfile><diagram name="Story Map"/></mxfile>\n', encoding="utf-8")
        (self.folder / "src").mkdir()
        (self.folder / "src" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
        (self.folder / "notes.txt").write_text("nothing a practice reads\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.reads.open(self.folder)
        # As a load, or the saved graph held, leaves it: standing on the whole working copy.
        self.graph.scope = LoadScope(self.folder)
        self.read = _practices_read(self.graph)
        # The first refresh loads each practice's rules and schema; each example then times only its own refresh.
        self.graph.reads.refresh([str(self.folder / "notes.txt")], apart=False)

    with before.each:
        self.read.clear()

    with context("that names a drawio diagram, as a render writes one"):
        # Issue #140: a bounded-context map's drawing is no story map and no UX board, and DDD reads a drawing beside
        # its map only when asked for it, once written since, so no practice reads it again.
        with it("reads again no practice that does not read that diagram, never Clean Engineering's code"):
            self.graph.reads.refresh([str(self.folder / ".context" / "bounded-context-map.drawio")], apart=False)
            expect(self.read).to(equal([]))

    # UX and BDD read after Stories: UX links its screens to stories and steps, and BDD links each block to the nodes its
    # links name, stories among them (4ee2db3ef), so each reads again once Stories holds other nodes.
    with context("that names a story map drawn as a drawio diagram, as a render writes one"):
        with it("reads again Stories, which reads it, and those that read after it, never Clean Engineering's code"):
            with _reading_adds_a_node(self.graph, "stories", self.read, "Epic"):
                self.graph.reads.refresh([str(self.folder / ".context" / "story-map.drawio")], apart=False)
            expect(self.read).to(equal(["stories", "ux", "bdd"]))

    with context("that names a story map in a .context, as a render of the map reads it first"):
        # Issue #140: DDD reads no story map, so a refresh of one no longer reads DDD's documents again.
        with it("reads again the practices that read the map and those that read after them, never Clean Engineering's code or DDD's documents"):
            with _reading_adds_a_node(self.graph, "stories", self.read, "Epic"):
                self.graph.reads.refresh([str(self.folder / ".context" / "story-map.md")], apart=False)
            expect(self.read).to(equal(["stories", "ux", "bdd"]))

    # Issue #165: Stories links each epic to the modules its steps reach, an edge Clean Engineering's module holds, so a
    # refresh of the map dropped it and read all of Clean Engineering's code again, though Stories makes the edge again.
    with context("that names a story map whose epic a Clean Engineering module is used by"):
        with it("reads again the practices that read the map and those that read after them, never Clean Engineering's code"):
            stories = self.graph.practices.held["stories"].reading.in_graph
            clean = self.graph.practices.held["clean_engineering"].reading.in_graph
            epic = stories.add_file("Epic", ".context/story-map.md", "Shop")
            module = clean.add_file("Module", "src", "src")
            self.graph.edges.relate("usedBy", module, epic)
            self.graph.reads.refresh([str(self.folder / ".context" / "story-map.md")], apart=False)
            expect(self.read).to(equal(["stories", "ux", "bdd"]))

    # Card 2f5349326f11: a practice read again only because it reads after one that was is read to link to it again, so
    # when that one holds what it held, as after a comment added to a code file, the read would give it again.
    with context("that names a code file"):
        with context("whose read leaves Clean Engineering holding what it held"):
            with it("reads again Clean Engineering alone: no other practice may read production code, and those that read after it read nothing it changed"):
                self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                expect(sorted(self.read)).to(equal(["clean_engineering"]))

        # Card 2f5349326f11: a refresh left Stories as it was while the refresh dropped the edges its
        # examples make from the class read again, so the class lost what demonstrates it.
        with context("whose read leaves Clean Engineering holding what it held, but drops an edge it holds to a node of Stories"):
            with it("reads Stories again, which makes that edge"):
                with _class_read_again(self.graph, self.read, "src/cart.py", "Cart") as (cart, example):
                    self.graph.edges.relate("shownOn", cart, example)
                    self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                expect(self.read).to(contain("stories"))

        with context("whose read leaves Clean Engineering holding what it held, and an example demonstrates the class read again"):
            with before.all:
                self.read.clear()
                with _class_read_again(self.graph, self.read, "src/cart.py", "Cart") as (cart, example):
                    self.graph.edges.group("demonstrates", cart, example)
                    self.graph.edges.relate("demonstratedThrough", cart, example)
                    self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                    clean = self.graph.practices.held["clean_engineering"].reading.in_graph
                    self.now = clean.node(cart.node_id)
                    self.led = sorted((edge.kind, edge.child.node_id) for edge in clean.edge_index.leaving(self.now) if edge.child is example)
                    self.example = example
                    self.read_then = list(self.read)

            with it("leads the edges the example makes from the class read again under the same identity"):
                expect(self.led).to(equal([("demonstratedThrough", self.example.node_id), ("demonstrates", self.example.node_id)]))

            with it("reads Stories no more, since it would make those edges again"):
                expect(self.read_then).to(equal(["clean_engineering"]))

        with context("whose read changes what Clean Engineering holds"):
            with it("reads again Clean Engineering and every practice that reads after it"):
                (self.folder / "src" / "till.py").write_text("class Till:\n    pass\n", encoding="utf-8")
                with _reading_adds_a_node(self.graph, "clean_engineering", self.read):
                    self.graph.reads.refresh([str(self.folder / "src" / "till.py")], apart=False)
                expect(sorted(self.read)).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

    with context("that names a file that is gone"):
        with it("reads every practice that may have read it again, and every practice after one whose read changed, as a module's facts name its files"):
            with _reading_adds_a_node(self.graph, "clean_engineering", self.read):
                self.graph.reads.refresh([str(self.folder / "src" / "basket.py")], apart=False)
            expect(sorted(self.read)).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

    with context("that names a file no practice reads"):
        with it("reads no practice again"):
            self.graph.reads.refresh([str(self.folder / "notes.txt")], apart=False)
            expect(self.read).to(equal([]))


class _SavesRefused:
    """A graph whose saved file refuses its first save with refusal, as Windows refuses the swap of graph.json while
    another process holds it open, or as another holder keeps its lock past the wait (*JsonFileBusy*), and takes every
    save after it; counting the tries."""

    def __init__(self, graph: Graph, refusal: OSError) -> None:
        self.tries = 0
        self._refusal = refusal
        graph.save_json = self._refused

    def _refused(self):
        self.tries += 1
        if self.tries == 1:
            raise self._refusal


def _build_failure(graph: Graph) -> OSError | None:
    """What a build of graph that saves the graph it built fails with; none when it fails for nothing."""
    try:
        graph.build._run_in_process(BuildTask(BuildStep.READ, saves=True), None)
    except OSError as failure:
        return failure
    return None


def _saved_again(graph: Graph) -> None:
    """Save graph as it is written before its file is read, it holding the whole working copy as read."""
    with patch.object(GraphReads, "holds_whole_read", new_callable=PropertyMock, return_value=True):
        graph.reads.saving.wait_until_saved()


# GitHub #194: a warm build built a session's whole graph, then failed in save_json with WinError 5 on the swap
# of graph.json, so the build was thrown away and the next call that needed the graph built it all again. Card
# 09397f680bfb: kept, the build was saved nowhere until another change came, since nothing marked graph.json as behind.
with describe("a graph build that saves the graph it built"):
    with before.each:
        self.graph = Graph()
        self.graph.build._carry_out = lambda task: None

    with context("whose save the file refuses, as Windows refuses a swap while another process holds graph.json"):
        with before.each:
            self.saves = _SavesRefused(self.graph, PermissionError(13, "Access is denied", "graph.json"))
            self.failure = _build_failure(self.graph)

        with it("should try the save"):
            expect(self.saves.tries).to(equal(1))

        with it("should keep the graph it built, the save being only a copy of it, and fail for nothing"):
            expect(self.failure).to(equal(None))

        with it("should leave the graph to be saved before its file is read, or as the process ends"):
            expect(self.graph.reads.saving.is_waiting).to(equal(True))

        with it("should write the graph at the next save, once the file lets it"):
            _saved_again(self.graph)
            expect(self.saves.tries).to(equal(2))

    with context("whose save waits past its turn on graph.json's lock, another holder keeping it"):
        with before.each:
            self.saves = _SavesRefused(self.graph, JsonFileBusy(Path("graph.json"), 0, 30.0))
            self.failure = _build_failure(self.graph)

        with it("should keep the graph it built, and fail for nothing"):
            expect(self.failure).to(equal(None))

        with it("should leave the graph to be saved before its file is read, or as the process ends"):
            expect(self.graph.reads.saving.is_waiting).to(equal(True))

        with it("should write the graph at the next save, once the lock is let go"):
            _saved_again(self.graph)
            expect(self.saves.tries).to(equal(2))


_CART = "export class Cart {\n  total() { return 1; }\n}\n"
_CART_GROWN = "export class Cart {\n  total() { return 1; }\n  count() { return 2; }\n}\n"


def _loaded(root: Path) -> Graph:
    """A graph of root's code read by Clean Engineering and DDD, in this process."""
    graph = Graph()
    graph.load_files(str(root), ["clean_engineering", "ddd"], ["src"])
    return graph


# Card 2f5349326f11: the first refresh after a cdd server started placed every practice's explorer tree, still to place
# since the graph was held from its saved file, before it read anything: about 2 s of the first edit's check on this
# repository, for trees the refresh never read.
with describe("a refresh in this process, on a graph whose explorer trees are still to place"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        self.graph.practices.rebuild_trees()
        (self.root / "src" / "cart.ts").write_text(_CART_GROWN, encoding="utf-8")
        self.placed: list[str] = []
        populate = NodeTree.populate

        def recorded(tree, parent=None):
            self.placed.append(tree._node.practice.key)
            populate(tree, parent)

        NodeTree.populate = recorded
        try:
            self.graph.refresh([str(self.root / "src" / "cart.ts")])
            self.placed_while_refreshed = list(self.placed)
        finally:
            NodeTree.populate = populate

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should place no tree the refresh does not read"):
        expect(self.placed_while_refreshed).not_to(contain("ddd"))

    with it("should place each node under its parent once asked, as a graph read anew places it"):
        cart = next(node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes() if node.name == "Cart")
        expect(sorted(child.name for child in cart.children)).to(equal(["count", "total"]))


class _Settles:
    """Each settle of the heap made while it is open: whole, of only what was made since the last, or of what is held
    without walking it."""

    def __init__(self) -> None:
        self.made: list[str] = []

    def __enter__(self) -> list[str]:
        self._patches = [
            patch.object(SETTLED_HEAP, "settle", lambda: self.made.append("whole")),
            patch.object(SETTLED_HEAP, "settle_new", lambda: self.made.append("new")),
            patch.object(SETTLED_HEAP, "settle_held", lambda: self.made.append("held")),
            patch("harness.graph.graph_build.NODES_WORTH_SETTLING", 0),
        ]
        for each in self._patches:
            each.start()
        return self.made

    def __exit__(self, *_exc) -> None:
        for each in self._patches:
            each.stop()


# Card 1fe90e0e984f: a refresh in the server's own process, as a view's read of drawings changed by hand, read most of the
# map again and left every object it made outside the frozen graph, for each full collection after it to walk.
with describe("the heap after a refresh in this process"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        self.graph.scope = LoadScope.of_paths(self.root, ["src/cart.ts"])

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that read a good part of the graph again"):
        with it("should settle what it holds without walking it"):
            with _Settles() as made, patch("harness.graph.graph_build.NODES_READ_AGAIN_WORTH_SETTLING", 1):
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(made).to(equal(["held"]))

        with context("after refreshes that replaced more nodes than are worth keeping"):
            with it("should settle the whole heap, so the nodes they replaced are freed"):
                with _Settles() as made, patch("harness.graph.graph_build.NODES_READ_AGAIN_WORTH_SETTLING", 1), patch("harness.graph.graph_build.NODES_REPLACED_WORTH_SETTLING", 1):
                    self.graph.build.run(BuildTask(BuildStep.REFRESH))
                    self.graph.build.run(BuildTask(BuildStep.REFRESH))
                expect(made).to(equal(["held", "whole"]))

    with context("that read a few nodes again"):
        with it("should settle nothing"):
            with _Settles() as made:
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(made).to(equal([]))


def _checked_twice(graph: Graph, folder: Path, between: Callable[[], None], second_edited_only: bool = False) -> int:
    """How many times the graph was saved for two checks of one file, writing their checked files, with between made
    after the first; the second for the check after an edit with second_edited_only."""
    from harness.graph.checked_texts import NodeTexts
    from harness.graph.graph_build import CheckedFiles

    with patch.object(NodeTexts, "text_for", autospec=True, side_effect=NodeTexts.text_for) as written:
        CheckedFiles(["a.py"], folder / "first.json").write(graph)
        between()
        CheckedFiles(["a.py"], folder / "second.json", edited_only=second_edited_only).write(graph)
    return written.call_count


# Card b9cd2b3b9702: an after-edit check wrote its checked graph after its refresh, then each fidelity's validate
# asked for the same refresh, which the graph held already, and wrote the same checked graph again, about a second
# each on this repository's graph.
with describe("the checked files a check writes, asked for twice"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="checked-twice-"))
        self.graph = Graph()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("while the graph is unchanged"):
        with it("should save the graph once, writing the second file from the first's text"):
            made = _checked_twice(self.graph, self.folder, lambda: None)
            expect((made, (self.folder / "second.json").read_text(encoding="utf-8"))).to(equal((1, (self.folder / "first.json").read_text(encoding="utf-8"))))

    with context("after the graph changed"):
        with it("should save the graph again"):
            expect(_checked_twice(self.graph, self.folder, self.graph.build.changed)).to(equal(2))

    # Card 0ac705f75cda: the check after an edit keeps the violations on the edited files' nodes alone, so the text a
    # validate wrote for the same files, with every node a rule over the whole working copy found one on, is not its.
    with context("the second for the check after an edit"):
        with it("should save the graph again"):
            expect(_checked_twice(self.graph, self.folder, lambda: None, second_edited_only=True)).to(equal(2))
