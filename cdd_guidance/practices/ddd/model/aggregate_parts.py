"""What an aggregate lets in and lets go: one root, which every other part is reached through, and one repository, which
keeps it. An edit that would break that is refused before any line is written (*AggregateRuleBroken*)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node

_ROOT, _REPOSITORY = "EntityRoot", "Repository"


class AggregateRuleBroken(ValueError):
    """An edit would leave an aggregate with two roots, with parts and no root, or with a repository that keeps no root
    of it; the refusal names what is there and the tool that makes the change."""

    def __init__(self, edit: str, why: str) -> None:
        super().__init__(f"{edit} is refused: {why}")


class AggregateParts:
    """*AggregateParts* are the building blocks an aggregate of the graph holds, which say whether one may be added to
    it or leave it."""

    def __init__(self, aggregate: Node) -> None:
        self.aggregate = aggregate
        self._parts = aggregate.practice.reading.in_graph.edge_index.direct_children(aggregate)

    @classmethod
    def holding(cls, block: Node) -> AggregateParts | None:
        """The parts of the aggregate that holds block; none for a block in no aggregate."""
        parent = block.practice.reading.in_graph.edge_index.direct_parent(block)
        return cls(parent) if parent is not None and parent.type == "Aggregate" else None

    @property
    def root(self) -> Node | None:
        return self._of(_ROOT)

    @property
    def repository(self) -> Node | None:
        return self._of(_REPOSITORY)

    def _of(self, kind: str) -> Node | None:
        return next((each for each in self._parts if each.type == kind), None)

    def let_in(self, edit: str, kind: str | None) -> None:
        """Refuse edit when it would add a second root, a second repository, or a repository where no root is."""
        if kind == _ROOT and self.root is not None:
            raise AggregateRuleBroken(edit, f"{self.aggregate.path} already has its root, {self.root.path}, and an aggregate has one; aggregate.change_root makes another entity the root")
        if kind != _REPOSITORY:
            return
        if self.root is None:
            raise AggregateRuleBroken(edit, f"{self.aggregate.path} has no root for a repository to keep; add it with aggregate.new_entity_root")
        if self.repository is not None:
            raise AggregateRuleBroken(edit, f"{self.repository.path} already keeps {self.root.path}, and a root has one repository")

    def let_go(self, edit: str, block: Node) -> None:
        """Refuse edit when block is the root and other parts are still reached through it."""
        others = [each.path for each in self._parts if each is not block and each.type != "DomainEvent"]
        if block.type == _ROOT and others and [each for each in self._parts if each.type == _ROOT] == [block]:
            raise AggregateRuleBroken(edit, f"{block.path} is the only root of {self.aggregate.path}, which still holds {', '.join(others)}; aggregate.change_root makes another entity the root, else remove those first")
