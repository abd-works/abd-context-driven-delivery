"""RelinkedSteps. The steps and examples whose links to the code and to the model documents a refresh works out again:
each one it read again; each one in a file that lost an edge to a node the refresh dropped, since what it reached there
is a new node now; for the links to the code, each one whose code names a class or member name Clean Engineering now
declares a different number of times, since a call there may reach a node of that name now, or another one now that one
is gone; and for the
links to the model documents, each one whose domain-term links lead to a document the refresh read again or dropped. A
whole read links every step. Every other step keeps the links the graph holds, which a link of it again would give it
once more, so a refresh of one code file links the handful of steps that name it, not every step of every story."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from cdd_guidance.practices.clean_engineering.reading.relinked_files import names_any, names_declared_differently

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.term_links import TermLink


class RelinkedSteps:
    """The steps and examples one read of Stories links, worked out once for the read."""

    def __init__(self, stories: "PracticeReading", clean: "PracticeReading | None") -> None:
        in_graph = stories.in_graph
        read_now = in_graph.nodes_read_now()
        # Whether the read links every step, as a whole read does, or a refresh that read every Stories file again.
        self.is_whole = len(read_now) == len(in_graph.nodes())
        self._read_now = {id(node) for node in read_now}
        self._unlinked = set(in_graph.loading.unlinked_files)
        self._names = self._code_names(clean)
        self._documents = set(stories.graph.scope.named or [])

    def _code_names(self, clean: "PracticeReading | None") -> set[str]:
        """The class and member names Clean Engineering's read declares a different number of times now
        (``names_declared_differently``). A step's or example's code naming none of them reaches the nodes it reached
        before, or lost an edge to one the refresh dropped and is linked for that. A name read as often as before, such
        as a total the file declares again or the class a story test imports at its top, would otherwise link again
        every step that reads any total of any class, or every step of each story test importing the class (#187)."""
        if clean is None:
            return set()
        in_graph = clean.in_graph
        return names_declared_differently(in_graph.nodes_read_now(), in_graph.loading.forgotten_names)

    def links_code_of(self, node: "Node", code: Callable[[], str], may_name: Callable[[], bool] | None = None) -> bool:
        """Whether the read links node, a step or an example, to the code it reaches; code answers the code its link
        reads, which is put together only when Clean Engineering read again or dropped a name it could use, and, when
        may_name answers whether the texts that code is taken from hold such a name at all (``holds_a_name``), only when
        they do: the code of a text holds no word its text does not, so a node none of whose texts holds one cannot name
        it. Putting together the code before each of this repository's 10 900 steps took 2.5 s of a refresh that added
        one method (card 2f5349326f11)."""
        if self._kept_apart(node):
            return True
        if not self._names or (may_name is not None and not may_name()):
            return False
        return names_any(code(), self._names)

    def holds_a_name(self, texts: Iterable[str]) -> bool:
        """Whether one of texts holds, anywhere, a name Clean Engineering now declares a different number of times."""
        return any(name in text for text in texts for name in self._names)

    def links_terms_of(self, node: "Node", links: Iterable["TermLink"]) -> bool:
        """Whether the read links node, a step or an example writing links, to the model nodes the links lead to."""
        return self._kept_apart(node) or any(self._refreshed(link.document) for link in links)

    def _kept_apart(self, node: "Node") -> bool:
        """Whether node is linked whatever it names: on a whole read, when the read read it, or when its file lost an
        edge."""
        return self.is_whole or id(node) in self._read_now or (node.source is not None and node.source.file in self._unlinked)

    def _refreshed(self, document: Path) -> bool:
        """Whether the refresh read again the document at document, or a folder it sits in."""
        return document in self._documents or not self._documents.isdisjoint(document.parents)
