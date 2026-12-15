"""What an aggregate lets in and lets go: one root, which every other part is reached through, and one repository, which
keeps it. An edit that would break that is refused before any line is written (*AggregateRuleBroken*), and so is an entity
or a value object put in an aggregate whose classes code declares, until a new class can be written in code there
(*ClassNotYetCoded*)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node

_ROOT, _REPOSITORY = "EntityRoot", "Repository"
# The blocks code declares as classes of their own in their aggregate's folder, which no tool writes in code yet.
_CODED_KINDS = (_ROOT, "Entity", "ValueObject")
# The card of the Class tools robot that writes a new class in a module's folder: until it is done, code refuses one.
NEW_CLASS_IN_CODE = "Class tools card 5f6847ca70a3"


class AggregateRuleBroken(ValueError):
    """An edit would leave an aggregate with two roots, with parts and no root, or with a repository that keeps no root
    of it; the refusal names what is there and the tool that makes the change."""

    def __init__(self, edit: str, why: str) -> None:
        super().__init__(f"{edit} is refused: {why}")


class ClassNotYetCoded(ValueError):
    """An entity or a value object would join an aggregate whose classes code declares, and no tool writes its class in
    code yet; nothing is written, so the domain model never holds a block its code lacks. It names the code file and the
    card that writes the class there."""

    def __init__(self, edit: str, code: str, aggregate: str) -> None:
        super().__init__(f"{edit} is refused: {code} declares the classes of {aggregate}, and a new class is not written in code yet; {NEW_CLASS_IN_CODE} writes it there")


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

    @property
    def code_file(self) -> str:
        """The code file that declares a class of its parts, the class each such part is by (``isA``); empty when code
        declares none of them."""
        return next((each.source.file for each in self.classes), "")

    @property
    def classes(self) -> list[Node]:
        """The class code declares each of its parts as (``isA``), for those it declares."""
        index = self.aggregate.practice.reading.in_graph.edge_index
        return [edge.child for part in self._parts for edge in index.leaving(part) if edge.kind == "isA" and edge.child.source is not None]

    def let_in_code(self, edit: str, kind: str | None) -> None:
        """Refuse edit when it would bring an entity or a value object no code declares into parts whose classes code
        declares, as a new card or one moved from another aggregate, since no tool writes its class there yet
        (*ClassNotYetCoded*). A block already in the parts that changes its kind keeps the class it has."""
        if kind in _CODED_KINDS and (code := self.code_file):
            raise ClassNotYetCoded(edit, code, self.aggregate.path)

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

    def file_for_class(self, edit: str, declared_in: str) -> str:
        """The code file the class of a block moved to these parts goes to, declared in declared_in until now: the file
        that declares their classes. Parts no code declares have no such file, and a read would put the block back in
        the aggregate whose folder its class stayed in, so edit is refused."""
        if not self.code_file:
            raise AggregateRuleBroken(edit, f"{declared_in} declares it, and no code declares a class of {self.aggregate.path}, so its class would have no file to go to; declare the root of {self.aggregate.path} in code first")
        return self.code_file

    def let_become(self, edit: str, block: Node, kind: str | None) -> None:
        """Refuse edit when making block, one of these parts, of kind leaves them reached through no root, the only root
        made another kind of block even when it is their only block, since an aggregate has exactly one root; or gives
        them a second root or repository."""
        self.let_go(edit, block)
        if block.type == _ROOT and kind != _ROOT and [each for each in self._parts if each.type == _ROOT] == [block]:
            raise AggregateRuleBroken(edit, f"{block.path} is the only root of {self.aggregate.path}, and an aggregate has one; add another entity and make it the root with aggregate.change_root, else remove {self.aggregate.path} with aggregate.remove")
        self.let_in(edit, kind)
