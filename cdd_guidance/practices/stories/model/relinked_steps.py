"""RelinkedSteps. The steps and examples whose links to the code and to the model documents a refresh works out again:
each one it read again; each one in a file that lost an edge to a node the refresh dropped, since what it reached there
is a new node now; for the links to the code, each one whose code names a class or member name Clean Engineering now
declares a different number of times, since a call there may reach a node of that name now, or another one now that one
is gone; and for the
links to the model documents, each one whose domain-term links lead to a document the refresh read again or dropped. A
whole read links every step. The examples a step observes are linked again for each step read again or whose file lost
an edge, and for every step once an example comes under a new name. Every other step keeps the links the graph holds, which a link of it again would give it
once more, so a refresh of one code file links the handful of steps that name it, not every step of every story."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from cdd_guidance.practices.clean_engineering.reading.relinked_files import LOOKED_UP_UNREACHED_FACT, ChangedDeclarations, names_any

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.term_links import ModelHeadings, TermLink


class RelinkedSteps:
    """The steps and examples one read of Stories links, worked out once for the read."""

    def __init__(self, stories: "PracticeReading", clean: "PracticeReading | None") -> None:
        in_graph = stories.in_graph
        self._in_graph = in_graph
        read_now = in_graph.nodes_read_now()
        self._read_now_nodes = read_now
        # Whether the read links every step, as a whole read does, or a refresh that read every Stories file again.
        self.is_whole = len(read_now) == len(in_graph.nodes())
        self._read_now = {id(node) for node in read_now}
        self._unlinked = set(in_graph.loading.unlinked_files)
        # Whether the read holds an example under a name the refresh dropped none of, which a kept step's link may name
        # now; an example read again under its name was dropped, and each kept step that observed it lost that edge.
        forgotten = in_graph.loading.forgotten_names
        self._examples_named_anew = any(node.type == "Example" and not forgotten[(node.type, node.name)] for node in read_now)
        self._declared = self._declarations(clean)
        # The names a step's code must write to be linked again for them: a class's, a module function's, or an
        # operation's no class declared before or declares now; every other member name changed is followed through
        # what the step looked up (``ChangedDeclarations.changes_reach``).
        self._names = self._declared.names_found_by_word if self._declared is not None else set()
        self._documents = set(stories.graph.scope.named or [])
        # Whether the refresh read again each document a link names, by the document's whole path.
        self._refreshed_documents: dict[Path, bool] = {}
        # Whether the refresh read again a document each model reads, by the model's headings themselves, never by their
        # id, which Python gives to the next object made once the headings of one pass are let go.
        self._model_read_again: dict["ModelHeadings", bool] = {}

    def _declarations(self, clean: "PracticeReading | None") -> "ChangedDeclarations | None":
        """What Clean Engineering's read changed that a step's code can reach by: each class and member name it now
        declares a different number of times, and the classes declaring each. A step or example looking up none of them
        reaches the nodes it reached before, or lost an edge to one the refresh dropped and is linked for that. A name
        read as often as before, such as a total the file declares again or the class a story test imports at its top,
        would otherwise link again every step that reads any total of any class, or every step of each story test
        importing the class (#187)."""
        if clean is None:
            return None
        return ChangedDeclarations(clean, clean.in_graph.nodes_read_now())

    def links_code_of(self, node: "Node", code: Callable[[], str], may_name: Callable[[], bool] | None = None) -> bool:
        """Whether the read links node, a step or an example, to the code it reaches; code answers the code its link
        reads, which is put together only when Clean Engineering read again or dropped a name it could use, and, when
        may_name answers whether the texts that code is taken from hold such a name at all (``holds_a_name``), only when
        they do: the code of a text holds no word its text does not, so a node none of whose texts holds one cannot name
        it. Putting together the code before each of this repository's 10 900 steps took 2.5 s of a refresh that added
        one method (card 2f5349326f11)."""
        if self._kept_apart(node):
            return True
        if self._declared is not None and self._declared.changes_reach(node.data.get(LOOKED_UP_UNREACHED_FACT), self._reached_by(node)):
            return True
        if not self._names or (may_name is not None and not may_name()):
            return False
        return names_any(code(), self._names)

    @property
    def retypes_members(self) -> bool:
        """Whether Clean Engineering's read read again a member that answers or holds another class than before, so a
        step or an example calling a member on what it answers may reach another member now (card 155125af8de0)."""
        return self._declared is not None and self._declared.retypes_members

    def reaches_retyped(self, node: "Node") -> bool:
        """Whether node, a step or an example, reached or looked up a member that answers or holds another class now."""
        return self._declared is not None and self._declared.reaches_retyped(node.data.get(LOOKED_UP_UNREACHED_FACT), self._reached_by(node))

    @property
    def changed_names(self) -> set[str]:
        """Each class and member name Clean Engineering's read declares a different number of times than before: a step
        or an example none of whose texts writes one, and whose code reaches no member of one, reaches what it did."""
        return set(self._declared.changed_names) if self._declared is not None else set()

    def story_test_may_name(self, file: str, text: str) -> bool:
        """Whether a story test in code, text of file as Clean Engineering names it, may name what Clean Engineering's
        read declares a different number of times (``ChangedDeclarations.may_be_named_in``)."""
        return self._declared is not None and self._declared.may_be_named_in(file, text)

    def reaches_as_before(self, unreached: Iterable[str], reached: "list[Node]", code: Callable[[], str]) -> bool:
        """Whether code that looked up each of unreached and reached none by it, and reached each of reached, reaches
        what it did before this read: Clean Engineering's read changed no name it reaches or looked up by, and code,
        what its link reads, names no name it declares a different number of times now, as a step this read kept
        unread is asked (``links_code_of``)."""
        if self._declared is not None and self._declared.changes_reach(list(unreached) or None, reached):
            return False
        return not self._names or not names_any(code(), self._names)

    def _reached_by(self, node: "Node") -> "list[Node]":
        """The members of the code node's links reach: the operations a step invokes, the properties an example reads."""
        edges = node.graph.edges
        return [edge.child for kind in ("invokes", "retrievedUsing") for edge in edges.from_parent(kind, node)]

    def holds_a_name(self, texts: Iterable[str]) -> bool:
        """Whether one of texts holds, anywhere, a name Clean Engineering now declares a different number of times."""
        return any(name in text for text in texts for name in self._names)

    @property
    def links_every_observation(self) -> bool:
        """Whether the read links every step to the examples it observes: a whole read, or one holding an example under
        a new name, which a kept step's link may name now."""
        return self.is_whole or self._examples_named_anew

    def kept_apart_nodes(self) -> list["Node"]:
        """Each node the read links whatever it names (``_kept_apart``): every node on a whole read; on a refresh the
        nodes it read and those of each file that lost an edge, found by their files, never by every node Stories
        holds."""
        if self.is_whole:
            return self._in_graph.nodes()
        held = {id(node): node for node in self._read_now_nodes}
        for file in sorted(self._unlinked):
            for node in self._in_graph.naming_lines_of(file):
                if node.source is not None and node.source.file == file:
                    held.setdefault(id(node), node)
        return list(held.values())

    def links_observations_of(self, step: "Node") -> bool:
        """Whether the read links step to the examples it observes (*ExampleObservations*): when it is linked whatever it
        names, or when the read holds an example under a new name. Every other step observes what it observed: linking
        each of this repository's steps again was 15,926 lookups and about a second of a story test edited by hand (card
        2f5349326f11)."""
        return self._examples_named_anew or self._kept_apart(step)

    def links_terms_of(self, node: "Node", headings: "Iterable[ModelHeadings]", links: Callable[[], Iterable["TermLink"]]) -> bool:
        """Whether the read links node, a step or an example writing links, to the nodes of the models headings follow
        links to: when it is linked whatever it names, or when links, the links it writes, lead to a document the read
        read again. Its links are read only when the read read again a document one of those models reads: a refresh
        of a code file or of the story map reads no step's links, where reading every step's took 18,164 links and about
        0.07 s of either edited by hand on this repository (card 6a49c46a2354)."""
        if self._kept_apart(node):
            return True
        return any(self._reads_again_documents_of(each) for each in headings) and any(self._refreshed(link.document) for link in links())

    def _reads_again_documents_of(self, headings: "ModelHeadings") -> bool:
        """Whether the refresh read again a document headings' model reads nodes from, or a folder, which may hold one:
        worked out once for each model. Only a markdown document's heading is a domain term's target, and a link to a
        document the model reads no node from, or no longer reads, reaches nothing, as before the refresh."""
        if headings not in self._model_read_again:
            self._model_read_again[headings] = any(not path.suffix or (path.suffix.lower() == ".md" and headings.nodes_in(path.resolve())) for path in self._documents)
        return self._model_read_again[headings]

    def _kept_apart(self, node: "Node") -> bool:
        """Whether node is linked whatever it names: on a whole read, when the read read it, or when its file lost an
        edge."""
        return self.is_whole or id(node) in self._read_now or (node.source is not None and node.source.file in self._unlinked)

    def _refreshed(self, document: Path) -> bool:
        """Whether the refresh read again the document at document, or a folder it sits in: worked out once for each
        document, since every link of every step asks, about 0.1 s of a story test edited by hand on this repository
        (card a9d45fb6a011)."""
        if document not in self._refreshed_documents:
            self._refreshed_documents[document] = document in self._documents or not self._documents.isdisjoint(document.parents)
        return self._refreshed_documents[document]
