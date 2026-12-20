"""The facts that compare a node with the rest of Clean Engineering's graph, recorded once every node is read.

A rule reads a node's facts and compares them with its limit; it never works out across nodes what the graph already
holds. Each read records these facts after it has linked every class it holds, those read now and those a refresh kept,
from their saved facts and the graph's edges: a refresh records again over the whole practice each fact whose part
reads something the refresh changed, so a fact that depends on another file's imports stays right, and a graph read
back from its saved file holds them as saved."""

from __future__ import annotations

from functools import cached_property
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.progress import report_progress

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.reading.class_facts import (
    BuiltCollaborators,
    DomainExtensions,
    CopiedModels,
    PassThroughClasses,
    ServicesTakingDataBags,
)
from cdd_guidance.practices.clean_engineering.reading.production_classes import ProductionClasses
from cdd_guidance.practices.clean_engineering.reading.folder_facts import FolderImportCycles, ModuleImports, SiblingFanOut
from cdd_guidance.practices.clean_engineering.reading.module_exposure import ModuleExposure
from cdd_guidance.practices.clean_engineering.reading.public_routes import PublicRoutes, registered_in_this_process
from cdd_guidance.practices.clean_engineering.reading.operation_facts import BodyCopies, FailureMessages
from cdd_guidance.practices.clean_engineering.reading.card_drift import CardDrift
from cdd_guidance.practices.clean_engineering.reading.operation_verbs import VerbsForOneTarget
from cdd_guidance.practices.clean_engineering.reading.owned_dependencies import DependenciesToOwn
from cdd_guidance.practices.clean_engineering.reading.kept_bodies import KeptOperations, code_operations
from cdd_guidance.practices.clean_engineering.reading.passed_state import HANDS_DOWN, HandedDownParameters, ParameterEveryOperationTakes
from cdd_guidance.practices.clean_engineering.reading.same_bodies import SameBodies
from cdd_guidance.practices.clean_engineering.reading.second_registries import SecondRegistries

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_reach import ChangeSoFar

    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading


# The fact the practice's root keeps of the parts left to the next read that runs the rules, by name, saved with the
# graph so a check after a restart runs them: only a rule reads what they find, and the first body changed by hand after
# a start compared it with every body of the practice, 0.24 s of 0.62 s for 2,200 operations (card 5dcbb392c0a9). So are
# those an edit of a class changed what they read of (``ComparedFacts.left_after``), for the next read of any kind.
PARTS_WAITING = "compared_facts_waiting"


class ComparedFacts:
    """One recording of the compared facts over the practice the reading holds: its folders', its classes', and its
    operations'. After a refresh that read code files again, each part runs again only when what it reads changed
    (its *FactReads*), or a part run before it wrote a fact it reads; every other part gives the nodes read again the
    facts it wrote on the nodes of the same identities they replace, since it would find them again. A whole read, or
    a refresh of anything but code files the graph held, runs every part. A fact set on the practice's root, such as
    the imports of a script in no folder, counts among the facts the refresh changed, as on any node it held."""

    def __init__(self, reading: "GraphReading") -> None:
        self._reading = reading
        self._classes: ProductionClasses | None = None
        self._operations: list[Node] | None = None

    def record(self) -> None:
        report_progress("clean_engineering · compared facts")
        parts = self._parts(lambda: change)
        refreshed = self._reading.graph.build.change_so_far(self._reading.practice)
        change = self._change({fact for part, _made in parts for fact in part.reads.writes})
        waiting = self._waiting()
        written: set[str] = set()
        for part, made in parts:
            if refreshed is not None and part.reads.for_rules and self._leaves_to_next_check:
                if part.__name__ in waiting or self._runs(part.reads, change, written):
                    self._leave(part, refreshed, change)
                    waiting.add(part.__name__)
                else:
                    self._carry(part.reads, change)
                continue
            written |= self._recorded(part, made, change, written, part.__name__ in waiting)
            waiting.discard(part.__name__)
        self._keep_waiting(waiting)

    def waiting_recorded(self) -> None:
        """Record, in their order, the parts a read that ran no rule left waiting (``PARTS_WAITING``), now that the rules
        that read their facts are about to run: a run of the rules that reads no file, as each after a graph opened by
        names read its files, otherwise ran with none of them recorded, and found no copy at all (card e44671887e4f).
        Each compares only what changed since it last ran when it keeps the operations it compares (*KeptOperations*).
        Each part is taken off the waiting once recorded, so an after-edit check's step that a waiting call stops between
        parts (``GraphBuild.give_way_inside_step``) records only those left the next time."""
        waiting = self._waiting()
        if not waiting:
            return
        report_progress("clean_engineering · compared facts left to the rules")
        build = self._reading.graph.build
        for part, made in self._parts(lambda: build.change_so_far(self._reading.practice)):
            if part.__name__ in waiting:
                build.give_way_inside_step()
                made().record()
                waiting.discard(part.__name__)
                self._keep_waiting(waiting)

    def left_after(self, edited: "ChangeSoFar") -> None:
        """Leave to the next read each part that reads what edited, an edit of a class made on the graph itself, changed,
        or that wrote a fact the edit took off a node: that read finds the nodes as the edit left them, so nothing
        else tells it they changed (*EditedClasses*)."""
        reads = {part.__name__: part.reads for part, _made in self._parts(lambda: edited)}
        written = {fact for each in reads.values() for fact in each.writes}
        taken_off, edited.facts = edited.facts & written, edited.facts - written
        self._keep_waiting(self._waiting() | {name for name, each in reads.items() if each.writes & taken_off or each.reached_by(edited, set())})

    def _parts(self, change: "Callable[[], ChangeSoFar | None]") -> list[tuple[type, Callable[[], object]]]:
        """Each part, in the order they are recorded, with how it is made for the read change says what changed in."""
        in_graph = self._reading.in_graph
        return [
            (FolderImportCycles, lambda: FolderImportCycles(in_graph)),
            (ModuleImports, lambda: ModuleImports(in_graph)),
            (SiblingFanOut, lambda: SiblingFanOut(in_graph)),
            (ModuleExposure, lambda: ModuleExposure(in_graph, self.classes, PublicRoutes(registered_in_this_process()))),
            (ServicesTakingDataBags, lambda: ServicesTakingDataBags(self.classes)),
            (CopiedModels, lambda: CopiedModels(self.classes)),
            (PassThroughClasses, lambda: PassThroughClasses(self.classes)),
            (DomainExtensions, lambda: DomainExtensions(self.classes)),
            (BuiltCollaborators, lambda: BuiltCollaborators(self.classes)),
            (BodyCopies, lambda: BodyCopies(in_graph, self._kept_operations(BodyCopies), change() is None)),
            (FailureMessages, lambda: FailureMessages(in_graph, self.classes)),
            (DependenciesToOwn, lambda: DependenciesToOwn(self.classes)),
            (SameBodies, lambda: SameBodies(in_graph, self._kept_operations(SameBodies), change() is None)),
            (HandedDownParameters, lambda: HandedDownParameters(in_graph, self._kept_operations(HandedDownParameters, HANDS_DOWN), change() is None)),
            (ParameterEveryOperationTakes, lambda: ParameterEveryOperationTakes(self.classes)),
            (SecondRegistries, lambda: SecondRegistries(in_graph, self.classes)),
            (VerbsForOneTarget, lambda: VerbsForOneTarget(self.operations)),
            (CardDrift, lambda: CardDrift(in_graph)),
        ]

    def _recorded(self, part: type, made: "Callable[[], object]", change: "ChangeSoFar | None", written: set[str], waited: bool) -> frozenset[str]:
        """Run part, on the classes read again alone when nothing else it reads changed, when what it reads changed or
        it waited for this read; else give the nodes read again what it wrote on those they replace. Answers the facts
        it wrote that may differ from before."""
        reads = part.reads
        if not waited and change is not None and reads.reached_by_own_alone(change, written, self._set_in_place):
            reads.carry(change.pairs)
            made().record_on([now for _before, now in change.pairs if now.type == "OoadClass"])
            return self._changed(reads.writes, change)
        if waited or self._runs(reads, change, written):
            made().record()
            return reads.writes if change is None else self._changed(reads.writes, change)
        self._carry(reads, change)
        return frozenset()

    def _runs(self, reads: FactReads, change: "ChangeSoFar | None", written: set[str]) -> bool:
        """Whether a part that reads this has to run again over the whole practice."""
        return change is None or reads.reached_by(change, written) or (reads.texts and not self._reads_text_as_before())

    @property
    def _leaves_to_next_check(self) -> bool:
        """Whether a part whose facts only the rules read (``FactReads.for_rules``) is left to the next read that runs
        them: the refresh under way runs none, as one after a body changed by hand."""
        return not self._reading.graph.build.checking

    def _leave(self, part: type, refreshed: "ChangeSoFar", change: "ChangeSoFar | None") -> None:
        """Leave part to the next check: the nodes read again keep what it wrote on those they replace, and the
        operations it keeps note what changed since. When every part would run, as after a file went, it keeps none of
        them, so it compares every operation again then."""
        part.reads.carry(refreshed.pairs)
        if change is None:
            self._reading.kept_operations.pop(part, None)

    def _waiting(self) -> set[str]:
        """The names of the parts left to this read, or to a later one (``PARTS_WAITING``)."""
        root = self._reading.in_graph.root
        return set(root.get_fact(PARTS_WAITING)) if root.has_fact(PARTS_WAITING) else set()

    def _keep_waiting(self, waiting: set[str]) -> None:
        root = self._reading.in_graph.root
        if waiting:
            root.set_fact(PARTS_WAITING, sorted(waiting))
        else:
            root.forget_fact(PARTS_WAITING)

    def _carry(self, reads: FactReads, change: "ChangeSoFar") -> None:
        """Give each node read again the facts the part reads describes wrote on the node it replaces, and have a part
        that keeps the operations it compares keep those read again in their place (``KeptOperations.carried``), so it
        keeps none the refresh let go of (card 8ec20655334b)."""
        reads.carry(change.pairs)
        for part, kept in self._reading.kept_operations.items():
            if part.reads is reads:
                kept.carried(self._reading.in_graph, change.pairs)

    @cached_property
    def _set_in_place(self) -> frozenset[str]:
        """The facts the refresh set to another value on a node the graph held before it, before any part ran."""
        return self._reading.graph.build.facts_set_so_far(self._reading.practice)

    def _reads_text_as_before(self) -> bool:
        """Whether the files this refresh read again assign the collections they did, the one thing a part reads of the
        code files' text (*SecondRegistries*)."""
        return SecondRegistries.reads_text_as_before(self._reading, self._reading.in_graph.loading.from_root(self._reading.scope.named or []))

    @property
    def classes(self) -> ProductionClasses:
        """The production classes, read once for the parts that run."""
        if self._classes is None:
            self._classes = ProductionClasses(self._reading)
        return self._classes

    @property
    def operations(self) -> list[Node]:
        """The operations of the production code (``code_operations``), gathered once for the parts that run."""
        if self._operations is None:
            self._operations = code_operations(self._reading.in_graph)
        return self._operations

    def _kept_operations(self, part: type, edges_reader: str | None = None) -> KeptOperations:
        """What part, which compares operations with each other, keeps of them from one record to the next, kept on the
        reading, so a refresh compares again only the operations it changed (*KeptOperations*); with the name it takes
        the operations whose calls changed by, for a part that reads those again too."""
        return self._reading.kept_operations.setdefault(part, KeptOperations(part.__name__, edges_reader))

    def _changed(self, writes: frozenset[str], change: "ChangeSoFar") -> frozenset[str]:
        """The facts of writes a part just recorded that may differ from what the graph held before the refresh: each the
        refresh set to another value on a node held before, or that differs between a node read again and the one it
        replaces. A later part that reads only facts found again as they were has nothing new to read, as the module
        imports worked out again after a call to a class of the same module (card 2f5349326f11). When a node came or went
        with no node it replaces, every fact written counts, since nothing tells what it held before."""
        if change.types:
            return writes
        set_so_far = self._reading.graph.build.facts_set_so_far(self._reading.practice)
        return frozenset(fact for fact in writes if fact in set_so_far or any(before.data.get(fact) != now.data.get(fact) for before, now in change.pairs))

    def _change(self, written: set[str]) -> "ChangeSoFar | None":
        """What the refresh under way changed in the practice, the facts the parts write left out, since each part's own
        facts on a node read again are found again or carried; none when every part runs: on a whole read, or a
        refresh that names a file that is not a code file, a model document or a module card the graph held nodes of and is
        document, or the project's config, whose change a part may read past what its nodes hold. The files the refresh
        names are told apart by ``GraphReading.code_files_read_again``."""
        reading = self._reading
        change = reading.graph.build.change_so_far(reading.practice)
        if change is None:
            return None
        if reading.code_files_read_again(change, with_cards=True) is None:
            return None
        change.facts -= written
        return change
