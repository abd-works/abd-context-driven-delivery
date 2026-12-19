"""Spike (card 7b3f260fdab3): SchemaNodeTools as cdd_overlay.md proposes it, made from an overlay schema alone.

Each node type that is not generated gets show, rename, move_to and remove; a new_<child> for each type its owns: ends
name; an edit_<field> for each value field, an add_to_<field> for each list field ([string]) and a set_<link> for each
link: end. The kind of a field is read from the comment its line ends with (owns:, link:), since the schema has no other
way to say it."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from harness.guidance.schema import VALUE_TYPES, Schema, SchemaType

_DESCRIBING = {"is", "refines", "path", "belongsTo", "baseClass", "refinedBy"}
_GENERIC_VERBS = ("show", "rename", "move_to", "remove")


def kebab(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "-", key).lower()


def snake(key: str) -> str:
    return kebab(key).replace("-", "_")


@dataclass(frozen=True)
class NodeTool:
    """One verb of one node type: its published name, and what it acts on (the child type of a new_, the field of an
    edit, add_to or set)."""

    node_type: str
    verb: str
    target: str = ""
    fields: tuple[str, ...] = field(default=())

    @property
    def name(self) -> str:
        return f"{kebab(self.node_type)}.{self.verb}"


class SchemaNodeTools:
    """The node tools of one overlay schema's node types."""

    def __init__(self, schema: Schema) -> None:
        self.schema = schema

    def of(self) -> list[NodeTool]:
        tools: list[NodeTool] = []
        for key, kind in self.schema.types.items():
            if self.is_generated(kind):
                continue
            tools += [NodeTool(key, verb) for verb in _GENERIC_VERBS]
            tools += self._field_tools(key, kind)
        return tools

    def is_generated(self, kind: SchemaType) -> bool:
        return kind.field("isGenerated") == "true"

    def owned(self, kind: SchemaType) -> list[tuple[str, str]]:
        """Each (relation, child type) its owns: ends name, in the order written."""
        return [(relation.name, target) for relation in kind.relationships if relation.meaning.startswith("owns:") for target in relation.targets]

    def _field_tools(self, key: str, kind: SchemaType) -> list[NodeTool]:
        tools: list[NodeTool] = []
        for name, value in kind.fields:
            if name in _DESCRIBING or name == "isGenerated":
                continue
            meaning = kind.meanings.get(name, "")
            if meaning.startswith("owns:"):
                tools += [NodeTool(key, f"new_{snake(child)}", child) for child in self._targets(kind, name)]
            elif meaning.startswith("link:"):
                tools.append(NodeTool(key, f"set_{snake(name)}", name))
            elif value.startswith("[") and value.strip("[]") in VALUE_TYPES:
                tools.append(NodeTool(key, f"add_to_{snake(name)}", name))
            elif value in VALUE_TYPES:
                tools.append(NodeTool(key, f"edit_{snake(name)}", name))
        return tools

    def _targets(self, kind: SchemaType, name: str) -> tuple[str, ...]:
        return next(relation.targets for relation in kind.relationships if relation.name == name)
