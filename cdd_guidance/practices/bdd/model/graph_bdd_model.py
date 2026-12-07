"""A BDD model read from a saved knowledge graph: the realization fidelity drawn from what the graph knows.

The behavior tree is the graph's `bdd` nodes, read by following the `descriptions`, `contexts`, and `observations` edges
from each spec. Each observation's call graph starts at what its `invokes` edges name, and each call is followed
through the interactions of the operation the Clean Engineering model documents describe, which the Clean Engineering
practice holds: the card of a class is the one the class's node is written at in a model document, which the identity
the card and the code share gives it, and each interaction names the class it calls by a link to that class's heading.
A code member's class is the node that owns it, and its parameters are the `Parameter` nodes its `hasParameter` edges
lead to. The saved file is read back into the graph's own nodes and edges, the way the
graph reloads it, so this model asks nodes for their facts and edges for their ends and never reads the file's layout.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.nodes import DescribeBlock
from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.clean_engineering.model import Operation
from cdd_guidance.practices.clean_engineering.model import Property
from cdd_guidance.practices.clean_engineering.measures.read_facts import parameters_of
from cdd_guidance.practices.clean_engineering.reading.call_links import LINKED_MEMBER, ModelHeadings
from harness.graph.edge import Edge
from harness.graph.graph import Graph, Node
from harness.graph.saved_graph import SavedGraph

# Following interactions further than this many calls deep adds lines nobody reads; a cycle is cut where it repeats.
_DEEPEST_CALL = 6
NO_OPERATION = "// the graph holds no operation this observation calls"
_CHILD_EDGES = ("contexts", "observations")
# A member a call reaches: the node of the class that owns it and the member's own name.
Member = tuple[Node, str]
# The members a call graph has followed to reach a call, outermost first, ending with the member called; the members
# before it are the call's depth.
CallPath = tuple[Member, ...]
# The files a model document is written in.
_MODEL_DOCUMENT_SUFFIX = ".md"


class GraphBddModel(BddModel):  # id:cl-0h2zae
    """Reads a saved graph (`SavedGraph.from_graph`, `graph.save_json`) into descriptions whose observations carry their realization."""

    def parse(self, text: str, file: str = "") -> "GraphBddModel":
        graph = Graph()
        graph.practices.restore(SavedGraph.from_text(text))
        self._graph = graph
        bdd = graph.practices.of(self.practice_kind)
        self._clean = bdd.reading.clean_engineering_reading
        self._headings = ModelHeadings(self._clean) if self._clean is not None else None
        for spec in sorted(bdd.reading.in_graph.nodes("Spec"), key=lambda node: node.source.file):
            for saved in self._in_file_order(graph.edges.from_parent("descriptions", spec)):
                self._read_block(saved, self.add_child("description", saved.name))
        return self

    def _read_block(self, saved: Node, block: DescribeBlock) -> None:
        """The saved block's contexts and observations, in the order its file has them, under block."""
        children = self._in_file_order(edge for kind in _CHILD_EDGES for edge in self._graph.edges.from_parent(kind, saved))
        for order, child in enumerate(children, start=1):
            if child.type == "Observation":
                block.add_child("it", child.name, order).call_graph = self._realization(child)
            else:
                self._read_block(child, block.add_child("context", child.name, order))

    def _in_file_order(self, edges: Iterable[Edge]) -> List[Node]:
        return sorted((edge.child for edge in edges), key=lambda node: (node.source.start_line, -node.source.end_line))

    def _realization(self, observation: Node) -> CallGraph:
        entries = CallGraph()
        for edge in self._graph.edges.from_parent("invokes", observation):
            member = edge.child
            owner = self._graph.edges.direct_parent(member)
            if owner is not None:
                entries.extend(self._call(((owner, member.name),), member))
        if not entries:
            entries.add_line(NO_OPERATION, 0)
        return entries

    def _call(self, path: CallPath, code: Optional[Node]) -> CallGraph:
        """A call on the last member of path, reached through the members before it, then the interactions the model
        gives it, then what it returns."""
        owner, name = path[-1]
        depth = len(path) - 1
        described, document = self._described(owner, name)
        # A described property, a described getter, and a getter's code node all read as a property.
        subject = described if described is not None else code
        is_property = subject is not None and subject.type == "Property"
        signature = ", ".join(f"{label}: {kind}" if kind else label for label, kind in self._parameters(described, code))
        entries = CallGraph()
        entries.add_line(f"-> {owner.name}.{name}" if is_property else f"-> {owner.name}.{name}({signature})", depth)
        if depth < _DEEPEST_CALL and described is not None:
            entries.extend(self._interactions(described, document, path))
        returns = described.value_type.strip() if described is not None else ""
        if returns:
            entries.add_line(f"<- {returns}", depth)
        return entries

    def _described(self, owner: Node, name: str) -> tuple[Operation | Property | None, str]:
        """The member called name the card of owner declares, an operation before a property, with the model document
        that holds the card; none when no card is written for owner, a card being the class's node's place in a model
        document."""
        place = next((place for place in owner.places.values() if place.file.endswith(_MODEL_DOCUMENT_SUFFIX)), None)
        model = self._clean.model_documents.model_of(place.file) if self._clean is not None and place is not None else None
        card = next((oclass for oclass in model.every_class() if oclass.line == place.line), None) if model is not None else None
        if card is None:
            return None, ""
        return next((member for member in [*card.operations, *card.properties] if member.name == name), None), place.file

    def _interactions(self, described: Operation | Property, document: str, path: CallPath) -> CallGraph:
        """The calls the model gives a described member, each with its own interactions, one level below path; a member
        already on path is not followed again."""
        found = CallGraph()
        for interaction in described.callees:
            callee = self._member_linked(interaction, document)
            if callee is not None and callee not in path:
                found.extend(self._call((*path, callee), self._code_member(*callee)))
        return found

    def _member_linked(self, interaction: str, document: str) -> Optional[Member]:
        """`[Repo](repo-model.md#repo).switch_branch(name)`, written in document, as (the class at the heading its link
        opens, the member); None for a call that names its class in plain words, since words name no heading."""
        match = LINKED_MEMBER.match(interaction)
        owner = self._headings.class_at(document, match.group("file"), match.group("anchor")) if match and self._headings else None
        return (owner, match.group("member")) if owner is not None else None

    def _parameters(self, described: Operation | Property | None, code: Optional[Node]) -> List[tuple[str, str]]:
        """Each parameter's name and type: the model's when it describes the member, else the code's."""
        if isinstance(described, Operation):
            return [(parameter.name, (parameter.type_hint or "").strip()) for parameter in described.parameters]
        if described is not None or code is None:
            return []
        return [(parameter.name, (parameter.get_fact("type_hint") or "").strip()) for parameter in parameters_of(code)]

    def _code_member(self, owner: Node, name: str) -> Optional[Node]:
        """The member called name the code of owner declares, when the graph loaded it."""
        owned = (edge.child for edge in self._graph.edges.from_parent("owns", owner))
        return next((member for member in owned if member.name == name and not member.source.file.endswith(_MODEL_DOCUMENT_SUFFIX)), None)
