"""formats-share-identity across the files of one practice: nodes that carry one identity are one node, so the rule
finds a copied identity in one file, one identity on two types of node, and a rename carried into one file only."""

from expects import contain, equal, expect, have_length
from mamba import context, description, it

from harness.graph.formats_share_identity import FormatsShareIdentity
from harness.graph.graph import Node, Source
from harness.graph.saved_graph import NodeIdentity


class _Practice:
    """What the rule reads of a practice: its index of the nodes that carry each identity, held in order."""

    def __init__(self, *nodes: Node) -> None:
        self._nodes = list(nodes)
        self.practice = self
        self.reading = self
        self.in_graph = self

    def nodes_with_identity(self, identity: str) -> list[Node]:
        return [node for node in self._nodes if node.identity == identity]


def _node(type: str, name: str, identity: str, file: str) -> Node:
    return Node(None, NodeIdentity(type=type, node_id=f"{file}:{name}", name=name, identity=identity), Source(file, 1, 1))


def _found(*nodes: Node) -> list[str]:
    practice = _Practice(*nodes)
    return [finding.message for node in nodes for finding in FormatsShareIdentity().check(node, practice)]


with description("formats-share-identity across a practice's files"):
    with context("with one node read from two formats under one name"):
        with it("should find nothing"):
            expect(_found(_node("Scenario", "pays a bill", "sc-000001", "pay.md"), _node("Scenario", "pays a bill", "sc-000001", "pay_story.test.py"))).to(equal([]))

    with context("with a rename carried into one format only"):
        with it("should name both names and both files"):
            found = _found(_node("Scenario", "pays a bill", "sc-000001", "pay.md"), _node("Scenario", "settles a bill", "sc-000001", "pay_story.test.py"))
            expect(found[0]).to(contain("'pays a bill' in pay.md", "'settles a bill' in pay_story.test.py"))

    with context("with one identity on two types of node"):
        with it("should name both types"):
            found = _found(_node("Story", "Pay", "st-000001", "story-map.md"), _node("Scenario", "Pay", "st-000001", "pay.md"))
            expect(found[0]).to(contain("a Story in story-map.md and a Scenario in pay.md"))

    with context("with one identity copied onto two nodes of one file"):
        with it("should find it once, on the copy"):
            expect(_found(_node("Story", "Pay", "st-000001", "story-map.md"), _node("Story", "Refund", "st-000001", "story-map.md"))).to(have_length(1))

    with context("with nodes that carry no identity"):
        with it("should find nothing"):
            expect(_found(_node("Story", "Pay", "", "story-map.md"), _node("Story", "Pay", "", "story-map.md"))).to(equal([]))
