"""The links between aggregates a DDD document writes, named as a tool names them: the aggregates an aggregate's
integrations map to, and the aggregates that react to an event. Each is written in sections of the document rather than
as a fact of one node, so each kind says how its links are read off the graph and written in the sections."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.node_links import JoinedLinks

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode
    from harness.graph.schema_rules import PracticeSchema


class AggregateLinks(JoinedLinks):
    """*AggregateLinks* are a node's links of relation to aggregates its own document describes."""

    def __init__(self, relation: str) -> None:
        super().__init__(relation, relation)

    def refused(self, node: PersistentNode, path: str) -> str:
        """Why node cannot be linked to the aggregate at path; empty when it can."""
        target = self.target_of(node, path)
        if target is None:
            return super().refused(node, path)
        reading = target.practice.reading
        held, place = reading.document_place(node._graph_node), reading.document_place(target)
        if held is None or place is None or (held.file != place.file and not self.is_headed_in(held.file, target)):
            files = [f"{where.file} describes {each}" if where is not None else f"no document describes {each}" for where, each in ((held, node.graph_path), (place, path))]
            return f"{' and '.join(files)}, and a link joins what one document describes; write the aggregate's section in the document that says the link first"
        return self.refused_for(node, target)

    def is_headed_in(self, file: str, target: Node) -> bool:
        """Whether file, the document node is written in, heads target too, an aggregate another document describes
        first."""
        return False

    def refused_for(self, node: PersistentNode, target: Node) -> str:
        """Why the relation cannot join node to target, an aggregate of its document; empty when it can."""
        return ""


class MappedAggregates(AggregateLinks):
    """The aggregates of other bounded contexts an aggregate's integrations reach, each joined to it by a context
    mapping, which the DDD schema writes on the bounded context; so it says of no aggregate what it maps to."""

    def __init__(self) -> None:
        super().__init__("mappedTo")

    def types_for(self, schema: PracticeSchema, node_type: str) -> tuple[str, ...]:
        return ("Aggregate",)

    def led_to(self, node: Node) -> list[Node]:
        index = node.practice.reading.in_graph.edge_index
        mappings = [edge.parent for edge in index.reaching(node) if edge.kind == "local"]
        mappings.sort(key=lambda mapping: mapping.source.start_line or 0)
        return [edge.child for mapping in mappings for edge in index.from_parent("remote", mapping)]

    def refused_for(self, node: PersistentNode, target: Node) -> str:
        held = node._graph_node
        index = held.practice.reading.in_graph.edge_index
        if target is held:
            return "an aggregate maps to another, never to itself"
        if index.direct_parent(target) is index.direct_parent(held):
            return f"both are in {index.direct_parent(held).path}, and an integration crosses a bounded context; hold {target.name} by its identity as a property of the class that uses it"
        return ""


class EventConsumers(AggregateLinks):
    """The aggregates that react to a domain event."""

    def __init__(self) -> None:
        super().__init__("consumers")

    def is_headed_in(self, file: str, target: Node) -> bool:
        return target.path in target.practice.reading.domain_documents.paths_written_in(file)

    def refused_for(self, node: PersistentNode, target: Node) -> str:
        held = node._graph_node
        producer = held.practice.reading.in_graph.edge_index.direct_parent(held)
        return f"{target.path} publishes it, and an event tells other aggregates" if target is producer else ""
