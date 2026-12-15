"""The nodes of a practice by the files they name lines of: gathered from every node once, then only the nodes told
changed are looked at again, the answer being what a walk of every node would give."""

from types import SimpleNamespace

from expects import be_empty, be_true, equal, expect
from mamba import before, context, description, it

from harness.graph.nodes_by_file import NodesByFile

_MAP, _SCENARIOS, _MOVED = "story-map.md", "take_orders_story.test.md", "take_bookings_story.test.md"


class _Practice:
    """A practice holding a story written on the map and headed in a scenarios file, and a scenario read from that file,
    which counts how many times every node of it is read."""

    def __init__(self) -> None:
        self.practice = SimpleNamespace(reading=SimpleNamespace(facts_naming_lines=("written_in", "headed_in")))
        self.story = self.node(_MAP, headed_in=[[_SCENARIOS, 3]], written_in={"markdown": [_SCENARIOS, 3, 3]})
        self.scenario = self.node(_SCENARIOS)
        self.held = [self.story, self.scenario, SimpleNamespace(source=None, data={})]
        self.times_read = 0
        self.by_file = NodesByFile(self)

    def node(self, file: str, **facts) -> SimpleNamespace:
        return SimpleNamespace(source=SimpleNamespace(file=file), data=facts, is_named_only=False)

    def nodes(self) -> list[SimpleNamespace]:
        self.times_read += 1
        return list(self.held)

    def named_only(self) -> list[SimpleNamespace]:
        return []

    def holds_this(self, node: SimpleNamespace) -> bool:
        return any(each is node for each in self.held)

    def is_named_by(self, file: str, *nodes: SimpleNamespace) -> bool:
        found = self.by_file.naming(file)
        return len(found) == len(nodes) and all(any(each is node for each in found) for node in nodes)


with description("the nodes of a practice by the files they name lines of"):
    with before.each:
        self.practice = _Practice()
        self.practice.by_file.naming(_MAP)

    with it("should find a node by the file it is read from"):
        expect(self.practice.is_named_by(_MAP, self.practice.story)).to(be_true)

    with it("should find each node placed in a file by a fact too, once"):
        expect(self.practice.is_named_by(_SCENARIOS, self.practice.story, self.practice.scenario)).to(be_true)

    with it("should find each node that names one of several files, once"):
        found = self.practice.by_file.naming_where(lambda file: file.endswith(".md"))
        expect([sum(each is node for each in found) for node in (self.practice.story, self.practice.scenario)]).to(equal([1, 1]))
        expect(len(found)).to(equal(2))

    with it("should answer the files its nodes are read from"):
        expect(self.practice.by_file.read_from()).to(equal({_MAP, _SCENARIOS}))

    with it("should answer the files its nodes of one type are read from"):
        self.practice.story.type, self.practice.scenario.type = "Story", "Scenario"
        expect(self.practice.by_file.read_from(frozenset({"Scenario"}))).to(equal({_SCENARIOS}))

    with it("should find none for a file no node names"):
        expect(self.practice.by_file.naming("thin-slice.md")).to(be_empty)

    with context("once a node is read from another file"):
        with before.each:
            self.practice.scenario.source.file = _MOVED
            self.practice.by_file.changed(self.practice.scenario)

        with it("should find it by that file, and no longer by the file it left"):
            expect(self.practice.is_named_by(_MOVED, self.practice.scenario)).to(be_true)
            expect(self.practice.is_named_by(_SCENARIOS, self.practice.story)).to(be_true)

        with it("should read no other node again"):
            self.practice.by_file.naming(_MOVED)
            expect(self.practice.times_read).to(equal(1))

    with context("once a fact places a node in another file"):
        with before.each:
            self.practice.scenario.data["written_in"] = {"python": [_MOVED, 7, 9]}
            self.practice.by_file.changed(self.practice.scenario)

        with it("should find it by both files"):
            expect(self.practice.is_named_by(_MOVED, self.practice.scenario)).to(be_true)
            expect(self.practice.is_named_by(_SCENARIOS, self.practice.story, self.practice.scenario)).to(be_true)

    with context("once a node is let go of"):
        with before.each:
            self.practice.held.remove(self.practice.scenario)
            self.practice.by_file.changed(self.practice.scenario)

        with it("should find it by no file"):
            expect(self.practice.is_named_by(_SCENARIOS, self.practice.story)).to(be_true)

    with context("once a node is held"):
        with before.each:
            self.step = self.practice.node(_SCENARIOS)
            self.practice.held.append(self.step)
            self.practice.by_file.changed(self.step)

        with it("should find it by its file"):
            expect(self.practice.is_named_by(_SCENARIOS, self.practice.story, self.practice.scenario, self.step)).to(be_true)
