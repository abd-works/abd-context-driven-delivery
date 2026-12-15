"""A domain model and the bounded-context map beside it, both heading the same contexts and aggregates, read into a
knowledge graph of their own, for the specs of the node tools that write an edit of a context or an aggregate in both
(section_in_both_documents_spec, and its heavy budget spec on a larger shop, which ``shop_of`` writes)."""

from __future__ import annotations

from typing import Any, Callable

from harness.graph.declared_kinds_spec_support import FileOnGraph
from harness.graph.graph import Graph
from harness.graph.node_rename import NodeNotRenamable
from harness.graph.persistent_node import OwnLinesNotWritten

MODEL = ".context/domain-model.md"
MAP = ".context/bounded-context-map.md"


class BothDocuments(FileOnGraph):
    """The domain model and the bounded-context map, written as model and context_map, read into a graph of their own."""

    def __init__(self, model: str, context_map: str) -> None:
        self._map_text = context_map
        super().__init__("ddd", MODEL, model)

    def _read(self) -> Any:
        held = self.root / MAP
        if not held.is_file():
            held.write_text(self._map_text, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["ddd"], [MODEL, MAP])
        return graph.practices.named("ddd")

    @property
    def context_map(self) -> str:
        """The bounded-context map as it is now."""
        return (self.root / MAP).read_text(encoding="utf-8")

    def section(self, kind: type, path: str) -> Any:
        """A context or an aggregate of kind standing on the graph's node at path, which its tools edit."""
        return kind.from_graph_node(self.node(path), self.practice)

    def refused(self, edit: Callable[[], Any]) -> Exception | None:
        """What edit, a call of a node tool, was refused with, the graph as it held both documents before kept in
        ``held_before``; none when it was made."""
        self.held_before = self.held
        try:
            edit()
        except (OwnLinesNotWritten, NodeNotRenamable) as refusal:
            return refusal
        return None


def shop_of(contexts: int, aggregates: int) -> tuple[str, str]:
    """A domain model and its bounded-context map that both head contexts contexts, Context 1 on, each heading
    aggregates aggregates, Aggregate 1 on, each with its root and an identity: the dataset the heavy budget spec names
    by its size, built again the same on every run."""
    model, context_map = ["# Domain Model", ""], ["# Bounded Context Map", ""]
    for each in range(1, contexts + 1):
        model += [f"## Context {each} | custom", ""]
        context_map += [f"## Context {each} | custom", "", f"Where the work of context {each} is done.", ""]
        for held in range(1, aggregates + 1):
            name = f"Aggregate{each}x{held}"
            model += [f"### {name}", "", f"#### {name} <<Aggregate Root>> <<Entity>>", "", "------", f"+ id: {name}Id", ""]
            context_map += [f"### {name}", "", f"{name} - kept by context {each}", ""]
    return "\n".join(model), "\n".join(context_map)
