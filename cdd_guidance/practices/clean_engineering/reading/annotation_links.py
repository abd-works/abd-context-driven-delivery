"""The annotations the code's decorators name, each one node for its definition, and the ``annotatedWith`` edge from each
class, operation and property of Python code to each annotation its own decorators name. A decorator is resolved
through the imports of the file that uses it, following a package's re-exports to the file that declares it, never by
its name alone."""

from __future__ import annotations

import builtins
import re
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, NamedTuple

from harness.graph.graph import Node, Source
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity

from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES
from cdd_guidance.practices.source_code import STAR, ClassReference

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading

ANNOTATION_TYPE = "Annotation"
ANNOTATED_WITH = "annotatedWith"
# The fact on an annotation node holding its identity: the dotted path of the module that declares it, then its name.
IDENTITY_FACT = "identity"
# The node types whose own decorators the read links to the annotations they name.
_ANNOTATED_TYPES = ("OoadClass", "Operation", "Property")
# The module Python's own definitions are read from, and the parts of a property a decorator read from it names.
_BUILTINS = "builtins"
_PROPERTY_PARTS = frozenset({"setter", "getter", "deleter"})
# What a module-level assignment that declares an annotation assigns: a class, or an instance of one, on its own line.
_DECLARED_AS = re.compile(r"[ \t]*(?P<cls>[A-Z]\w*(?:\.[A-Z]\w*)*)[ \t]*(?:\([^\n]*\))?[ \t]*(?:#[^\n]*)?(?=\n|$)")


class Annotation(NamedTuple):
    """<<Value Object>> One definition a decorator names: the dotted path of the module that declares it, its name
    there, the project's file that declares it (empty for a module outside the project), and the class the declaration
    assigns, as written."""

    module: str
    name: str
    file: str = ""
    class_written: str = ""
    line: int = 1

    @property
    def identity(self) -> str:
        return f"{self.module}.{self.name}"


class AnnotationLinks:
    """The annotations the code's decorators name: one node for each definition, joined by the dotted path of the module
    that declares it and its name, and an annotatedWith edge from each class, operation and property to each annotation
    its own decorators name, resolved through the imports of the file that uses it."""

    def __init__(self, reading: "GraphReading") -> None:
        self._reading = reading
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._index = reading.code_index
        self._root = Path(self._in_graph.source_root)
        # The definition each decorator written in a file names, by the file, the object it is read from and its name,
        # worked out once for the read: a file uses the same decorator on many members.
        self._meant: dict[tuple[str, str, str], Annotation | None] = {}

    def link(self) -> None:
        """Link each class, operation and property of the Python files the read links (*RelinkedFiles*) to each
        annotation its own decorators name; a decorator that names no definition the read can tell links none."""
        relinked = self._reading.relinked_files
        for kind in _ANNOTATED_TYPES:
            for node in self._in_graph.nodes(kind):
                if relinked.links(node.source.file):
                    self._link_node(node)

    def link_again(self, class_node: Node) -> None:
        """Link class_node, a class an edit just wrote, and each of its members again to the annotations their
        decorators name now: an edit takes a member's decorators from its code in place, as `@staticmethod` made
        `@classmethod`, without the file being read again."""
        edges = self._graph.edges
        nodes = [class_node, *(edge.child for kind in ("owns", "properties") for edge in edges.from_parent(kind, class_node))]
        index = self._in_graph.edge_index
        index.drop_edges([edge for node in nodes for edge in index.leaving(node) if edge.kind == ANNOTATED_WITH])
        for node in nodes:
            self._link_node(node)

    def declared_as(self, class_node: Node) -> list[Node]:
        """The annotation node of each declaration of class_node's file that assigns class_node, or an instance of it, to
        a module-level name (`mcp = Mcp`), in the order the file writes them: an annotation kept from its declaration, so
        it is there before any decorator uses it. The class a declaration assigns is joined to class_node by the file's
        own reading of that class, never by its name alone."""
        file = class_node.source.file if class_node.source is not None else ""
        if not file.endswith(".py"):
            return []
        declared = []
        for name in self._index.answers.declarations_of(file).names_assigned():
            found = self._declared_in(file, name)
            if found is not None and self._index.file(file).class_named(found.class_written) is class_node:
                declared.append(self._node_of(found))
        return declared

    def _link_node(self, node: Node) -> None:
        """Link node, a class, operation or property of Python code, to each annotation its own decorators name."""
        file = node.source.file if node.source is not None else ""
        if not file or not file.endswith(".py"):
            return
        for written in node.get_fact("annotations") or []:
            found = self._meant_in(file, written)
            if found is not None:
                self._graph.edges.relate(ANNOTATED_WITH, node, self._node_of(found))

    def _meant_in(self, file: str, written: dict) -> Annotation | None:
        """The definition the decorator written, in file, names."""
        key = (file, written.get("object", ""), written.get("name", ""))
        if key not in self._meant:
            self._meant[key] = self._resolved(file, key[1], key[2])
        return self._meant[key]

    def _resolved(self, file: str, held_on: str, name: str) -> Annotation | None:
        """The definition name names, read from held_on when the decorator writes an object: a module file imports
        whole, else a property whose setter, getter or deleter it is; with none, the one file declares or imports, else
        Python's own."""
        if held_on:
            module = self._index.file(file).module_named(held_on)
            if module is not None:
                return self._in_module(module, name, file, frozenset())
            return Annotation(_BUILTINS, f"property.{name}") if name in _PROPERTY_PARTS else None
        return self._in_file(file, name, frozenset()) or (Annotation(_BUILTINS, name) if hasattr(builtins, name) else None)

    def _in_file(self, file: str, name: str, seen: frozenset) -> Annotation | None:
        """The definition of name file declares by a module-level assignment, else the one an import of file brings
        in, followed through each package that passes it on; each file is followed once, so a cycle of imports ends."""
        if file in seen:
            return None
        declared = self._declared_in(file, name)
        if declared is not None:
            return declared
        for reference in self._index.file(file).imports:
            if reference.name in (name, STAR):
                found = self._in_module(reference.source, name, file, seen | {file}, passed_on=reference.name == name)
                if found is not None:
                    return found
        return None

    def _in_module(self, module: str, name: str, importer: str, seen: frozenset, passed_on: bool = True) -> Annotation | None:
        """The definition of name the module importer names declares or passes on: of a module outside the project, the
        one its dotted path names, when the import names name itself."""
        files = [path for path in self._index.import_roots.files_of(ClassReference(module, name), importer) if (self._root / path).is_file()]
        for path in files:
            found = self._in_file(path, name, seen)
            if found is not None:
                return found
        return Annotation(module.replace("/", "."), name) if not files and passed_on else None

    def _declared_in(self, file: str, name: str) -> Annotation | None:
        """The annotation file declares as name: a module-level assignment of a lower-case name to a class or an
        instance of one (`agent_tool = AgentToolAnnotation`, `subAgent = SubAgentAnnotation()`)."""
        if not name[:1].islower():
            return None
        declarations = self._index.answers.declarations_of(file)
        assigned = declarations.assigned(name)
        if assigned is None:
            return None
        value = _DECLARED_AS.match(declarations.code, assigned.end())
        if value is None:
            return None
        line = declarations.code.count("\n", 0, assigned.start()) + 1
        return Annotation(_dotted(file), name, file, value.group("cls"), line)

    def _node_of(self, found: Annotation) -> Node:
        """The annotation node of found, by its identity, which is its name too, so two annotations of one name in two
        modules, or a built-in one and a project's, are never at one path: one held already, else one made at the file that declares it,
        held by its name alone while the graph has not read that file, or with no file for a module outside the
        project."""
        node_id = f"clean_engineering:{ANNOTATION_TYPE}:{found.identity}"
        held = self._in_graph.node(node_id)
        if held is not None:
            return held
        if not found.file:
            node = self._made(node_id, found, Location())
        elif self._graph.reads.has_read(self._root / found.file):
            node = self._made(node_id, found, Location(found.file, found.line, found.line))
            self._link_class(node, found)
        else:
            node = self._in_graph.add_named(ANNOTATION_TYPE, found.identity, node_id, Location(found.file, found.line, found.line))
        node.set_fact(IDENTITY_FACT, found.identity)
        if found.file:
            self._graph.edges.link("owns", self._folder_of(found.file), node)
        return node

    def _made(self, node_id: str, found: Annotation, location: Location) -> Node:
        node = Node(self._in_graph.practice, NodeIdentity(type=ANNOTATION_TYPE, node_id=node_id, name=found.identity), Source.from_root(self._in_graph.source_root, location))
        return self._in_graph.add(node, node_id, location)

    def _link_class(self, node: Node, found: Annotation) -> None:
        """Link node to the class its declaration assigns, or makes an instance of, when the graph holds it."""
        written = self._index.file(found.file).class_named(found.class_written)
        if written is not None:
            self._graph.edges.relate("hasType", node, written)

    def _folder_of(self, file: str) -> Node:
        """The module or package nearest above file, else the practice's root."""
        for above in PurePosixPath(file).parents:
            for kind in FOLDER_TYPES:
                folder = self._in_graph.node(f"clean_engineering:{kind}:{above.as_posix()}")
                if folder is not None:
                    return folder
        return self._in_graph.root


def _dotted(file: str) -> str:
    """The dotted path of the Python module at file, from the source root: a package's `__init__.py` is the package."""
    path = PurePosixPath(file).with_suffix("")
    parts = path.parts[:-1] if path.name == "__init__" else path.parts
    return ".".join(parts)
