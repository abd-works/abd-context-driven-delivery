"""The types an edit of a building block or an event puts in its TypeScript code that no file of the project gives it: the
file does not compile until a person imports each, so the edit's answer says where (card 73f62b9364a9)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.script_type_imports import ScriptTypeImports
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_imports import types_named

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.change_log import NodeChange

# What an edit is handed that writes types, a member's declaration, an event's payload and a class's bases, and what names
# the node a link goes to.
_DECLARING, _LINKING = ("declaration", "payload", "bases"), ("target", "new")


class TypesToImport:
    """*TypesToImport* are those of change, an edit of node, as its code is before the edit. A format may write the code
    once the edit is answered, so the types change itself names count beside those its lines name by then."""

    def __init__(self, node: Node, change: NodeChange) -> None:
        self._in_graph = node.practice.reading.in_graph
        self._before = {name for script, _place, lines in self._scripts(node) for name in types_named(lines)}
        said = [str(change.arguments.get(name, "")) for name in _DECLARING]
        linked = {change.arguments.get(name, "") for name in _LINKING} - {""}
        self._named = [
            *types_named([each.replace('"', " ") for each in said]),
            *(each.name for path in linked for each in self._in_graph.nodes_at_path(path) if each.type == "Entity"),
        ]

    def unimported(self, path: str) -> list[str]:
        """Each line of the code of the node at path, the one the edit changed or added, that names such a type, with
        the type: `ordering/order/order.ts line 12: nothing gives it Money; import it there`. The line is its class's
        first while the code waits to be written."""
        found = []
        for script, place, lines in (each for node in self._in_graph.nodes_at_path(path) for each in self._scripts(node)):
            names = dict.fromkeys(each for each in (*types_named(lines), *self._named) if each not in self._before)
            found.extend(script.lines_unimported(list(names), place))
        return found

    def _scripts(self, node: Node) -> list[tuple]:
        """The class TypeScript declares node as in each file, as its imports, its place and its lines; none for a node
        no TypeScript declares."""
        found = []
        for declared in (edge.child for edge in self._in_graph.edge_index.from_parent("isA", node) if edge.child.type == "OoadClass"):
            written = OoadClass.from_graph_node(declared, declared.practice)
            for format, place in written.references.code_places.items():
                script = ScriptTypeImports.from_class(written, format, place)
                if script is not None:
                    text = written.persisted_on.file_texts.of(Path(self._in_graph.source_root) / place.file)
                    found.append((script, place, [line.rstrip("\r\n") for line in text[place.line - 1:place.end_line]]))
        return found
