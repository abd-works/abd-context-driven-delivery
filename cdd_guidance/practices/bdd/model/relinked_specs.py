"""RelinkedSpecs. The spec files whose observations a refresh links again: each spec it read again; each spec holding a
block that lost an edge to a node the refresh dropped, since what it drove there is a new node now; each spec naming
what Clean Engineering's refresh changed (``RelinkedFiles.changed_names``); and each spec naming test support whose
calls the refresh may have changed: a member of test code in a file Clean Engineering links again, or one that calls
such a member, however many helpers away, since an observation drives the code through what its helpers call. A whole
read links every spec. Every other spec keeps the links the graph holds, so a refresh of one file links a handful of
specs, not every spec the graph holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.relinked_files import RelinkedFiles, names_any

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# The kinds of member test support declares, whose calls an observation follows.
_MEMBER_TYPES = ("Operation", "Property")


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
        names = relinked.changed_names | self._support_names(bdd, clean, relinked.files)
        text_of = clean.code_index.answers.text_of
        self._files = read | (in_graph.loading.unlinked_files & specs) | {file for file in specs - read if names_any(text_of(file), names)}

    def _support_names(self, bdd: "PracticeReading", clean: "PracticeReading", relinked: set[str]) -> set[str]:
        """The names of the members of test code in the files Clean Engineering links again, and of every member of test
        code that calls one of them, directly or through other test code."""
        is_support = bdd.test_code.is_test_code
        members = [node for kind in _MEMBER_TYPES for node in clean.in_graph.nodes(kind) if node.source.file and is_support(node.source.file)]
        callers: dict[int, list[Node]] = {}
        for edge in clean.in_graph.edge_index.of("invokes"):
            if is_support(edge.parent.source.file or ""):
                callers.setdefault(id(edge.child), []).append(edge.parent)
        found = {id(node): node for node in members if node.source.file in relinked}
        waiting = list(found.values())
        while waiting:
            for caller in callers.get(id(waiting.pop()), []):
                if id(caller) not in found:
                    found[id(caller)] = caller
                    waiting.append(caller)
        return {node.name for node in found.values()}

    def links(self, file: str) -> bool:
        """Whether the read links the observations of file: every spec on a whole read."""
        return self._files is None or file in self._files

    @property
    def is_partial(self) -> bool:
        """Whether the read links only some specs, as a refresh does, so their blocks keep the edges they had until it
        drops them."""
        return self._files is not None
