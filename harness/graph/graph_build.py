"""GraphBuild, BuildTask and BuildStep: a graph's build, run in the process that holds the graph.

There is one graph, in the cdd server, with no helper process (cdr/0008): a build reads the working copy, refreshes the
files an action wrote, or runs the rules on what the graph holds, each a *BuildTask* its reads hand it.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.checked_texts import CHECKED_TEXTS
from harness.graph.document_links import LINKS, DocumentLinks
from harness.graph.file_lines import BuildReads
from harness.graph.links_owed import LinksOwed
from harness.graph.overlays_read import OverlaysRead
from harness.graph.earlier_reads import EarlierReads
from harness.graph.rule_reach import ChangeSoFar, RuleReach
from harness.graph.rules_not_run import EVERY_RULE_NOT_YET_RUN, RulesBatchNotYetRun, RulesLeft, RulesStepGivenWay
from harness.graph.saved_graph import SavedGraph
from harness.graph.settled_heap import SETTLED_HEAP
from harness.process.file_swap import FileSwap

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

_LOG = logging.getLogger(__name__)


# The fewest nodes a graph holds for the heap to be settled after it is built: a collection walking a graph the size of
# this repository's (some 11,000 story nodes) held an edit for half a second, and one of a spec's graph for nothing.
NODES_WORTH_SETTLING = 5000
# The most nodes refreshes read again, since the heap was last settled whole, before it is settled whole again: until
# then the heap is settled without walking it (``SettledHeap.settle_held``), and the replaced nodes wait to be freed.
NODES_REPLACED_WORTH_SETTLING = 20_000
# The fewest nodes a refresh in this process reads again for the heap to be settled after it: fewer leave so little
# outside the frozen graph that a collection walks it in milliseconds.
NODES_READ_AGAIN_WORTH_SETTLING = 1_000


class BuildStep(str, Enum):
    """What a build does with the graph it is given: read the working copy into it and run the rules (``read``); drop
    the nodes of the files in scope, read those files again, and run the rules (``refresh``); only run the rules on
    what it holds (``check``), as a graph read back from ``graph.json`` does; read the names alone, from the files in
    scope that hold them, and run no rule (``names``); read again, over the files in scope and dropping none of their
    nodes, the practices refreshes for edits left owing their links (``link``, *LinksOwed*), running no rule; or run the
    rules an after-edit check's read of the files in scope left not run, a step at a time, stopping before the next step
    while a call waits for the graph's reads (``rules``, *RulesLeft*).
    """

    NAMES = "names"
    READ = "read"
    REFRESH = "refresh"
    CHECK = "check"
    LINK = "link"
    RULES = "rules"


class CheckedFiles:
    """The files a validate checks after a refresh, each a file or folder from a practice's source root, and the file
    the nodes read from them are written to, as they save: the build that refreshes the graph writes it. For the check after an edit
    (edited_only) it holds the violations on those files' nodes alone, not every node a rule over the whole working copy
    found one on (*SavedFiles*)."""

    def __init__(self, paths: list[str], file: Path, edited_only: bool = False) -> None:
        self.paths = list(paths)
        self.file = Path(file)
        self.edited_only = edited_only

    def write(self, graph: Graph) -> None:
        """Write the nodes graph read from these files, the edges between them, and their violations: staged beside
        the file and swapped in (*FileSwap*), so a process that maps it as it reads it, as ``git diff`` does, never
        refuses the write. The text is the one written last for these files while the graph is unchanged since
        (*CheckedTexts*)."""
        FileSwap(self.file).write_text(CHECKED_TEXTS.text_of(graph, self.paths, self.edited_only))


class BuildTask:
    """What one build does: its step, then whether it saves the graph it built in its folder's ``graph.json`` (saves),
    the files a validate checks, whose nodes it writes for it (checked), whether it was asked for by a call the cdd
    server answers for a chat, and whether it
    runs the rules on what it read (checks). A view that shows no violations, such as the Story UI, reads without running
    them, so the rules run again only when a person asks, as a validate does."""

    def __init__(self, step: BuildStep, saves: bool = False, checked: CheckedFiles | None = None, checks: bool = True, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN, links_after: bool = False, rules_left: RulesLeft | None = None) -> None:
        self.step = BuildStep(step)
        self.saves = saves
        self.checked = checked
        self.checks = checks
        # What a refresh that runs the rules runs of what the graph's refreshes with none have not yet run (*RulesBatchNotYetRun*): every rule
        # not yet run; only those of the nodes read from the files it reads, as a check after an edit runs,
        # since the first check after a restart run every rule a catch-up not yet run and took 92 s (card 369967716e8d); or one
        # batch of a catch-up's running in the background (card c62eddea46ce).
        self.rules_batch = rules_batch
        # Whether a refresh reads again only the practices its files name, as one made for an edit on a graph opened by
        # names does, the practices that read after them owing their links until the edit answered (*LinksOwed*).
        self.links_after = links_after
        # The rules a rules step runs, and how far the steps before it went (*RulesLeft*); none for any other step.
        self.rules_left = rules_left

    def reading_again(self) -> BuildTask:
        """The task that reads again, with no rules to run, the files changed while this task built."""
        return BuildTask(BuildStep.REFRESH, checks=False, links_after=self.links_after)


class GraphBuild:
    """The build of one graph, which the graph makes once and keeps (``graph.build``): a read of the working copy or of
    the files being edited, a refresh of the files an action wrote, or a run of the rules on what the graph holds, each
    a *BuildTask* its reads hand it, each carried out in this process. It counts every change to what the graph holds
    (``revision``), so a reading that kept something worked out from the graph knows whether it still holds."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        # What was last told of each file read with bytes that are not UTF-8, by its path (``_tell_not_utf8``).
        self._not_utf8_told: dict[str, str] = {}
        # How many changes to what the graph holds were counted so far (``revision``).
        self._revision = 0
        # How many nodes builds replaced since the heap was last settled whole.
        self._replaced_since_settle = 0
        # How many nodes the last refresh carried out in this process dropped, to read them again.
        self._dropped = 0
        # What the last refresh carried out in this process changed (*RuleReach*); none after any other build.
        self._reach: RuleReach | None = None
        self._checking = False
        # How many changes to which nodes and edges the graph holds were counted, facts set on a node left out (``shape``).
        self._shape = 0
        # The overlays the last builds read, kept while the graph has not changed since (*OverlaysRead*).
        self._overlays_read = OverlaysRead()
        # The practices refreshes for edits left unread, whose links are made after the edit answers.
        self.links_owed = LinksOwed()
        # What the builds that ran no rules leave not run while an after-edit check reads its files (``rules_left_kept``).
        self._rules_left: RulesLeft | None = None
        # The rules stage a build of the rules step is running (``BuildStep.RULES``), whose read's change a reading asking
        # what the refresh changed is answered with (``change_so_far``); none outside one.
        self._rules_stage: RulesLeft | None = None

    def changed(self) -> None:
        """Count a change to what the graph holds, so the File nodes of files no practice reads, whose links may reach
        what changed, are read again."""
        self._shape += 1
        self.facts_changed()

    def facts_changed(self) -> None:
        """Count a change to a node's facts alone, as ``changed`` counts any change, leaving the nodes and edges the graph
        holds as they were (``shape``)."""
        self._revision += 1
        self.graph.documents.forget()

    def setting_fact(self, node: Node, key: str, held: object, fact: object) -> None:
        """Note, while a refresh's change is kept (*RuleReach*), that node is about to hold fact under key in place of
        held, so a reading that asks what the refresh changed so far (``change_so_far``) sees a fact changed on a node it
        kept."""
        reach = self._reach
        if reach is not None:
            reach.setting_fact(node, key, held, fact)

    @property
    def refreshing(self) -> bool:
        """Whether the build under way in this process is a refresh, whose reach notes what it changes (*RuleReach*)
        until the build is done."""
        return self._reach is not None

    def facts_may_be_set_on(self, node: Node) -> bool:
        """Whether the read under way may have set a fact on node, or on a node whose facts it answers as its own: always
        outside a refresh, which reads everything anew; within one, when its reach noted a fact set there (*RuleReach*
        ``facts_set_on``)."""
        return self._reach is None or self._reach.facts_set_on(node)

    def facts_set_so_far(self, practice: PracticeGuidance) -> frozenset[str]:
        """The names of the facts a reading set to another value on a node practice held before the refresh under way,
        so far (*RuleReach* ``facts_set_of``); none outside a refresh."""
        return self._reach.facts_set_of(practice) if self._reach is not None else frozenset()

    @property
    def checking(self) -> bool:
        """Whether the build under way runs the rules once it has read (``BuildTask.checks``): a reading that works out
        what only a rule reads, such as the measures of every file of a module, works it out then alone."""
        return self._checking

    def change_so_far(self, practice: PracticeGuidance) -> ChangeSoFar | None:
        """What the refresh under way changed in practice so far (*ChangeSoFar*); none for a whole read, which changes
        everything."""
        if self._reach is None:
            return None
        change = self._reach.so_far(practice)
        read = None if self._rules_stage is None else self._rules_stage.changed_in(practice.key)
        return change if read is None else read.followed_by(change)


    @contextmanager
    def rules_left_kept(self) -> Iterator[RulesLeft]:
        """Keep, in the rules left answered, what each build that runs no rule leaves not run while the block runs, as an
        after-edit check's read of its files does before its rules stage runs it (``BuildStep.RULES``)."""
        left = self._rules_left = RulesLeft()
        try:
            yield left
        finally:
            self._rules_left = None


    @property
    def revision(self) -> int:
        """How many changes to what the graph holds were counted so far: the same count later says nothing changed."""
        return self._revision

    @property
    def shape(self) -> int:
        """How many changes to which nodes and edges the graph holds, and where, were counted so far, a fact set on a node
        left out: the same count later says every node and edge is the one it was, so what was worked out from them by
        each node's identity still holds, as what the project's ways reach (*CodeReach*) does while the TDD overlay
        records on each operation whether a test reaches it."""
        return self._shape

    def run(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        """Carry task out on the graph's scope, from state when one is given, else from what the graph holds now, in
        this process: there is one graph, in the cdd server, with no helper process (card baf9af6cecfc), and a graph
        opened by names reads only the files a node opened names. A read of the whole working copy, and a refresh that
        read a good part of the graph again, settle the heap after it (*SettledHeap*), so the edits after it are never
        held by a collection walking the graph."""
        self._run_in_process(task, state)
        if task.step is BuildStep.READ:
            self.heap_settled()
        elif task.step is BuildStep.REFRESH and self._dropped >= NODES_READ_AGAIN_WORTH_SETTLING:
            self.heap_settled_unwalked(self._dropped)

    def heap_settled(self) -> None:
        """Settle the heap when the graph holds enough nodes that a collection walking them would hold an edit, as after
        a build or once a saved graph is held; a smaller graph, such as a spec's, is not worth the collection a settle
        makes."""
        if not self.worth_settling:
            return
        self._replaced_since_settle = 0
        SETTLED_HEAP.settle()

    @property
    def worth_settling(self) -> bool:
        """Whether the graph holds enough nodes that a collection walking them would hold an edit, so the heap is settled
        after it is built, and once it is let go of (``SettledHeap.settle``); a spec's graph is not worth the collection."""
        return sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values()) >= NODES_WORTH_SETTLING

    def heap_settled_unwalked(self, replaced: int) -> None:
        """Settle the heap without walking it (``SettledHeap.settle_held``) once the graph holds many new nodes: after
        they were restored from a saved graph with the collector paused, where a whole settle held the cdd server's
        interpreter for over a second (#210), or after a refresh in this process read them again, which otherwise left
        them to every full collection after it, over a million objects once the map's drawings changed on disk (card
        1fe90e0e984f). replaced, the nodes the graph held in their place, count towards the next whole settle, which
        frees them; once more were replaced than are worth keeping, the heap is settled whole here. A smaller graph is
        not settled, as ``heap_settled`` leaves it."""
        if self._replaced_since_settle >= NODES_REPLACED_WORTH_SETTLING:
            self.heap_settled()
            return
        if not self.worth_settling:
            return
        self._replaced_since_settle += replaced
        SETTLED_HEAP.settle_held()


    def _run_in_process(self, task: BuildTask, state: SavedGraph | None) -> None:
        with self.graph.files_waiting.read_here(is_heard=self.graph.files_waiting.graph is self.graph), BuildReads() as reads:
            self._build(task, state)
        self._tell_not_utf8(reads)


    def _tell_not_utf8(self, reads: BuildReads) -> None:
        """Tell the graph's chat of each file reads met with bytes that are not UTF-8, by its name and once for the bytes
        it holds: it is read with those bytes replaced, beside every other file, and nothing else would say so."""
        new = [str(each) for path, each in reads.not_utf8.items() if self._not_utf8_told.get(path) != str(each)]
        self._not_utf8_told |= {path: str(each) for path, each in reads.not_utf8.items()}
        if new:
            self.graph.failures_told.not_utf8(new)


    def _build(self, task: BuildTask, state: SavedGraph | None) -> None:
        """Carry task out in this process, from state when one is given, else from what the graph holds now."""
        if state is not None:
            self._hold(state)
        self._checking = task.checks
        try:
            self._carry_out(task)
            self._finish(task)
        finally:
            self._checking = False
            self._reach_let_go()

    def _reach_let_go(self) -> None:
        """Let go of the reach of the refresh just built, and have each open practice settle the places it keeps
        (``PlacesHeld.settle``) and what its reading keeps for its next read (``PracticeReading.refresh_ends``), so none
        keeps the nodes the refresh let go of once it is done: kept until the next build, the reach's nodes from before
        and the places' nodes let go of kept the 26,000 nodes a refresh of 360 files replaced, and the 380,000 edges they
        reach, about 270 MB, alive (card d8e1a081e014), and Clean Engineering's kept operations 11,000
        to 13,000 more (card 8ec20655334b)."""
        if self._reach is None:
            return
        self._reach = None
        for practice in self.graph.practices.opened.values():
            practice.reading.in_graph.places.settle()
            practice.reading.refresh_ends()

    def _hold(self, saved: SavedGraph) -> None:
        self.graph.practices.hold(saved)

    def _finish(self, task: BuildTask) -> None:
        """Save the graph built when task saves it, and write the checked files' nodes when it checks any. The saved
        graph.json is only a copy of what the build holds, so a save the file refuses, as Windows refuses the swap while
        another process holds the file open, or another holder keeps its lock past the wait (*JsonFileBusy*), is said in
        the log and the build kept, left to be saved before the file is read or as the process ends (*PutOffSave*), so
        the next save writes it (GitHub #194, where each refused save threw away a whole build and the next call built it
        all again; card 09397f680bfb, where nothing then marked the file as behind)."""
        self._saved(task)
        if task.checked is not None:
            task.checked.write(self.graph)

    def _saved(self, task: BuildTask) -> None:
        """Save the graph when task saves it. A save that wrote the file leaves no save of the graph waiting
        (*PutOffSave*), so the server does not write the whole graph again before the file is next read or as it ends
        (card c72051e28691); the build holds the graph's reads, so no change comes between the save and that."""
        if not task.saves:
            return
        report_progress("Saving the graph")
        saving = self.graph.reads.saving
        try:
            saved = self.graph.save_json()
        except OSError as refused:
            _LOG.warning("the graph built is kept, saved nowhere until the next save: %s", refused)
            saving.add()
            return
        if saved.path:
            saving.written()


    def _carry_out(self, task: BuildTask) -> None:
        """Run step on what the graph holds, in this process. A read fills the open practices from the working copy;
        a refresh first drops the nodes read from the files in scope, reads again only the practices those files can
        change, or every practice for a file that is gone (``_read_again``), then checks the node rules again only on the nodes its change reaches (*RuleReach*),
        and a rule over a whole practice everywhere when the change reaches the facts it reads, since such a rule can
        change its finding on a node no file in scope holds. A read rebuilds each practice's tree, a refresh only the
        trees of the practices its change reached. A working copy's edges are the ones its practices read; its parsed
        objects never add schema edges of their own. A check only runs the rules on what the graph holds. A tree still to
        place is placed when a reader first reads a node's place in it (``Node.parent``), never all of them first: the
        first refresh after a start placed every practice's tree, about 2 s on this repository, though it read none of
        them (card 2f5349326f11). A step that checks nothing (checks off) reads and runs no rule; a refresh runs of what the
        rules have not yet run what rules_batch says (*RulesBatchNotYetRun*). A refresh made for an edit on a graph opened
        by names (``links_after``) reads only the practices its files name, and the practices that read after them owe
        their links (*LinksOwed*), which a link step reads again over the same files, dropping nothing."""
        step = task.step
        since = self.revision
        self.changed()
        self._reach = None
        if step is BuildStep.CHECK:
            self._check()
            return
        if step is BuildStep.RULES:
            self._rules_left_run(task.rules_left, since)
            return
        self.graph.schema_edges.syncs = False
        if step in (BuildStep.NAMES, BuildStep.READ):
            # Every practice is read again, so none owes its links any more.
            self.links_owed.dropped()
        if step is BuildStep.NAMES:
            self._read_names()
            return
        reach = None
        read = None
        files = self.graph.scope.named or []
        self._overlays_read.build_began(since, reads_files=step is not BuildStep.REFRESH or bool(files))
        if step is BuildStep.REFRESH:
            reach = self._reach = RuleReach(self.graph)
            for practice in self.graph.practices.opened.values():
                practice.reading.refresh_begins(files)
            read = self._read_again(files, self._forget(files), task.links_after)
        elif step is BuildStep.LINK:
            reach = self._reach = RuleReach(self.graph)
            read = self._owed_read_again(files)
        self._read_working_copy(reach, read, task.checks, task.rules_batch)
        if read is not None:
            self.links_owed.owe([practice.key for practice in read.owed], files)
        opened = self.graph.practices.opened.values()
        self.graph.practices.rebuild_trees(None if reach is None else [practice for practice in opened if reach.changes(practice)])

    def _read_names(self) -> None:
        """Read into each open practice the names its first read holds (``PracticeReading.read_names``), each practice
        after those it reads after, then place every tree."""
        practices = self._in_reading_order()
        for practice in practices:
            practice.reading.in_graph.offer_node_types(practice.reading.node_types)
            practice.reading.read_names()
        for practice in practices:
            practice.reading.in_graph.put_in_source_order()
        self._offer_overlay_types()
        self.graph.practices.rebuild_trees(None)

    def forget(self, files: list[Path]) -> None:
        """Drop the nodes read from files, each absolute, and every edge joining one of them, reading nothing in their
        place, as a graph opened by names from its saved graph does with a file changed since that holds no part of the
        hierarchy: the file is read again when a node of it is opened. The trees of the practices that lost a node are
        placed again."""
        self.changed()
        self.graph.practices.rebuild_trees(list(self._forget(files)))

    def _forget(self, files: list[Path]) -> set[PracticeGuidance]:
        """Drop the nodes read from files in every open practice, and every edge that joins one of them, so a refresh
        reads those files again from nothing; each node kept at the other end of such an edge is noted on its practice,
        whose links from it are worked out again. Answer the practices whose reading made what was dropped: each that
        dropped a node, and each whose own edges, other than the links between files (*DocumentLinks*, which links every
        practice again), lost one."""
        opened = self.graph.practices.opened.values()
        dropped: set[int] = set()
        changed: set[PracticeGuidance] = set()
        for practice in opened:
            forgotten = practice.reading.in_graph.loading.forget_files(files)
            if forgotten:
                changed.add(practice)
            dropped |= forgotten
        self._dropped = len(dropped)
        lost: list[tuple[Node, Edge]] = []
        for practice in opened:
            # An edge from a node the refresh keeps into a node of a practice that carries edges stays, to be led to the
            # node read again under its identity (``_carried``).
            kept = practice.reading.in_graph.edge_index.drop_touching_where(dropped, lambda edge: not self._carried(practice, edge, dropped))
            if any(edge.kind != LINKS and not self._made_by_a_later_reader(practice, edge, dropped) for edge in kept):
                changed.add(practice)
            lost.extend((end, edge) for edge in kept for end in (edge.parent, edge.child) if id(end) not in dropped and end.practice is not None and not self._linked_from_its_parent(practice, edge, dropped))
        for end, edge in lost:
            holder = self.graph.practices.opened.get(end.practice.key)
            if holder is not None:
                holder.reading.in_graph.loading.lost_edge(end, edge)
        return changed

    def _carried(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's, leads from a node the refresh kept to a node it dropped of a practice that
        leads such edges to the node read again under the same identity (``carries_edges``), or from a node it dropped of
        such a practice to a node it kept, of a kind the kept node's side links (``linked_from_child_kinds``); if so, the
        edge stays where it is, the dropped node's practice keeps it to lead on, and the kept node loses it only when no
        node holds that identity then."""
        parent, child = edge.parent, edge.child
        if parent.practice is None or child.practice is None or (id(parent) in dropped) == (id(child) in dropped):
            return False
        if id(child) in dropped:
            if not child.practice.reading.carries_edges:
                return False
            child.practice.reading.in_graph.loading.carry(practice, edge)
            return True
        reading = parent.practice.reading
        if not reading.carries_edges or edge.kind not in reading.linked_from_child_kinds:
            return False
        reading.in_graph.loading.carry(practice, edge, from_parent=True)
        return True

    def _linked_from_its_parent(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's that the refresh dropped, leads from a node it dropped to a node it kept, of a
        kind linked from the file of the edge's parent, which the refresh reads again, so the kept child's file has
        nothing to link again: a document's links (*DocumentLinks*), which the refreshed file draws again, whatever
        practices they join, or a kind practice links between its own nodes (``linked_from_parent_kinds``). A call into
        graph.py from a refreshed file linked graph.py again, about a second for each much-used file it called, and a
        story map edited by hand linked again every step of the 108 story files it links, about 3 s (card 2f5349326f11)."""
        parent, child = edge.parent, edge.child
        if id(parent) not in dropped or id(child) in dropped:
            return False
        if edge.kind == LINKS:
            return True
        return edge.kind in practice.reading.linked_from_parent_kinds and parent.practice is practice and child.practice is practice

    def _made_by_a_later_reader(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's that a refresh dropped, was made by the practice of its dropped end, which
        reads after practice: a practice links its nodes to those of the practices it reads after, which are read by
        then, as Stories links an epic to the modules its steps reach, so that practice, read again, makes it again."""
        ends = [end for end in (edge.parent, edge.child) if id(end) in dropped and end.practice is not None and end.practice is not practice]
        return bool(ends) and all(type(practice) in end.practice.reading.reads_after for end in ends)

    def _read_again(self, files: list[Path], changed: set[PracticeGuidance], links_after: bool = False) -> PracticesReadAgain:
        """The open practices a refresh of files reads again, in reading order: each whose reading made what the refresh
        dropped (changed), each that may read one of files (``PracticeReading.may_read``), and each that reads after one
        of those, whose links to it are worked out again. Every other practice keeps what it holds, since its read would
        give it again: a refresh of a story map runs none of Clean Engineering's passes over every class (Ripple-3), and
        a render of a drawio file never links all its code again (#127). A file that is gone reaches the practices that
        may read a file of its name and place, as each tells by name alone (a practice that cannot tell says it may), so
        a story test deleted since a restarted server's graph was saved reads no code again (card b9893a823107); a
        practice may have read it into the facts of a node of another file, as a module's facts name the code files in
        its folder, and such a practice reads a file of that name. A folder that is gone reaches every practice, since
        what was under it is no longer there to name. With links_after, only the practices named are read, and the
        others owe their links (``PracticesReadAgain.owed``)."""
        ordered = self._in_reading_order()
        if any(not Path(path).exists() and not Path(path).suffix for path in files):
            return PracticesReadAgain(ordered, set(ordered))
        read: list[PracticeGuidance] = []
        named: set[PracticeGuidance] = set()
        for practice in ordered:
            earlier = (self.graph.practices.loaded(kind) for kind in practice.reading.reads_after)
            if practice in changed or practice.reading.may_read(files):
                named.add(practice)
                read.append(practice)
            elif any(found in read for found in earlier if found is not None):
                read.append(practice)
        return PracticesReadAgain(read, named, links_after)

    def _owed_read_again(self, files: list[Path]) -> PracticesReadAgain:
        """The practices that owe their links (*LinksOwed*), taken from it, in reading order, each read again over files,
        which a refresh read for an edit: each begins a refresh of files, as it would have in that refresh, but none of
        their nodes is dropped, since the refresh read them."""
        owed = set(self.links_owed.taken())
        read = [practice for practice in self._in_reading_order() if practice.key in owed]
        for practice in read:
            practice.reading.refresh_begins(files)
        return PracticesReadAgain(read, set(read))

    def _in_reading_order(self) -> list[PracticeGuidance]:
        """The open practices, each after the practices it reads while it reads its own."""
        opened = self.graph.practices.opened
        ordered: list[PracticeGuidance] = []

        def place(practice: PracticeGuidance) -> None:
            if practice in ordered:
                return
            for earlier_kind in practice.reading.reads_after:
                earlier = self.graph.practices.loaded(earlier_kind)
                if earlier is not None:
                    place(earlier)
            ordered.append(practice)

        for practice in list(opened.values()):
            place(practice)
        return ordered

    def _check(self, reach: RuleReach | None = None, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN) -> None:
        """Put every open practice's nodes in source order, as a fresh build reads them, and run its graph rules: a rule
        that reports the first of two nodes then reports the same node whichever build read them. After a refresh, the
        node rules run again only on the nodes its change reached, and the checks over a whole practice only when it
        reached what they read. It runs of what the rules have not yet run what rules_batch says (*RulesBatchNotYetRun*)."""
        opened = self.graph.practices.opened.values()
        for practice in opened:
            practice.reading.in_graph.put_in_source_order()
        for practice in opened:
            practice.reading.in_graph.rule_run.check(reach, rules_batch)

    def _read_working_copy(self, reach: RuleReach | None = None, read: PracticesReadAgain | None = None, checks: bool = True, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN) -> None:
        """Read every open practice from the loaded folder, each after the practices it reads while it reads its own,
        or only those of read, as a refresh names them; link them once all are read, and the markdown files they read
        to the files those link to (*DocumentLinks*); put every practice's nodes in source order, so an overlay that
        records a fact from the first of several nodes, such as a spec's subject, records the one a fresh build and a
        refresh both hold first; add the applied overlays' nodes, and when it checks the supplements' overlays, which
        record only what their rules read; then run every practice's rules, when it checks."""
        graph = self.graph
        if graph.scope.folder is None:
            return
        practices = self._in_reading_order()
        # A supplement's overlay records only what its rules read, worked out over the whole graph, so a read that runs no
        # rule, as an edit's read of its own file, leaves it for the next read that does.
        supplements = graph.applied_patterns.supplement_overlays_of(practices) if checks else []
        overlays = [*graph.applied_patterns.graph_overlays, *supplements]
        if read is None:
            for practice in practices:
                practice.reading.read()
        else:
            read.read(reach, frozenset(fact for overlay in overlays for fact in overlay.writes_facts))
        # A practice that left edges to lead on, as one whose read does not lead them itself, leads them now, so no edge
        # keeps leading to a node the refresh dropped.
        for practice in practices:
            if practice.reading.in_graph.loading.carries:
                practice.reading.in_graph.loading.carry_edges()
        DocumentLinks(graph, practices).link()
        for practice in practices:
            practice.reading.in_graph.put_in_source_order()
        for overlay in self._overlays_read.left_to_read(overlays):
            overlay.read(graph)
        self._overlays_read.read(overlays, self.revision)
        self._offer_overlay_types()
        if checks:
            self._check(reach, rules_batch)
        elif reach is not None:
            for practice in graph.practices.opened.values():
                checks_left, nodes_left = practice.reading.in_graph.rule_run.keep_rules_not_run(reach)
                if self._rules_left is not None:
                    self._rules_left.add(practice.key, checks_left, nodes_left)
                    self._rules_left.changed(practice.key, reach.so_far(practice))

    def _rules_left_run(self, left: RulesLeft, since: int) -> None:
        """Run the rules left (*RulesLeft*) a step at a time, from the step the build before stopped at: each supplement
        overlay the read did not read, since a supplement's overlay records only what its rules read, then each
        practice's rules on what the read left not run and the nodes read from the files in scope. Before each step but
        the first of the build, a call waiting for the graph's reads stops it (``GraphReads.must_give_way``), so the call
        waits out one step, not the whole check; the reads give way, and the next build takes the steps left."""
        graph = self.graph
        practices = self._in_reading_order()
        self._reach = reach = RuleReach(graph)
        # The supplements' overlays record facts over the whole graph, which every build reading files reads again.
        self._overlays_read.build_began(since, reads_files=True)
        self._rules_stage = left
        try:
            self._rules_steps_taken(practices, reach, left)
        finally:
            self._rules_stage = None
            self._reached_kept(practices, reach, left)

    def _rules_steps_taken(self, practices: list[PracticeGuidance], reach: RuleReach, left: RulesLeft) -> None:
        """Take the steps of the rules stage left, from the step the build before stopped at, stopping before each but
        the first while a call waits for the graph's reads (``_rules_left_run``)."""
        graph = self.graph
        steps = 0
        for overlay in graph.applied_patterns.supplement_overlays_of(practices)[left.overlays_read:]:
            if steps and graph.reads.must_give_way:
                return
            overlay.read(graph)
            left.overlays_read += 1
            steps += 1
        self._offer_overlay_types()
        for practice in practices:
            if left.has_run(practice.key):
                continue
            if steps and graph.reads.must_give_way:
                return
            if not self._practice_step_taken(practice, reach, left):
                return
            steps += 1
        left.finished = True

    def _practice_step_taken(self, practice: PracticeGuidance, reach: RuleReach, left: RulesLeft) -> bool:
        """Run practice's rules left as one step of the stage, and answer whether they all ran: a call that comes to wait
        for the graph's reads while they run stops them part way (``give_way_inside_step``), leaving them not run for
        the next build. A step that began with a call already waiting runs whole, so the stage moves on."""
        left.step_may_stop = not self.graph.reads.must_give_way
        try:
            practice.reading.in_graph.rule_run.check(reach, left.batch_of(practice.key))
        except RulesStepGivenWay:
            return False
        finally:
            left.step_may_stop = False
        left.ran(practice.key)
        return True

    def give_way_inside_step(self) -> None:
        """Stop the step of an after-edit check's rules stage under way (*RulesStepGivenWay*) once a call waits for the
        graph's reads that was not waiting when the step began, as a node edit made right after a hand edit does: it
        then waits out none of the practice's rules. A practice's rule run asks this between the rules it runs and the
        nodes it checks; outside a rules stage, or in a step that began with a call waiting, it does nothing."""
        stage = self._rules_stage
        if stage is not None and stage.step_may_stop and self.graph.reads.must_give_way:
            raise RulesStepGivenWay()

    def _reached_kept(self, practices: list[PracticeGuidance], reach: RuleReach, left: RulesLeft) -> None:
        """Keep in left what a build of the rules stage changed in each practice whose rules it did not run, as the
        facts a supplement overlay records, and what that change reached, for the build that runs them: a supplement's
        overlay changes the facts a rule reads, and in one build that read the files and ran the rules the reach saw it
        (*RuleReach*). Those reached are owed until then (``PracticeRuleRun.keep_rules_not_run``)."""
        for practice in practices:
            if left.has_run(practice.key):
                continue
            left.changed(practice.key, reach.so_far(practice))
            checks_left, nodes_left = practice.reading.in_graph.rule_run.keep_rules_not_run(reach)
            left.add(practice.key, checks_left, nodes_left)

    def _offer_overlay_types(self) -> None:
        """Offer the overlay schemas' node and relationship types in the filter lists before rules run."""
        for practice in self.graph.practices.opened.values():
            overlays = list(self.graph.applied_patterns.overlays_for(practice))
            if overlays:
                practice.reading.in_graph.rule_run.offer_overlay_types(overlays)


def answers_a_chat() -> bool:
    """Whether the call being answered on this thread is a chat's, which the cdd server marks as it answers it."""
    call = CALLS_BEING_ANSWERED.current
    return call is not None and call.request.answers_a_chat


class PracticesReadAgain:
    """The open practices a refresh reads again, in reading order (``GraphBuild._read_again``), and those among them its
    files name: each whose reading made what the refresh dropped, or that may read one of its files. The others are
    read again only because they read after one of those, to work their links to it out again; such a practice keeps
    what it holds when each practice it reads after that was read again changed nothing it reads (``_left_as_it_was``):
    a comment added to a code file read Stories, DDD and BDD again over every story, term and spec, most of a second,
    to link each again as it was (card 2f5349326f11)."""

    def __init__(self, practices: list[PracticeGuidance], named: set[PracticeGuidance], links_after: bool = False) -> None:
        self.practices = practices
        self.named = named
        # Whether only the practices named are read, those it would read for their links owing them (*LinksOwed*).
        self.links_after = links_after
        # The practices this read left owing their links.
        self.owed: list[PracticeGuidance] = []

    def read(self, reach: RuleReach | None, overlay_facts: frozenset[str]) -> None:
        """Read each practice again, but one read only for those it reads after, when none of them changed; the facts
        the graph's overlays write once every practice has read (overlay_facts) are not counted as changed. When the
        links come after, a practice read only for its links is not read, and owes them, as does every practice that
        reads after one that owes them."""
        read: list[PracticeGuidance] = []
        for practice in self.practices:
            if practice in self.named:
                practice.reading.read()
                read.append(practice)
            elif reach is None or not self._left_as_it_was(practice, reach, read, overlay_facts) or self._reads_after_owed(practice):
                self._read_or_owed(practice, read)

    def _read_or_owed(self, practice: PracticeGuidance, read: list[PracticeGuidance]) -> None:
        """Read practice again for its links, or note that it owes them when the links come after."""
        if self.links_after:
            self.owed.append(practice)
            return
        practice.reading.read()
        read.append(practice)

    def _reads_after_owed(self, practice: PracticeGuidance) -> bool:
        """Whether practice reads after a practice that owes its links, so its own links to it wait with them."""
        return any(type(owing) in practice.reading.reads_after for owing in self.owed)

    def _left_as_it_was(self, practice: PracticeGuidance, reach: RuleReach, read: list[PracticeGuidance], overlay_facts: frozenset[str]) -> bool:
        """Whether the refresh changed nothing practice reads of each practice it reads after that was read again, as
        practice declares what it reads there (``PracticeReading.reads_of_earlier``, *EarlierReads*): what practice links
        to it is then what it linked, so its read would give it again. An edge between the two practices' nodes that came
        or went, as one practice links to a node of the other that the refresh dropped and no practice carries to the node
        read again, is made by practice's read, so it reads again (card 2f5349326f11)."""
        if reach.facts_set_in(practice):
            # A reading set a fact on a node of practice, or on one whose facts a node of practice answers as its own, as
            # a DDD building block held as a plain node answers its class's: practice's read renews them.
            return False
        declared = practice.reading.reads_of_earlier
        for kind in practice.reading.reads_after:
            found = practice.reading.graph.practices.loaded(kind)
            if found not in read:
                continue
            reads = declared.get(kind) or EarlierReads.every()
            if reach.joins_between(practice, found) or reads.changed_by(reach.so_far(found), overlay_facts) or reads.reads_any(found.reading.facts_changed_in_meaning()):
                return False
        return True
