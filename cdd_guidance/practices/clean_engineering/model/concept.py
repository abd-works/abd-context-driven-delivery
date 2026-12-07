"""Concept — the part of a class's responsibility some of its members serve."""

from __future__ import annotations

from typing import TYPE_CHECKING, List

from harness.graph.edge import GATHERED
from harness.graph.model_node import ModelReferences

from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.operation import Operation
    from cdd_guidance.practices.clean_engineering.model.property import Property

# The edge from a concept to each member that serves it.
GROUPS = "groups"


class Concept(OoadNode):  # id:cl-14fdbu
    """The part of a class's responsibility some of its members serve, named as the class's responsibility bullet names
    it: a `// Lines` line on a class card, a `concept: Lines` comment in a drawing, a board, JSON and code. It groups
    those members; they stay the class's own, with their nodes and the edges that reach them, so a step that invokes an
    operation reaches it whether or not it serves a concept. The explorer tree shows each member it groups under it."""

    _semantic_type_name = "Concept"
    graph_facts = ("also_written_as",)

    def __init__(self, name: str, sequential_order: int = 0) -> None:
        super().__init__(name, sequential_order)
        # The line of its file that names it, such as its `// Lines` heading on a class card; none until a reader places it.
        self.line: int | None = None
        # Each other spelling its file wrote its name in, differing only in case, such as `// stock` under `// Stock`:
        # one concept, which gather-members-by-concept reports so the file names it once.
        self.also_written_as: List[str] = []
        self._members = ModelReferences(self, GROUPS, display=GATHERED)

    def names(self, name: str) -> bool:
        """Whether name names this concept, whatever its case."""
        return name.casefold() == self.name.casefold()

    def written_as(self, name: str) -> None:
        """Its file wrote it as name here; a spelling other than its own is kept in also_written_as."""
        if name != self.name and name not in self.also_written_as:
            self.also_written_as.append(name)

    @property
    def members(self) -> List["Property | Operation"]:
        """The members that serve it, in the order they were grouped under it."""
        return self._members

    def group(self, member: "Property | Operation") -> None:
        """The member serves this concept from now on, and no other."""
        if member.concept is self:
            return
        if member.concept is not None:
            member.concept.release(member)
        self._members.append(member)
        member.concept = self
        member.outside_groups = False

    def release(self, member: "Property | Operation") -> None:
        """The member serves this concept no longer, and serves none until another groups it."""
        at = next((index for index, held in enumerate(self._members) if held is member), None)
        if at is not None:
            self._members.pop(at)
        if member.concept is self:
            member.concept = None

    def clone(self) -> "Concept":
        """A concept of the same name and line, grouping nothing yet: the class that copies it groups its own members."""
        cloned = type(self)(self.name, self.sequential_order)
        cloned.line = self.line
        cloned.also_written_as = list(self.also_written_as)
        return cloned

    def update_self(self, source: OoadNode) -> None:
        assert isinstance(source, Concept)
        self.name = source.name
        self.sequential_order = source.sequential_order
        self.line = source.line
        self.also_written_as = list(source.also_written_as)
