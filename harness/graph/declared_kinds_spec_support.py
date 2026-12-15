"""Spec support for the tools a kind of node gets by declaring what is edited: *Shelf*, an example kind that declares
every edit, ``asked_by``, what a declared tool asks the base node for, and *FileOnGraph*, one small file of any practice
read into a knowledge graph of its own, so a practice proves a declared tool on its own file in a few lines."""

from __future__ import annotations

import inspect
import shutil
from pathlib import Path
from typing import Any

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.graph.graph import Graph
from harness.graph.node_links import WrittenLinks
from harness.graph.persistent_node import PersistentNode
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class Shelf(PersistentNode):
    """A shelf, which declares what is edited of it and writes no tool."""

    _semantic_type_name = "Shelf"
    editable_fields = {"width": int, "label": str}
    editable_links = {"shows": WrittenLinks("shows", "shown")}
    child_kinds = {"Drawer": {}, "PriceTag": {"currency": str, "amounts": dict}}
    movable_under = ("Bookcase",)
    ordered_under = ("Bookcase",)
    tool_details = {"edit_field": "The label is what a customer reads."}


class _Asked:
    """What a declared tool is called on: it answers with what the tool asked the base node for."""

    def added(self, *asked: Any) -> tuple:
        return asked

    field_edited = linked = unlinked = relinked = moved_under = moved_before = removed = added

    def parent_at(self, path: str) -> str:
        return f"the node at {path}"


def asked_by(kind: type[PersistentNode], tool: str, *given: Any, **named: Any) -> tuple:
    """What tool, a declared tool of kind called with given, asks the base node for."""
    return inspect.unwrap(getattr(kind, tool))(_Asked(), *given, **named)


class FileOnGraph:
    """One file of one practice, holding text, read into a knowledge graph of its own."""

    def __init__(self, practice: str, file: str, text: str) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        self._key, self._relative = practice, file
        self._file = self.root / file
        self._file.parent.mkdir(parents=True)
        self._file.write_text(text, encoding="utf-8", newline="\n")
        self.practice = self._read()

    def _read(self) -> Any:
        graph = Graph()
        graph.load_files(str(self.root), [self._key], [self._relative])
        return graph.practices.named(self._key)

    def node(self, path: str) -> Any:
        """The graph's node at path."""
        return self.practice.reading.in_graph.node_at_path(path)

    def standing(self, kind: type[PersistentNode], path: str) -> Any:
        """A node of kind standing on the graph's node at path, which its tools edit."""
        return kind.from_graph_node(self.node(path), self.practice)

    @property
    def text(self) -> str:
        """The file as it is now."""
        return self._file.read_text(encoding="utf-8")

    @property
    def held(self) -> list:
        """What the graph holds of the file now; equal to ``read_afresh`` when an edit left the graph as a read does."""
        return _said(self.practice)

    @property
    def read_afresh(self) -> list:
        """What a graph that reads the file as it is now holds of it."""
        return _said(self._read())

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _said(practice: Any) -> list:
    """Every node the graph holds of practice, at its path, its lines and its facts, and every edge, each node's
    children in their order but for the File node's, which holds every node of the file in the order they were read."""
    in_graph = practice.reading.in_graph
    nodes = sorted((node.path, node.type, node.source.start_line, node.source.end_line, str(node.facts)) for node in in_graph.nodes() if node.source is not None)
    edges = [(node.path, kind, [edge.child.path for edge in in_graph.edge_index.from_parent(kind, node)]) for node in in_graph.nodes() for kind in in_graph.edge_index.kinds]
    return [*nodes, *sorted((path, kind, sorted(children) if kind == "holds" else children) for path, kind, children in edges if children)]
