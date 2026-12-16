"""The nodes of a practice by the path each is at: gathered from every node once, then only the nodes told changed are
looked at again, the answer being what a gathering of every node would give."""

from types import SimpleNamespace

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.nodes_by_path import NodesByPath


class _Practice:
    """A practice holding a few nodes, which counts how many times every node of it is read."""

    def __init__(self) -> None:
        self.rule_run = SimpleNamespace(schema="schema")
        self.graph = SimpleNamespace(paths=SimpleNamespace(generation=0))
        self.on_map, self.in_scenarios = self._node("place-order"), self._node("place-order")
        self.cancelled = self._node("cancel-order")
        self.held = [self.on_map, self.in_scenarios, self.cancelled, self._node("story-map", FILE_NODE_TYPE)]
        self.times_read = 0
        # How many times the practice was asked to put the nodes of paths in its order.
        self.times_ordered = 0
        self.by_path = NodesByPath(self)

    def _node(self, path: str, type: str = "Story") -> SimpleNamespace:
        return SimpleNamespace(type=type, path=path)

    def nodes(self) -> list[SimpleNamespace]:
        self.times_read += 1
        return list(self.held)

    def named_only(self) -> list[SimpleNamespace]:
        return []

    def holds_this(self, node: SimpleNamespace) -> bool:
        return any(each is node for each in self.held)

    def in_held_order(self, groups: list[list[SimpleNamespace]]) -> None:
        self.times_ordered += 1
        for group in groups:
            group.sort(key=lambda node: next(index for index, each in enumerate(self.held) if each is node))

    def moved(self, node: SimpleNamespace, path: str) -> None:
        was, node.path = node.path, path
        self.by_path.changed(node, was)

    def is_at(self, path: str, *nodes: SimpleNamespace) -> bool:
        found = self.by_path.at(path)
        return len(found) == len(nodes) and all(each is node for each, node in zip(found, nodes))


with description("the nodes of a practice by path"):
    with before.each:
        self.practice = _Practice()
        self.practice.by_path.at("place-order")

    with it("should find every node at a path in the order the practice holds them"):
        expect(self.practice.is_at("place-order", self.practice.on_map, self.practice.in_scenarios)).to(equal(True))

    with it("should find no File node"):
        expect(self.practice.by_path.at("story-map")).to(be_empty)

    with context("once a node is renamed"):
        with before.each:
            self.practice.moved(self.practice.in_scenarios, "cancel-order")

        with it("should find it at its new path, in the order the practice holds the nodes there"):
            expect(self.practice.is_at("cancel-order", self.practice.in_scenarios, self.practice.cancelled)).to(equal(True))

        with it("should find at its old path only the nodes still there"):
            expect(self.practice.is_at("place-order", self.practice.on_map)).to(equal(True))

        with it("should read no other node again"):
            self.practice.by_path.at("cancel-order")
            expect(self.practice.times_read).to(equal(1))

        with it("should list every path in the order the practice holds its first node"):
            expect([path for path, _ in self.practice.by_path.all()]).to(equal(["place-order", "cancel-order"]))

    with context("once a node is renamed twice before a path is asked for"):
        with before.each:
            self.practice.moved(self.practice.cancelled, "refund-order")
            self.practice.moved(self.practice.cancelled, "return-order")

        with it("should find it at its last path alone"):
            expect([self.practice.by_path.at(path) for path in ("cancel-order", "refund-order")]).to(equal([[], []]))
            expect(self.practice.is_at("return-order", self.practice.cancelled)).to(equal(True))

    with context("once a node is let go of"):
        with before.each:
            self.practice.held.remove(self.practice.cancelled)
            self.practice.by_path.changed(self.practice.cancelled, "cancel-order")

        with it("should find it at no path"):
            expect(self.practice.by_path.at("cancel-order")).to(be_empty)

    with context("once a node is held"):
        with before.each:
            self.shipped = SimpleNamespace(type="Story", path="ship-order")
            self.practice.held.append(self.shipped)
            self.practice.by_path.changed(self.shipped, None)

        with it("should find it at its path"):
            expect(self.practice.is_at("ship-order", self.shipped)).to(equal(True))

    with context("once every path may have changed"):
        with before.each:
            self.practice.cancelled.path = "return-order"
            self.practice.graph.paths.generation += 1

        with it("should read every node again"):
            expect(self.practice.is_at("return-order", self.practice.cancelled)).to(equal(True))
            expect(self.practice.times_read).to(equal(2))

    with context("once more nodes changed than are worth looking at one by one"):
        with before.each:
            for number in range(300):
                self.practice.held.append(SimpleNamespace(type="Step", path=f"step-{number}"))
                self.practice.by_path.changed(self.practice.held[-1], None)

        with it("should read every node again, and find each"):
            expect(len(self.practice.by_path.at("step-299"))).to(equal(1))
            expect(self.practice.times_read).to(equal(2))


# Card a9d45fb6a011: a story test edited by hand reads again a few hundred of this repository's 16,000 Stories nodes, more
# than 256, so every node's path was worked out again, about 0.1 s; a practice that holds many nodes looks at a few hundred
# changed nodes one by one.
with description("the nodes of a practice holding thousands by path"):
    with before.each:
        self.practice = _Practice()
        self.practice.held.extend(SimpleNamespace(type="Step", path=f"held-{number}") for number in range(4000))
        self.practice.by_path.at("place-order")

    with context("once a few hundred nodes changed"):
        with before.each:
            for number in range(300):
                self.practice.held.append(SimpleNamespace(type="Step", path=f"step-{number}"))
                self.practice.by_path.changed(self.practice.held[-1], None)

        with it("should look at only those nodes again"):
            self.practice.by_path.at("step-299")
            expect(self.practice.times_read).to(equal(1))

        with it("should find each"):
            expect(len(self.practice.by_path.at("step-299"))).to(equal(1))

    # Card a9d45fb6a011: a refresh puts the nodes it read again in source order among the others, and every node's path
    # was worked out again after it, about 0.1 s of a story test edited by hand on this repository.
    with context("once a few nodes are put in another place in the practice's order"):
        with before.each:
            held = self.practice.held
            held.remove(self.practice.on_map)
            held.insert(2, self.practice.on_map)
            self.practice.by_path.put_in_order([self.practice.on_map])

        with it("should find them at their paths in the practice's order"):
            expect(self.practice.is_at("place-order", self.practice.in_scenarios, self.practice.on_map)).to(equal(True))

        with it("should look at only those nodes again"):
            self.practice.by_path.at("place-order")
            expect(self.practice.times_read).to(equal(1))

    # Card 94ec19ac1b39: each node at a path held with others found its place by walking every node of its type, 3,897
    # walks of the 16,000 nodes a type holds, 1.5 s of the 3.9 s check of one file on this repository.
    with context("once nodes at several shared paths changed"):
        with before.each:
            for number in range(3):
                self.practice.held.append(SimpleNamespace(type="Step", path=f"held-{number}"))
                self.practice.by_path.changed(self.practice.held[-1], None)

        with it("should have the practice put every changed path in its order at once"):
            self.practice.by_path.at("held-2")
            expect(self.practice.times_ordered).to(equal(1))
