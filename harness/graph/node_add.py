"""NodeAdd. A new node put under a persistent node, before a child it holds or last, checked before any line is written
(``PersistentNode.added``), so one operation adds every kind of node its practice's schema puts under another."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.graph.refused_for_the_person import RefusedForThePerson

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode


class NodeAddRefused(ValueError, RefusedForThePerson):
    """A node is added where its graph cannot hold it: under a parent its practice's schema puts no node of its kind
    under, or whose kind adds none, with no name or one the parent already holds, before a node the parent does not
    hold, or with a field an add of its kind does not take; the refusal says which, and what can be added, in plain words
    written for the person (*RefusedForThePerson*), so a page shows them beside the + that asked for the node."""

    def __init__(self, parent: PersistentNode, kind: str, name: str, why: str, place: str = "") -> None:
        called = f" called {' '.join(name.split())}" if Name(name).kebab else ""
        super().__init__(f"cannot add {Name(kind).one_of_kind}{called} {place or f'under {parent._graph_node.name}'}: {why}")
        self.for_the_person = str(self)
        self.parent = parent
        self.kind = kind


class NodeAdd:
    """*NodeAdd* is one new node of kind, a type of the practice's schema, called name and with fields, put under
    parent, which may hold no node yet: just before the child of parent at the path before, or last when before is
    empty. An add the graph cannot hold is refused (*NodeAddRefused*), so no line is written for it."""

    def __init__(self, parent: PersistentNode, kind: str, name: str, before: str = "", fields: Mapping[str, Any] | None = None) -> None:
        self._parent = parent
        self.kind = kind
        self.name = name
        self.fields = dict(fields or {})
        self._before = before

    @property
    def parent(self) -> Node:
        """The knowledge graph's node of the parent it goes under."""
        return self._parent._graph_node

    @property
    def path(self) -> str:
        """The path its name gives it under parent."""
        return f"{self.parent.path}/{Name(self.name).kebab}"

    @property
    def sibling(self) -> Node | None:
        """The knowledge graph's node it goes just before; none when it goes last."""
        return next((child for child in self._children if child.path == self._before), None) if self._before else None

    def checked(self) -> NodeAdd:
        """This add, refused when the graph cannot hold it (*NodeAddRefused*)."""
        why = self._refused_for_kind() or self._refused_for_fields() or self._refused_for_name() or self._refused_for_place()
        if why:
            raise NodeAddRefused(self._parent, self.kind, self.name, why)
        return self

    def named_apart(self) -> NodeAdd:
        """This add, refused when it has no name or one parent already holds (*NodeAddRefused*): the one check of an add
        its kind makes through a tool of its own, such as a screen's interaction, whose other checks are its own."""
        why = self._refused_for_name()
        if why:
            raise NodeAddRefused(self._parent, self.kind, self.name, why)
        return self

    @property
    def _children(self) -> list[Node]:
        return self._parent.persisted_on.edges.direct_children(self.parent)

    def _refused_for_kind(self) -> str:
        """Why parent cannot hold a node of the kind; empty when it can."""
        parent = self.parent
        if not parent.schema.holds_under(parent.type, self.kind):
            holders = parent.schema.holders_of(self.kind)
            return f"the {parent.practice.key} schema puts a {self.kind} under {' or '.join(holders) if holders else 'no node'}, never a {parent.type}"
        if self.kind not in self._parent.child_kinds:
            return f"no tool adds one; {type(self._parent).__name__} adds {', '.join(self._parent.child_kinds) or 'no node'}"
        return ""

    def _refused_for_fields(self) -> str:
        """Why the fields cannot be written; empty when they can."""
        taken = self._parent.child_kinds[self.kind]
        unknown = [field for field in self.fields if field not in taken]
        return f"it takes no {', '.join(unknown)}; it takes {', '.join(taken) or 'its name alone'}" if unknown else ""

    def _refused_for_name(self) -> str:
        """Why parent cannot hold a node of the name; empty when it can."""
        called = Name(self.name).kebab
        if not called:
            return "it needs a name"
        taken = next((child for child in self._children if child.local_name == called), None)
        return f"{self.parent.name} already holds {Name(taken.type).one_of_kind} called {taken.name}" if taken is not None else ""

    def _refused_for_place(self) -> str:
        """Why the node cannot stand just before the node named; empty when it can."""
        if not self._before:
            return ""
        sibling, file = self.sibling, self._parent.change_file
        if sibling is None:
            held = ", ".join(child.path for child in self._children)
            return f"it holds no node at {self._before!r} to go before; it holds {held or 'none'}"
        return "" if sibling.place_in(file) is not None else f"{self._before} is not written in {file}"
