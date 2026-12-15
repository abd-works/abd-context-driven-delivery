"""RelinkedSpecs. The spec files whose observations a refresh links again: each spec it read again; each spec holding a
block that lost an edge to a node the refresh dropped, since what it drove there is a new node now; each spec whose
observations may reach other code now: one naming a class or a module function Clean Engineering's refresh declared a
different number of times, or one whose observation drove, or looked up and missed, a member of a changed name on a
class related to one declaring it (``ChangedDeclarations``); and each spec holding, or naming, test
support whose calls the refresh may have changed: a member of test code read again, or one Clean Engineering linked
again that now calls other members than it did, or one that calls such a member, however many helpers away, since an observation drives the code through what its helpers
call. A helper written in a spec is that spec's own, so the spec holding it is linked again, never every spec that
uses a word of its name. A whole read links every spec. Every other spec keeps the links the graph holds, so a
refresh of one file links a handful of specs, not every spec the graph holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model import CONSTRUCTOR_NAMES, MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.relinked_files import LOOKED_UP_UNREACHED_FACT, ClassLineage, RelinkedFiles, names_in

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading


class RelinkedSpecs:
    """The spec files a read links, worked out once for the read."""

    def __init__(self, bdd: "PracticeReading", clean: "PracticeReading") -> None:
        self._files: set[str] | None = None
        in_graph = bdd.in_graph
        read_now = in_graph.nodes_read_now()
        relinked = RelinkedFiles(clean)
        if len(read_now) == len(in_graph.nodes()) or not relinked.is_partial:
            return
        specs = {node.source.file for node in in_graph.nodes("Spec") if node.source.file}
        read = {node.source.file for node in read_now if node.source.file}
        support = self._support_reached(bdd, clean)
        declared = relinked.declarations
        apart = [node for node in support if node.source.file not in specs]
        text_of = clean.code_index.answers.text_of
        named = {file for file in specs - read if declared is not None and declared.are_named_in(file, text_of(file))}
        self._files = (
            read | (in_graph.loading.unlinked_files & specs) | ({node.source.file for node in support} & specs) | named
            | self._reaching_other_code(bdd, relinked) | self._naming(clean, apart, specs - read) | self._looking_up(bdd, clean, apart)
        )

    def _naming(self, clean: "PracticeReading", support: list[Node], specs: set[str]) -> set[str]:
        """Those of specs that write the name of a function of support, members of test code apart from the specs, or of
        a class whose constructor is one, where their imports or folder lead to the file declaring it."""
        declaring: dict[str, set[str]] = {}
        for member in support:
            owner = member.get_fact("owner")
            name = member.name if owner in (None, "", MODULE_FUNCTION_HOLDER) else owner if member.name in CONSTRUCTOR_NAMES else None
            if name:
                declaring.setdefault(str(name), set()).add(member.source.file)
        if not declaring:
            return set()
        index, names = clean.code_index, set(declaring)
        return {file for file in specs if any(index.file(file).may_mean_one_of(name, declaring[name]) for name in names_in(index.answers.text_of(file), names))}

    def _looking_up(self, bdd: "PracticeReading", clean: "PracticeReading", support: list[Node]) -> set[str]:
        """The specs one of whose observations looked up a member of support, members of test code apart from the specs,
        on its class or on one related to it: an observation keeps what it looks up on test support, which is no code
        it drives (``_SpecLinks``). The word alone says nothing: `write` and `read` are in most specs, and opening a
        folder with one mock linked 68 specs of other folders again (card 300fb6bcbc31)."""
        owners: dict[str, set[str]] = {}
        for member in support:
            owner = member.get_fact("owner")
            if owner not in (None, "", MODULE_FUNCTION_HOLDER):
                owners.setdefault(str(owner), set()).add(member.name)
        if not owners:
            return set()
        lineage = ClassLineage(clean)
        looked_up = {f"{holder}.{name}" for owner, names in owners.items() for holder in lineage.related_to({owner}) for name in names}
        return {node.source.file for node in bdd.in_graph.nodes("Observation") if node.source.file and not looked_up.isdisjoint(node.data.get(LOOKED_UP_UNREACHED_FACT) or ())}

    def _reaching_other_code(self, bdd: "PracticeReading", relinked: RelinkedFiles) -> set[str]:
        """The specs one of whose observations drove, or looked up and missed, a member of a name Clean Engineering's
        refresh declared on a class related to one declaring it before or now, so it may drive other code now."""
        declared = relinked.declarations
        if declared is None:
            return set()
        return {
            node.source.file
            for node in bdd.in_graph.nodes("Observation")
            if node.source.file
            and declared.changes_reach(node.data.get(LOOKED_UP_UNREACHED_FACT), [edge.child for edge in node.graph.edges.from_parent("invokes", node)])
        }

    def _support_reached(self, bdd: "PracticeReading", clean: "PracticeReading") -> list[Node]:
        """The members of test code whose calls the refresh changed: each Clean Engineering linked again, read again or
        not, that now calls other members than it, or the member of its identity before the refresh, did
        (``calls_changed``); and every member of test code that calls one of them, directly or through other test code.
        A spec holding one is linked again itself, and a spec naming one of support kept apart from the specs is too,
        since what an observation drives through it may have changed. Test support that calls what it called before
        drives what it drove before, so the many specs naming a common helper are not linked again for a refresh that
        left the helper's calls alone, even when it read the helper's file again: taking every member of a helper file
        read again, `__init__` among them, linked again 1,151 of 1,153 specs for a refresh of 50 files (card
        f872a04f3ef5)."""
        is_support = bdd.test_code.is_test_code
        members = [node for node in clean.calls_changed or [] if is_support(node.source.file)]
        callers: dict[int, list[Node]] = {}
        for edge in clean.in_graph.edge_index.of("invokes"):
            if edge.parent.source.file and is_support(edge.parent.source.file):
                callers.setdefault(id(edge.child), []).append(edge.parent)
        found = {id(node): node for node in members}
        waiting = list(found.values())
        while waiting:
            for caller in callers.get(id(waiting.pop()), []):
                if id(caller) not in found:
                    found[id(caller)] = caller
                    waiting.append(caller)
        return list(found.values())

    def links(self, file: str) -> bool:
        """Whether the read links the observations of file: every spec on a whole read."""
        return self._files is None or file in self._files

    @property
    def is_partial(self) -> bool:
        """Whether the read links only some specs, as a refresh does, so their blocks keep the edges they had until it
        drops them."""
        return self._files is not None
