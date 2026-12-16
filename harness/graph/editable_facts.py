"""EditableFacts. The values of one node a person can change, each with what it is now and the node tool that writes it,
told from what the node's kind declares: its practice's schema names the facts, and its class the tools."""

from __future__ import annotations

import inspect
from collections.abc import Iterator
from functools import cached_property
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.guidance.node_tool_coverage import KindTools, facts_of
from harness.guidance.node_tools import published_tool
from harness.installation.data_class import data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode
    from harness.guidance.schema import SchemaType

# What each type a tool takes is called in an answer; any other is a string.
_VALUE_TYPES = {str: "string", int: "number", float: "number", bool: "boolean", list: "list", dict: "object"}
# The tool that writes any of a kind's fields, the one it names, and the argument it takes the text of the field as.
_EDIT_FIELD, _FIELD, _TEXT = "edit_field", "field", "text"
_NAME, _DESCRIPTION = "name", "description"


class EditableFact:
    """One value of a node a person can change: what it is now, and the call that writes another in its place, which is
    tool with arguments and the new value as ``value_argument``."""

    def __init__(self, node: PersistentNode, held: Node, name: str, tool: str, value: Any, value_type: type, field: str = "") -> None:
        """node is held, the node of the knowledge graph, as its tools load it. value is none where the graph holds
        nothing of the fact: it keeps no fact that is empty."""
        self._node = node
        self._held = held
        self._name = name
        self._tool = tool
        self._value = value
        self._value_type = value_type
        self._field = field
        self._taken_as = _TEXT if field else _argument_of(type(node), tool)

    @property
    @data_field
    def name(self) -> str:
        """The fact as the practice's schema names it, such as story_type; of an example's table, the column."""
        return self._name

    @property
    @data_field
    def label(self) -> str:
        """The fact in words, as its tool calls it: Kind for a story's story_type, which story.change_kind writes."""
        called = self._name if self._field or self._taken_as == _NAME else self._taken_as
        return called if called != Name(called).snake else " ".join(Name(called).words).capitalize()

    @property
    @data_field
    def value(self) -> Any:
        """What the node holds now, written as the tool takes it; none when the graph has not read it."""
        if not self.is_read:
            return None
        return self._value if self._value is not None else self._value_type()

    @property
    @data_field
    def is_read(self) -> bool:
        """Whether the graph has read the files that can hold the value, which tells one that is empty from one nobody
        knows yet."""
        return bool(self._value) or not self._held.practice.reading.is_unread(self._held)

    @property
    @data_field
    def value_type(self) -> str:
        """string, number, boolean, list or object."""
        return _VALUE_TYPES[self._value_type]

    @property
    @data_field
    def choices(self) -> list[str]:
        """The values the fact can have, where the schema or the node's kind fixes them; none where any may be given."""
        return list(self._node.choices_of(self._name))

    @property
    @data_field
    def tool(self) -> str:
        """The node tool that writes it, by the name it is published under, such as ``story.change_kind``."""
        return published_tool(type(self._node), self._tool)

    @property
    @data_field
    def arguments(self) -> dict[str, str]:
        """What tool is called with beside the new value: the node, and the field it writes when it writes several."""
        named = {"file": self._node.file_named_by_tools, "read_path": self._held.path}
        return {**named, _FIELD: self._field} if self._field else named

    @property
    @data_field
    def value_argument(self) -> str:
        """The argument tool takes the new value as, such as kind."""
        return self._taken_as

    @property
    @data_field
    def is_sent_as_json(self) -> bool:
        """Whether the new value is sent as JSON text, as ``edit_field`` takes a field that holds no text."""
        return bool(self._field) and self._value_type is not str


class EditableFacts:
    """The facts of node a person can change, in the order its practice's schema names them: each value a tool of its kind
    writes (*KindTools*). A link to another node, the children and the order are no value, so they are left out, as is a
    fact its tool takes no value for, such as whether a scenario is an outline."""

    def __init__(self, node: Node) -> None:
        self._held = node
        self._node = _as_its_tools_load(node)

    @cached_property
    def _kind(self) -> KindTools:
        return KindTools(self._held.practice.node_tools, type(self._node))

    def __iter__(self) -> Iterator[EditableFact]:
        written: dict[tuple[str, str], EditableFact] = {}
        for fact in self._found():
            # Two facts one tool writes, as a step's keyword and its type, are one value: the one its tool calls it by.
            writes = (fact.tool, fact.arguments.get(_FIELD, ""))
            if writes not in written or fact.name == fact.value_argument:
                written[writes] = fact
        return iter(written.values())

    def _found(self) -> Iterator[EditableFact]:
        if self._node is None:
            return
        kinds = self._node.schema_kinds
        named = {_NAME: "", _DESCRIPTION: ""} if not any(_is_described(kind) for kind in kinds.values()) else {_NAME: ""}
        for key, kind in reversed(kinds.items()):
            named.update((fact, key) for fact in facts_of(kind) if not _is_link(kind, fact))
        # A field its class declares and its schema does not name, such as a module's seam, is one its tools write too.
        named.update((field, "") for field in self._node.editable_fields if field not in named)
        for fact, key in named.items():
            if self._node.is_editable(fact):
                yield from self._written_by_its_tool(key, fact)

    def _written_by_its_tool(self, key: str, fact: str) -> Iterator[EditableFact]:
        tool = self._kind.taking(key).tool_changing(key, fact)
        if not tool or not hasattr(self._node, tool) or self._kind.leaves(key, fact):
            return
        value = self._node.value_to_edit(fact)
        if tool != _EDIT_FIELD:
            held = _type_taken(type(self._node), tool)
            if held is not None:
                yield EditableFact(self._node, self._held, fact, tool, value, held)
        elif fact in self._node.editable_fields:
            yield EditableFact(self._node, self._held, fact, tool, value, self._node.editable_fields[fact], fact)
        elif isinstance(value, dict):
            # An example's row is written a column at a time.
            for field, held in value.items():
                yield EditableFact(self._node, self._held, field, tool, held, str, field)


def _as_its_tools_load(node: Node) -> PersistentNode | None:
    """node as the kind whose tools take one of its type, as they load it: itself, unless its own kind has none for it, as
    a DDD entity, which the graph holds as the class it is in code, or a package, which it holds as a module. None for a
    node no tool takes, such as a file or an operation, which its class's tools write."""
    if node.practice is None or node.is_group:
        return None
    kinds = node.practice.node_tools.toolset_classes()
    own = [kind for kind in kinds if isinstance(node, kind)]
    taking = [kind for kind in kinds if kind.loads_type(node.type)]
    if taking and not any(kind in own for kind in taking):
        return taking[0].from_graph_node(node, node.practice)
    return node if own else None


def _is_link(kind: SchemaType, fact: str) -> bool:
    return any(each.name == fact and each.references for each in kind.relationships)


def _is_described(kind: SchemaType) -> bool:
    return any(fact.startswith(_DESCRIPTION) for fact in facts_of(kind))


def _parameters(node_class: type, tool: str) -> list[inspect.Parameter]:
    return list(inspect.signature(getattr(node_class, tool)).parameters.values())[1:]


def _argument_of(node_class: type, tool: str) -> str:
    return _parameters(node_class, tool)[0].name


def _type_taken(node_class: type, tool: str) -> type | None:
    """The type of the one value tool asks for; none for a tool that asks for none, for more than one, or for a node."""
    asked = [each for each in _parameters(node_class, tool) if each.default is inspect.Parameter.empty]
    if len(asked) != 1:
        return None
    taken = str(getattr(asked[0].annotation, "__name__", asked[0].annotation)).partition("[")[0].lower()
    return next((each for each in _VALUE_TYPES if each.__name__ == taken), None)
