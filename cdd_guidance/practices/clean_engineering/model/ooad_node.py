"""OoadNode — the base of every Clean Engineering model object: a module, a class, a member, a parameter, an invariant.

It sits in its own module so the members (``property``, ``operation``) and the classes and modules that hold them
(``base_class_model``) all build on it, and the dependency runs one way: ``base_class_model`` imports the members, and
no member imports ``base_class_model``."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Optional

from harness.agent_tools import agent_tool
from harness.agent_tools.agent_tools import tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import hosted_only
from harness.graph.change_log import NodeChange
from harness.graph.graph import Graph
from harness.graph.node_lines import NodeLines
from harness.graph.node_names import NodeNames
from harness.graph.persistent_node import PersistentNode, persisted
from harness.installation.data_class import SourceFile, data_field, identity
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.practices.clean_engineering.model.translation import TranslationError

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.guidance.guidance import PracticeGuidance


class OoadNodeNotFound(LookupError):
    """A tool named a node of a Clean Engineering model by a file and a path the knowledge graph holds no such node at."""

    def __init__(self, file: str, path: str, kind: type) -> None:
        super().__init__(f"no {kind.__name__} at {path!r} in {file}, as the knowledge graph reads it")
        self.file = file
        self.path = path
        self.kind = kind


class OwnLinesNotWritten(Exception):
    """A node was edited whose format cannot yet write the edit on its own lines, such as a class read from code, or
    whose own lines do not write what the edit changes; the edit is refused, and nothing is written."""

    def __init__(self, node: "OoadNode", edit: str) -> None:
        super().__init__(f"{node.lines_format} cannot write the {edit} of {type(node).__name__} {node.name} on its own lines in {node.change_file}")
        self.node = node
        self.edit = edit


@hosted_only
@identity("file", "node_path")
class OoadNode(PersistentNode):
    _semantic_type_name: str = "OoadNode"
    _belongs = {
        ("OoadClass", "Module"),
        ("OoadClass", "CleanEngineeringModel"),
        ("Module", "Module"),
        ("Module", "CleanEngineeringModel"),
        ("Operation", "OoadClass"),
        ("Property", "OoadClass"),
        ("Concept", "OoadClass"),
        ("Parameter", "Operation"),
        ("Invariant", "Operation"),
        ("Invariant", "Property"),
    }

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)

    def translate_from(self, source: "OoadNode") -> None:
        """Become source, which is this node's kind or a kind built on it, such as a DDD entity for a class."""
        kinds = {getattr(kind, "_semantic_type_name", None) for kind in type(source).__mro__}
        if self.semantic_type() not in kinds:
            raise TranslationError(
                f"Cannot translate from {source.semantic_type()} into {self.semantic_type()}"
            )
        self.update_self(source)
        self.reconcile_children(source)

    def update_self(self, source: "OoadNode") -> None:
        raise NotImplementedError(f"{type(self).__name__} must implement update_self")

    def reconcile_children(self, source: "OoadNode") -> None:
        """Make each child list this node holds the matching list of source's; a node with no children has none."""

    def declares(self, member: "OoadNode") -> bool:
        """True when member is one of this node's own operations or properties; only a class declares members."""
        return False

    # -- edits a person or an agent makes through the model's node tools --------------------------------------------
    # A tool names a node by the file the knowledge graph read it from and its path there; each edit persists itself
    # (*PersistentNode*): kept in the graph's change log, made on the node in the graph, and written on its own lines.

    @property
    @data_field
    def file(self) -> Annotated[str, SourceFile]:
        """The file the knowledge graph read this node from, as a path from the project."""
        return self.change_file

    @property
    @data_field
    def node_path(self) -> str:
        """Its path on the knowledge graph, which its tools name it by with its file."""
        return self.change_path

    @property
    def persisted_on(self) -> Graph:
        return self._graph_node.practice.reading.graph

    @property
    def change_file(self) -> str:
        source = self._graph_node.source
        return source.file if source is not None else ""

    @property
    def change_path(self) -> str:
        return self._graph_node.path

    @property
    def formats_active(self) -> list[str]:
        practice = self._graph_node.practice
        return list(dict.fromkeys(format for fidelity in practice.fidelities for format in fidelity.session_output.chosen_formats))

    @classmethod
    @tool_subject
    def load(cls, file: str, node_path: str, *, call: ToolCall) -> "OoadNode":
        """The node at node_path read from file, as the knowledge graph of the session the call works in holds it now."""
        session = call.session
        held = session.paths.path_named(file)
        graph = session.session_graph
        graph.current_of(graph.graph.practices.of(cls.practice_class).key, [held], call)
        # The practice as the graph holds it once loaded, which a graph loaded from its saved JSON made anew.
        practice = graph.graph.practices.of(cls.practice_class)
        in_graph = practice.reading.in_graph
        read_from = Path(os.path.relpath(held, in_graph.source_root)).as_posix()
        found = next((node for node in in_graph.nodes_at_path(node_path) if node.type == cls._semantic_type_name and node.source is not None and node.source.file == read_from), None)
        if found is None:
            raise OoadNodeNotFound(file, node_path, cls)
        return found if isinstance(found, cls) else cls.from_graph_node(found, practice)

    @classmethod
    def from_graph_node(cls, node: Node, practice: PracticeGuidance) -> "OoadNode":
        """This kind of model object standing on node, a plain node of the knowledge graph, such as one a graph built in
        a worker or loaded from its saved JSON holds; its edits are made on node."""
        return cls(node.name, 1).standing_on(node)

    def standing_on(self, node: Node) -> "OoadNode":
        """This object made to stand on node, the knowledge graph's node of it, whose lines and name its edits change."""
        self._graph_node = node
        return self

    @classmethod
    def replayed_at(cls, change: NodeChange, call: ToolCall) -> "OoadNode":
        """The node at the change's path in its file, as the session's knowledge graph holds it now."""
        return cls.load(change.file, change.node_path, call=call)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "OoadNode":
        """Rename this node: its own lines in its file name it name, every other line as it was, and the knowledge
        graph calls it name; answer the node."""
        node = self._graph_node
        self.renamed_on_own_lines(NodeLines(node, self.persisted_on.file_texts), name)
        NodeNames(node.practice.reading.in_graph).call(node, name)
        if node is not self:
            self.name = name
        return self

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name on lines, this node's own lines in its file, as its format writes its name; a format's node class
        says how, and a node no format's class writes refuses the rename (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(self, "rename")

    @property
    def _graph_node(self) -> Node:
        """The node of the knowledge graph this object stands on: itself when the graph holds it as its practice read
        it, else the plain node it was made for (``standing_on``)."""
        return self.__dict__.get("_stands_on", self)

    @_graph_node.setter
    def _graph_node(self, node: Node) -> None:
        self._stands_on = node
