"""The types an edit of a building block or an event puts in its code that no file of the project gives it: TypeScript
does not compile until a person imports each, and Python, which reads a type only when something asks for it, fails
there, so the edit's answer says where (cards 73f62b9364a9, 593fe059c14b)."""

from __future__ import annotations

import ast
import re
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.python.python_imports import annotations_of
from cdd_guidance.practices.clean_engineering.model.python.python_types import PythonTypes
from cdd_guidance.practices.clean_engineering.model.script_type_imports import ScriptTypeImports
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_imports import types_named

if TYPE_CHECKING:
    from harness.graph.graph import Location, Node
    from harness.graph.change_log import NodeChange

# What an edit is handed that writes types, a member's declaration, an event's payload and a class's bases, and what names
# the node a link goes to.
_DECLARING, _LINKING = ("declaration", "payload", "bases"), ("target", "new")

# A class that names nothing, as a block Python declares no class for names nothing yet.
_NO_CLASS = ["class _:", "    pass"]


class TypesToImport:
    """*TypesToImport* are those of change, an edit of node, as its code is before the edit. A format may write the code
    once the edit is answered, so the types change itself names count beside those its lines name by then."""

    def __init__(self, node: Node, change: NodeChange) -> None:
        self._graph = node.practice.reading.graph
        self._in_graph = node.practice.reading.in_graph
        # Each class Python declares the node as, by its file, as its lines are before the edit.
        self._python_before = {place.file: lines for place, lines in self._python(node)}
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
        for place, lines in (each for node in self._in_graph.nodes_at_path(path) for each in self._python(node)):
            found.extend(self._unimported_in_python(place, lines))
        return found

    def _unimported_in_python(self, place: Location, lines: list[str]) -> list[str]:
        """Each line of lines, a class Python declares at place, that names a type the edit gave the class and its file
        neither imports nor declares."""
        types = PythonTypes(self._python_before.get(place.file, _NO_CLASS), lines, self._lines_of(place.file), place.file)
        named = _named_in_annotations(lines)
        naming = {name: re.compile(rf"(?<![\w.]){re.escape(name)}(?!\w)") for name in types.names_to_import if name in named}
        return [
            f"{place.file} line {place.start_line + next((at for at, line in enumerate(lines) if said.search(line)), 0)}: nothing gives it {name}; import it there"
            for name, said in naming.items()
        ]

    def _python(self, node: Node) -> list[tuple[Location, list[str]]]:
        """The place and the lines of each class Python declares node as."""
        places = [edge.child.source for edge in self._in_graph.edge_index.from_parent("isA", node) if edge.child.type == "OoadClass" and edge.child.source is not None]
        return [(place, self._lines_of(place.file)[place.start_line - 1:place.end_line]) for place in places if place.file.endswith(".py")]

    def _lines_of(self, file: str) -> list[str]:
        return [line.rstrip("\r\n") for line in self._graph.file_texts.of(Path(self._in_graph.source_root) / file)]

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


def _named_in_annotations(lines: list[str]) -> set[str]:
    """Each word the type annotations of lines, a Python class, write, as a name or as text; none for lines Python
    cannot read."""
    try:
        tree = ast.parse(textwrap.dedent("\n".join(lines)))
    except SyntaxError:
        return set()
    return {word for annotation in annotations_of(tree) for word in re.findall(r"\w+", ast.unparse(annotation))}
