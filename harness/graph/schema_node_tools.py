"""SchemaNodeTools: the node tools of one overlay schema's node types, made from the schema alone (CDR 0001).

Each node type that is not generated gets show, rename (to name), move_to and remove; a new_<child> for each type its owns: ends
name, which takes the child's value fields and each placeholder of the child's path that neither a field nor a node
above it fills; an edit_<field> for each value field, an add_to_<field> for each list field ([string]), taking the items to add, and an
edit_in_<field>, taking one item's new text and its key or position; a set_<link>
for each link: end. A type nothing owns gets new, which makes it with its name. The kind of a field is read from the
comment its line ends with (owns:, link:), since the schema has no other way to say it."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from harness.annotations.name import Name
from harness.guidance.schema import VALUE_TYPES, Schema, SchemaType

# Fields that describe the type itself, never a value a node of it holds.
_DESCRIBING = {"is", "refines", "path", "belongsTo", "baseClass", "refinedBy", "found"}
_GENERIC_VERBS = ("show", "rename", "move_to", "remove")
_PLACEHOLDER = re.compile(r"\{(\w+)\}")
# How a value field's type is taken by a tool.
_TAKEN_AS = {"string": str, "number": float, "boolean": bool, "dotPath": str}


@dataclass(frozen=True)
class NodeTool:
    """One verb of one node type: its published name, what it acts on (the child type of a new_, the field of an edit,
    add_to or set), and the arguments it takes besides the node it is called on, each with the type it holds."""

    node_type: str
    verb: str
    target: str = ""
    arguments: tuple[tuple[str, type], ...] = field(default=())

    @property
    def toolset(self) -> str:
        return Name(self.node_type).kebab

    @property
    def name(self) -> str:
        return f"{self.toolset}.{self.verb}"


class SchemaNodeTools:
    """The node tools of one overlay schema's node types."""

    def __init__(self, schema: Schema) -> None:
        self.schema = schema

    def of(self) -> list[NodeTool]:
        tools: list[NodeTool] = []
        for key in self.node_types():
            if self.is_root(key):
                tools.append(NodeTool(key, "new", key, (("name", str),)))
            tools += [NodeTool(key, verb, arguments=(("name", str),) if verb == "rename" else ()) for verb in _GENERIC_VERBS]
            tools += self._field_tools(key, self.schema.types[key])
        return tools

    def node_types(self) -> list[str]:
        """Each node type that has tools, every one not generated, in the order the schema writes them."""
        return [key for key, kind in self.schema.types.items() if kind.field("isGenerated") != "true"]

    def is_root(self, key: str) -> bool:
        """Whether no type owns key's type and its path is named by its name, so only a new tool of its own makes a node of
        it; a type nothing owns whose path names one place, such as a class of the machinery, is no root."""
        return not self.owners_of(key) and bool(self.placeholders(key))

    def owned(self, kind: SchemaType) -> list[tuple[str, str]]:
        """Each (relation, child type) its owns: ends name, in the order written."""
        return [(relation.name, target) for relation in kind.relationships if relation.meaning.startswith("owns:") for target in relation.targets]

    def owners_of(self, key: str) -> list[str]:
        """Each type whose owns: ends name key."""
        return [owner for owner, kind in self.schema.types.items() if any(child == key for _, child in self.owned(kind))]

    def chains_to(self, key: str) -> list[list[str]]:
        """Each line of owners from a root down to key, key last."""
        if self.is_root(key):
            return [[key]]
        return [[*chain, key] for owner in self.owners_of(key) if owner != key for chain in self.chains_to(owner)]

    def path_of(self, key: str) -> str:
        """Where a node of key's type is written, with its {placeholders}: a folder when it ends in /; empty when it is
        written in the file of what owns it."""
        return self.schema.types[key].field("path").strip('"')

    def chain_of_length(self, key: str, length: int) -> list[str] | None:
        """The line of owners from a root down to key that is length nodes long, key last; a type that owns its own
        type, such as a section its subsections, stands in it once for each level. None when no line is that long."""
        if length == 1:
            return [key] if self.is_root(key) else None
        for owner in self.owners_of(key):
            above = self.chain_of_length(owner, length - 1) if length > 1 else None
            if above:
                return [*above, key]
        return None

    def naming_field(self, key: str) -> str:
        """The field a node of key's type is named by under its owner: name, else the placeholder of its path its own
        field fills, else its first text field, such as a section's heading; empty for a type named by its type."""
        fields = [name for name, held in self.value_fields(key) if held is str]
        if "name" in fields:
            return "name"
        return self.identity_placeholder(key) or (fields[0] if fields else "")

    def placeholders(self, key: str) -> list[str]:
        return _PLACEHOLDER.findall(self.path_of(key))

    def value_fields(self, key: str) -> list[tuple[str, type]]:
        """Each field a node of key's type holds a value in, with the type a tool takes it as: a value type, or a list
        of strings."""
        kind = self.schema.types[key]
        taken: list[tuple[str, type]] = []
        for name, value in kind.fields:
            if name in _DESCRIBING or kind.meanings.get(name, "").startswith(("owns:", "link:")):
                continue
            if value in _TAKEN_AS:
                taken.append((name, _TAKEN_AS[value]))
            elif value.startswith("[") and value.strip("[]") in VALUE_TYPES:
                taken.append((name, list[str]))
        return taken

    def identity_placeholder(self, key: str) -> str:
        """The placeholder of key's path its identity fills: a root's one placeholder, filled by its name, or the first
        placeholder one of its own fields fills; empty for a type its path does not name that way."""
        if self.is_root(key):
            return self.placeholders(key)[0]
        fields = {name for name, _ in self.value_fields(key)}
        return next((placeholder for placeholder in self.placeholders(key) if placeholder in fields), "")

    def path_arguments(self, key: str, owner: str) -> list[str]:
        """Each placeholder of key's path that neither its fields nor a node from a root down to owner fills."""
        above = {self.identity_placeholder(each) for chain in self.chains_to(owner) for each in chain}
        fields = {name for name, _ in self.value_fields(key)}
        return [placeholder for placeholder in self.placeholders(key) if placeholder not in above | fields]

    def _field_tools(self, key: str, kind: SchemaType) -> list[NodeTool]:
        tools: list[NodeTool] = []
        for name, value in kind.fields:
            if name in _DESCRIBING:
                continue
            meaning = kind.meanings.get(name, "")
            if meaning.startswith("owns:"):
                tools += [self._new_child(key, child) for child in self._targets(kind, name)]
            elif meaning.startswith("link:"):
                tools.append(NodeTool(key, f"set_{Name(name).snake}", name))
            elif value.startswith("[") and value.strip("[]") in VALUE_TYPES:
                tools.append(NodeTool(key, f"add_to_{Name(name).snake}", name, ((name, list[str]),)))
                tools.append(NodeTool(key, f"edit_in_{Name(name).snake}", name, (("item", str), ("key", str), ("position", int))))
            elif value in VALUE_TYPES:
                tools.append(NodeTool(key, f"edit_{Name(name).snake}", name, ((name, _TAKEN_AS.get(value, str)),)))
        return tools

    def link_fields(self, key: str) -> list[str]:
        """Each field of key's type whose line says it is a link:, which a new node of it names its far ends in, by
        path identity."""
        kind = self.schema.types[key]
        return [name for name, _ in kind.fields if name not in _DESCRIBING and kind.meanings.get(name, "").startswith("link:")]

    def _new_child(self, key: str, child: str) -> NodeTool:
        """A new_<child>: it takes the child's value fields, its links and each path placeholder nothing else fills, so
        a node is written whole in one call."""
        taken = (*self.value_fields(child), *((link, list[str]) for link in self.link_fields(child)),
                 *((placeholder, str) for placeholder in self.path_arguments(child, key)))
        return NodeTool(key, f"new_{Name(child).snake}", child, tuple(taken))

    def _targets(self, kind: SchemaType, name: str) -> tuple[str, ...]:
        return next(relation.targets for relation in kind.relationships if relation.name == name)
