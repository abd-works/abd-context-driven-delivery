"""FieldText. The text a field edit gives one field of a persistent node, read as the type the node's kind says the
field holds (``PersistentNode.editable_fields``), so one operation edits every fact of every kind of node."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from harness.graph.persistent_node import PersistentNode

# How the text of a field that holds each type is written; a field that holds text is written as it is.
_WRITTEN_AS = {list: "a JSON list", dict: "a JSON object", int: "a JSON number", bool: "true or false"}


class FieldNotEditable(ValueError):
    """A field edit names a field this kind of node does not write: one another of its tools edits, one the graph works
    out from the source, or one it has no tool for yet; the refusal says which, so the caller knows what to call."""

    def __init__(self, node: PersistentNode, field: str) -> None:
        super().__init__(f"{type(node).__name__} {node.name!r} has no field {field!r} to edit; {self._instead(node, field)}")
        self.field = field

    def _instead(self, node: PersistentNode, field: str) -> str:
        """What the caller does instead of editing field."""
        if field in node.fact_tools:
            return f"its {node.fact_tools[field]} tool changes it"
        if field in node.facts_not_edited:
            return f"no tool edits it: {node.facts_not_edited[field]}"
        return f"its fields are {', '.join(node.editable_fields)}" if node.editable_fields else "it has no field an edit writes"


class FieldTextUnreadable(ValueError):
    """The text of a field edit does not write the type the field holds, such as a screen's state, a mapping, given
    text that is no JSON object."""

    def __init__(self, node: PersistentNode, field: str, text: str) -> None:
        super().__init__(f"{type(node).__name__} {node.name!r} keeps {field} as {_WRITTEN_AS[node.editable_fields[field]]}, not {text!r}")
        self.field = field
        self.text = text


class FieldText:
    """*FieldText* is the text an edit gives one field of a node, whose value is what the field then holds. A field the
    node's kind does not edit is refused (*FieldNotEditable*)."""

    def __init__(self, node: PersistentNode, field: str, text: str) -> None:
        if field not in node.editable_fields:
            raise FieldNotEditable(node, field)
        self._node = node
        self._field = field
        self._text = text

    def checked(self) -> None:
        """Refuse text that writes no value of the type the field holds, before any line is written."""
        self.value

    @property
    def value(self) -> Any:
        """The text itself for a field that holds text, else the value the text writes as JSON, made anew each time it
        is asked for, so the node a format read and the graph's node never share one list; text that writes no value of
        the field's type is refused (*FieldTextUnreadable*)."""
        held = self._node.editable_fields[self._field]
        if held is str:
            return self._text
        try:
            value = json.loads(self._text)
        except json.JSONDecodeError as unread:
            raise FieldTextUnreadable(self._node, self._field, self._text) from unread
        if type(value) is not held:
            raise FieldTextUnreadable(self._node, self._field, self._text)
        return value
