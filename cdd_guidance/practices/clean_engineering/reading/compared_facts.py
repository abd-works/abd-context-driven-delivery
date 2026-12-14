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
        in_graph = self._reading.in_graph
        parts: list[tuple[FactReads, Callable[[], object]]] = [
            (FolderImportCycles.reads, lambda: FolderImportCycles(in_graph)),
            (ModuleImports.reads, lambda: ModuleImports(in_graph)),
            (SiblingFanOut.reads, lambda: SiblingFanOut(in_graph)),
            (ModuleExposure.reads, lambda: ModuleExposure(in_graph, self.classes, PublicRoutes(registered_in_this_process()))),
            (ServicesTakingDataBags.reads, lambda: ServicesTakingDataBags(self.classes)),
            (CopiedModels.reads, lambda: CopiedModels(self.classes)),
            (PassThroughClasses.reads, lambda: PassThroughClasses(self.classes)),
            (DomainExtensions.reads, lambda: DomainExtensions(self.classes)),
            (BuiltCollaborators.reads, lambda: BuiltCollaborators(self.classes)),
            (BodyCopies.reads, lambda: BodyCopies(in_graph, self._kept_operations(BodyCopies), change is None)),
            (FailureMessages.reads, lambda: FailureMessages(in_graph, self.classes)),
            (DependenciesToOwn.reads, lambda: DependenciesToOwn(self.classes)),
            (SameBodies.reads, lambda: SameBodies(in_graph, self._kept_operations(SameBodies), change is None)),
            (HandedDownParameters.reads, lambda: HandedDownParameters(in_graph, self._kept_operations(HandedDownParameters, HANDS_DOWN), change is None)),
            (ParameterEveryOperationTakes.reads, lambda: ParameterEveryOperationTakes(self.classes)),
            (SecondRegistries.reads, lambda: SecondRegistries(in_graph, self.classes)),
            (VerbsForOneTarget.reads, lambda: VerbsForOneTarget(self.operations)),
            (CardDrift.reads, lambda: CardDrift(in_graph)),
        ]
        change = self._change({fact for reads, _made in parts for fact in reads.writes})
        written: set[str] = set()
        for reads, made in parts:
            if change is not None and reads.reached_by_own_alone(change, written, self._set_in_place):
                reads.carry(change.pairs)
                made().record_on([now for _before, now in change.pairs if now.type == "OoadClass"])
                written |= self._changed(reads.writes, change)
            elif change is None or reads.reached_by(change, written) or (reads.texts and not self._reads_text_as_before()):
                made().record()
                written |= reads.writes if change is None else self._changed(reads.writes, change)
            else:
                self._carry(reads, change)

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
        refresh that names a file that is not a code file the graph held nodes of and is still there, such as a model
        document, a module card or the project's config, whose change a part may read past what its nodes hold; and a
        refresh that warms the caches a later check reads with (``GraphBuild.warming``), as a start's warm reads a file
        again unchanged: with every part carried, the first body edit after a start compared every operation with each
        part's kept answers empty, 1.8 s against 0.45 s for the one after (card 2f5349326f11). The files the refresh
        names are told apart by ``GraphReading.code_files_read_again``."""
        reading = self._reading
        build = reading.graph.build
        change = build.change_so_far(reading.practice)
        if change is None or build.warming:
            return None
        if reading.code_files_read_again(change) is None:
            return None
        change.facts -= written
        return change
