"""GraphPractices. The practices one graph holds, the ones a load reads, and the ones open in it now."""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import WaitedLock
from harness.graph.records_restored import EdgesWaiting, RecordsRestored
from harness.graph.settled_heap import SETTLED_HEAP
from harness.guidance.practice_catalogue import UnknownPractice

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes
    from harness.graph.node_filter import FilterRequest
    from harness.graph.saved_graph import SavedGraph, SavedGraphFile
    from harness.guidance.guidance import PracticeGuidance


class SwitchedOn(Protocol):
    """What switches a graph's practices on for the views of it: the keys of the practices switched on (``working``),
    as a session the graph works for switches them; the graph holds the others too, and no view shows them."""

    @property
    def working(self) -> list[str]: ...


class NarrowedBy(Protocol):
    """What narrows a graph's views to the work of one session: the node paths, by practice key, of every area the
    session holds (``shown_areas``), as its three areas hold them; none while it holds none, so its views show the whole
    graph. The graph holds every node all the same, and its rules and links run on the whole of it."""

    @property
    def shown_areas(self) -> dict[str, list[str]]: ...


class GraphPractices:
    """The practices one graph holds, which the graph makes once and keeps (``graph.practices``): every practice it was
    given (``held``), the ones a load reads, each on the source root its part of the graph keeps (``chosen``), the ones
    open in it now, which hold its nodes (``opened``), and the ones its views show (``shown``): those the session it
    works for switches on (``switched_on_by``), else every one. It is always the same practice objects, the ones the graph
    was given, so code that holds a practice keeps it: a practice is looked up by its key only for a call that names it
    by the key it sent (``named``), and code that knows the practice's class asks for it by that class (``of``,
    ``loaded``). It holds a saved graph's practices and rebuilds each open practice's tree; the build takes every other
    step on the open practices itself."""

    def __init__(self, graph: Graph, held: Iterable[PracticeGuidance], sharing: Iterable[PracticeGuidance] = ()) -> None:
        self._graph = graph
        # Every practice the graph holds that reads into it, by key, whether a load reads it or not.
        self.held = {practice.key: practice for practice in held}
        # Every practice the graph holds through the reading of the practice it builds on, by key, such as Agent BDD,
        # which shares BDD's: the graph reads its files once, as that practice, so no load, close, or save names it.
        self.sharing = {practice.key: practice for practice in sharing}
        # The practices open in the graph, by key, in the order they were opened.
        self.opened: dict[str, PracticeGuidance] = {}
        # The practices the next load reads, each from the source root its part keeps.
        self.chosen: list[PracticeGuidance] = []
        # What switches the practices on for the graph's views: the session the graph works for, which holds every
        # practice it has in the graph and shows those switched on; none for a graph no session holds, which shows all.
        self.switched_on_by: SwitchedOn | None = None
        # What narrows the graph's views to a session's areas: the session the graph works for; none for a graph no
        # session holds, whose views show every node (``narrowed``).
        self.narrowed_by: NarrowedBy | None = None
        # The practices whose explorer trees are rebuilt but not yet placed (``rebuild_trees``), placed when a node's
        # place is read; a call reading one waits while another places them.
        self._trees_to_place: dict[str, PracticeGuidance] = {}
        # How many placements are under way, one inside another when a tree placed reads a node of another practice.
        self._placing_trees = 0
        # A call waiting here for a tree another thread places, such as the warm read in the background, holds no
        # interpreter, so the server watch counts the wait as waiting (#216).
        self._trees_lock = WaitedLock()
        # The keys of the practices chosen from a saved graph whose records are not restored yet: each is restored when
        # a call first names it (``restored_from``), and is not open until then (card bdf717056bba).
        self.unrestored: set[str] = set()
        # The saved edges of the practices restored that wait for a practice of unrestored (*EdgesWaiting*).
        self.edges_waiting = EdgesWaiting()
        # What restores the practices of keys a call names, taking the graph's reads: set by the graph's reads as they
        # open the graph from its saved file, so a practice asked for by key or class is restored before it is opened.
        self.restores: Callable[[list[str]], object] | None = None

    @property
    def shown(self) -> dict[str, PracticeGuidance]:
        """The practices the graph's views show, by key: those switched on (``switched_on_by``), else every one held. A
        practice switched off is held and read all the same, so switching it on again builds nothing."""
        if self.switched_on_by is None:
            return dict(self.held)
        working = self.switched_on_by.working
        return {key: practice for key, practice in self.held.items() if key in working}

    def narrowed(self, request: FilterRequest | None) -> FilterRequest | None:
        """request with the areas the session the graph works for narrows its views to (``narrowed_by``), so an
        explorer tree or branch shows only the nodes at or under them and the nodes on the way to them; request as it
        is when it names its own areas, when no session narrows the graph, or when the session holds no area."""
        if self.narrowed_by is None or (request or {}).get("areas"):
            return request
        areas = self.narrowed_by.shown_areas
        return {**(request or {}), "areas": areas} if areas else request

    def named(self, key: str) -> PracticeGuidance:
        """The practice called key, opened in the graph on the folder it last loaded the first time it is asked for: the
        one lookup by key, for a call that names a practice by the key it sent."""
        practice = self.held.get(key) or self.sharing.get(key)
        if practice is None:
            raise UnknownPractice(key, (*self.held, *self.sharing))
        return self._opened(practice)

    def of(self, kind: type) -> PracticeGuidance:
        """The practice of class kind, such as the graph's Stories for ``Stories``, opened like ``named``: the practice of
        that class itself, never one that builds on it, so ``of(Bdd)`` is BDD and not Agent BDD."""
        practice = self._held_of(kind)
        if practice is None:
            raise UnknownPractice(kind.__name__, (*self.held, *self.sharing))
        return self._opened(practice)

    def key_of(self, kind: type) -> str | None:
        """The key of the practice of class kind the graph holds, as ``of`` finds it, opening nothing: a call that only
        names the practice, such as a batch of edits naming the practices it changes before it holds the graph's reads,
        must not open one, which reads it; none when the graph holds no practice of that class."""
        practice = self._held_of(kind)
        return None if practice is None else practice.key

    def _held_of(self, kind: type) -> PracticeGuidance | None:
        """The practice of class kind itself the graph holds or shares, never one that builds on it; none when it holds
        none."""
        return next((held for held in (*self.held.values(), *self.sharing.values()) if type(held) is kind), None)

    def loaded(self, kind: type) -> PracticeGuidance | None:
        """The practice of class kind when it is open in the graph; none when it is not. A practice that links its
        nodes to another's, or checks them against another's, asks this, so it opens nothing."""
        candidates = (*self.opened.values(), *self.sharing.values())
        return next((practice for practice in candidates if type(practice) is kind and practice.reading.in_graph.practice.key in self.opened), None)

    def load_on_demand(self, node_type: str) -> list[Node]:
        """The nodes of node_type, a type an open practice loads only when asked for, read now as the working copy holds
        them, in place of those read before; none when no open practice loads node_type on demand."""
        found: list[Node] = []
        for practice in self.opened.values():
            if practice.reading.is_on_demand(node_type):
                practice.reading.read_on_demand(node_type)
                found.extend(practice.reading.in_graph.nodes(node_type))
        return found

    def part_of(self, practice: PracticeGuidance) -> PracticeNodes:
        """practice's part of the graph, where its nodes and edges are kept; ``UnknownPractice`` for a practice another
        graph holds, so no graph records an edge in a practice it does not hold."""
        if practice.reading.graph is not self._graph:
            raise UnknownPractice(practice.key, tuple(self.held))
        return practice.reading.in_graph

    def choose(self, roots: dict[PracticeGuidance, Path]) -> None:
        """Read each practice of roots from its root; the next load reads only those."""
        for practice in self.held.values():
            practice.reading.in_graph.source_root_path = roots.get(practice)
        self.chosen = list(roots)

    @property
    def roots_by_key(self) -> dict[str, Path]:
        """Each chosen practice's root by its key, as a saved graph and a build order keep it."""
        return {practice.key: practice.reading.in_graph.source_root_path for practice in self.chosen}

    @property
    def folders_read_by_key(self) -> dict[str, list[Path]]:
        """The folders each chosen practice that reads only some reads under, by its key, as a build order and a graph's
        key keep them."""
        return {practice.key: folders for practice in self.chosen if (folders := practice.reading.folders_read)}

    def open_chosen(self) -> None:
        """Forget every node and open each chosen practice on its root, holding its root node alone."""
        self._close_all()
        for practice in self.chosen:
            self._open(practice, practice.reading.in_graph.source_root_path)

    def opened_on_head(self, file: SavedGraphFile) -> SavedGraph:
        """Choose every practice file keeps of those the graph holds, each on the source root it was saved with, under
        the folder of the graph's scope, with the overlays it was saved with, reading only what the file says of itself
        before its practices (``SavedGraphFile.restored_into`` naming none): no practice is open until a call first names
        it, which restores it then (``restored_from``), so a story map shown after a restart waits for Stories alone,
        not the 137,000 nodes and 517,000 edges of every practice (card bdf717056bba). A file that names its practices
        only in them, as one saved before it named them first, is restored whole now. The saved graph, without its
        records; ``SavedGraphUnusable`` when the file cannot be used, the graph then holding each chosen practice open
        with no node."""
        folder = self._graph.scope.folder
        with self._trees_lock:
            self._let_go_of_all()
            self._graph.schema_edges.syncs = False
            taker = RecordsRestored(self._graph, self.held, folder, self._open, takes_overlays=True, waiting=self.edges_waiting)
            try:
                with SETTLED_HEAP.paused():
                    saved = file.restored_into(taker, [])
                    if saved.practices_named_first:
                        taker.overlays(list(saved.overlays))
                    else:
                        saved = file.restored_into(taker, None)
                        taker.finished()
            except BaseException:
                self.open_chosen()
                raise
            self.choose({self.held[key]: Path(root) if root else folder for key, root in saved.roots.items() if key in self.held})
            self.unrestored = {practice.key for practice in self.chosen if practice.key not in self.opened}
            self.rebuild_trees()
        return saved

    def restored_from(self, file: SavedGraphFile, keys: Collection[str]) -> list[PracticeGuidance]:
        """Restore from file each practice of keys not restored yet (``unrestored``), its nodes made as their records
        are read, as far into the file as the last of them, then its edges, those that waited for it among them
        (*EdgesWaiting*), and its violations; an edge reaching a practice still not restored waits for it. The practices
        restored, none when every one of keys was; ``SavedGraphUnusable`` when the file cannot be used."""
        asked = frozenset(keys) & self.unrestored
        if not asked:
            return []
        with self._trees_lock:
            self._graph.schema_edges.syncs = False
            self.unrestored -= asked
            taker = RecordsRestored(self._graph, {key: self.held[key] for key in asked}, self._graph.scope.folder, self._open, waiting=self.edges_waiting)
            with SETTLED_HEAP.paused():
                file.restored_into(taker, sorted(asked))
                taker.waited(self.edges_waiting.taken_for(asked))
                taker.finished(frozenset(self.unrestored))
            restored = [self.held[key] for key in asked if key in self.opened]
            self.rebuild_trees(restored)
        return restored

    def node_finder(self) -> Callable[[str], Node | None]:
        """What finds the node a saved id names, as ``Graph.node`` finds it: an id starts with the key of the practice
        that holds it (``clean_engineering:OoadClass:...``), so that practice is asked first, and every practice in turn
        only when it does not hold it. Asking every practice in turn for both ends of each of 396 000 edges took 4 s of
        the cdd server's start on this repository (#207)."""
        graph = self._graph
        by_key = {key: practice.reading.in_graph.node for key, practice in self.held.items()}

        def found(node_id: str) -> Node | None:
            named = by_key.get(node_id.partition(":")[0])
            node = named(node_id) if named is not None else None
            return node if node is not None else graph.node(node_id)

        return found

    def restore(self, saved: SavedGraph) -> None:
        """Hold every practice saved keeps, with the overlays it was saved with: each practice's nodes first, then the
        edges between them, which may cross practices, and the violations on them."""
        self._graph.overlays = list(saved.overlays)
        self.hold(saved)

    def hold(self, saved: SavedGraph) -> None:
        """Hold exactly the practices saved keeps, of those the graph holds, each on the source root it was saved with,
        under the folder of the graph's scope: their nodes, then the edges between them, which may cross practices, and
        the violations on them, then each practice's tree. The collector waits until they are held (``SETTLED_HEAP.paused``).
        No tree is placed meanwhile: the trees' lock is held throughout."""
        folder = self._graph.scope.folder
        with self._trees_lock:
            self._let_go_of_all()
            kept = {self.held[key]: record for key, record in saved.practices.items() if key in self.held}
            # The practices' own reads recorded every edge saved keeps, so no model object held later records one by its
            # schema (``SchemaEdges``), as after a build; asking walked every node of the graph at each edit (card 2f5349326f11).
            self._graph.schema_edges.syncs = False
            with SETTLED_HEAP.paused():
                for practice, record in kept.items():
                    report_progress(f"Loading saved {practice.key} nodes")
                    self._open(practice, record.root_in(folder))
                    practice.reading.in_graph.restore.nodes(record)
                for practice, record in kept.items():
                    practice.reading.in_graph.restore.links(record)
            self.rebuild_trees()

    def rebuild_trees(self, changed: Iterable[PracticeGuidance] | None = None) -> None:
        """Rebuild the explorer tree of each open practice, or of those of changed only, as a refresh names those whose
        nodes or edges it changed: a tree is placed from its practice's nodes and edges alone. The trees are placed the
        first time a node's place in one is read (``place_trees``), not now: a graph held from its saved file answers
        the Story UI's first show, which reads no tree, without placing every practice's tree first."""
        with self._trees_lock:
            for practice in self.opened.values() if changed is None else changed:
                self._trees_to_place[practice.key] = practice

    def place_trees(self, of: Iterable[PracticeGuidance] | None = None) -> None:
        """Place the explorer tree of each practice rebuilt since the trees were last placed, or of those read as the
        practices of are only, in the order they were rebuilt, while no node is read from them: a call reading a node's
        place waits for the trees another call is placing. A node's place is read from its own practice's tree alone,
        so it places that tree and no other: placing every practice's tree for it cost a one-file check seconds of
        Stories and BDD trees nobody read (card 6f44516a7acf). A practice closed since is left, since no node of it is
        read."""
        if not self._trees_to_place and not self._placing_trees:
            return
        with self._trees_lock:
            pending = self._taken_to_place(of)
            if not pending:
                return
            self._placing_trees += 1
            try:
                for key, practice in pending.items():
                    if self.opened.get(key) is practice:
                        practice.reading.in_graph.root.tree.rebuild()
            finally:
                self._placing_trees -= 1

    def let_go(self) -> None:
        """Forget every practice's nodes and edges, and have each practice make its reading again for the next graph that
        holds it (``PracticeGuidance.read_anew``), as a session lets go of its graph: the session keeps its practices and
        makes its next graph with them, and their readings, which keep the nodes they read and indexes over them, held
        the graph, so one the idle sweep let go of stayed whole in the cdd server, about 640 MB of this repository's
        (card e7b35642083b). The overlay of each supplement the practices hold, which lives on with them, keeps nothing
        of the graph either (``GraphOverlay.let_go_of``). A practice held in another graph since, such as the graph the
        session made next, keeps its reading. Asked only by ``GraphReads.let_go``, holding the graph's reads, so no call
        reading the graph loses its nodes part way (card ef3fb5c98c36). Each node's ties to the others are cut as it is
        forgotten (``PracticeLoading.let_go``), so reference counting frees the graph's nodes at once, though the graph is
        frozen out of the collector's reach (card 31d5f328a751)."""
        with self._trees_lock:
            self._trees_to_place = {}
            self.opened = {}
            for overlay in self._graph.applied_patterns.supplement_overlays_of(list(self.held.values())):
                overlay.let_go_of(self._graph)
            for practice in self.sharing.values():
                if practice.reading.graph is self._graph:
                    practice.read_anew()
            for practice in self.held.values():
                if practice.reading.graph is self._graph:
                    practice.reading.in_graph.loading.let_go()
                    practice.read_anew()

    def _taken_to_place(self, of: Iterable[PracticeGuidance] | None) -> dict[str, PracticeGuidance]:
        """The trees still to place, or those of the practices read as of's are, taken off the trees still to place."""
        if of is None:
            pending, self._trees_to_place = self._trees_to_place, {}
            return pending
        readings = {id(practice.reading.in_graph) for practice in of}
        pending = {key: practice for key, practice in self._trees_to_place.items() if id(practice.reading.in_graph) in readings}
        for key in pending:
            del self._trees_to_place[key]
        return pending

    def _opened(self, practice: PracticeGuidance) -> PracticeGuidance:
        """practice, opened in the graph on the folder it last loaded the first time it is asked for: the practice whose
        reading it shares, for one that builds on another."""
        reader = practice.reading.in_graph.practice
        if reader.key in self.unrestored and self.restores is not None:
            self.restores([reader.key])
        if reader.key not in self.opened:
            self._open(reader, reader.reading.in_graph.source_root_path or self._graph.scope.folder)
        return practice

    def _open(self, practice: PracticeGuidance, root: Path | None) -> None:
        self.opened[practice.key] = practice
        practice.reading.in_graph.loading.open(root)

    def _close_all(self) -> None:
        """Forget every practice's nodes and edges, so a load reads them again from nothing."""
        self.opened = {}
        self.unrestored = set()
        self.edges_waiting.clear()
        for practice in self.held.values():
            practice.reading.in_graph.loading.close()

    def _let_go_of_all(self) -> None:
        """Forget every practice's nodes and edges for good, each node's ties to the others cut (``PracticeLoading.let_go``),
        as the graph holds a saved graph's nodes in their place, each made anew from its record: the nodes replaced are
        freed by reference counting as they go, while the graph is frozen out of the collector's reach, rather than wait
        for a whole walk of the heap (card 31d5f328a751)."""
        self.opened = {}
        self.unrestored = set()
        self.edges_waiting.clear()
        for practice in self.held.values():
            practice.reading.in_graph.loading.let_go()
