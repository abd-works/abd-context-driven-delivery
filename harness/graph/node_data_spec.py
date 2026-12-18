"""The graph's node, edge and source as the data every view is sent: one shape for each, the model's own fields under
the model's own names, so a view outside Python reads the same objects the agent does (card 7f8b9ec61c8f)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES as SHOP_FILES, MAP, SLICE

from harness.graph.edge import Edge, EdgeType
from harness.graph.explorer import ExplorerEntry, FilteredNode
from harness.graph.graph import Node, RelationshipGroup, Source
from harness.graph.node_metric import NodeMetric
from harness.graph.saved_graph import NodeIdentity
from harness.graph.spec_support import reopened_from_save
from harness.installation.data_class import data_field, data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Seed: Lamp.switch_on, on lines 10 to 16 of desk/lamp.py, calls Bulb.light on line 14; neither is held by a practice.
SWITCH_ON = NodeIdentity(type="Operation", node_id="desk/lamp.py::Lamp.switch_on", name="switch_on", identity="op-swon01")
LIGHT = NodeIdentity(type="Operation", node_id="desk/lamp.py::Bulb.light", name="light")


class Lamp(Node):
    """A node of a practice's model, with data of its own beyond the graph's."""

    @property
    @data_field
    def wattage(self) -> int:
        return 40


with description("a node of the graph sent as data"):
    with before.all:
        self.switch_on = Node(None, SWITCH_ON, Source("desk/lamp.py", 10, 16))
        self.light = Node(None, LIGHT, Source("desk/lamp.py", 20, 22))

    with it("should send its id, name, type, the label a person reads it by, what a page asks before removing it, practice, source, and the path and file its tools name it by under the model's names"):
        expect(data_of(self.switch_on)).to(equal({
            "node_id": "desk/lamp.py::Lamp.switch_on",
            "name": "switch_on",
            "type": "Operation",
            "type_label": "Operation",
            "removal_question": 'Delete the operation "switch_on"? Are you sure?',
            "practice": "",
            "source": {"file": "desk/lamp.py", "start_line": 10, "end_line": 16},
            "path": "switch-on",
            "file_named_by_tools": "",
        }))

    with context("holding nodes of two kinds directly under it, and a group of its edges"):
        with before.all:
            self.desk = Node(None, NodeIdentity(type="Module", node_id="desk", name="desk"), Source("desk/lamp.py", 1, 1))
            classes = [Node(None, NodeIdentity(type="OoadClass", node_id=f"desk/lamp.py::{name}", name=name), Source("desk/lamp.py", 1, 1)) for name in ("Lamp", "Bulb")]
            module = Node(None, NodeIdentity(type="Module", node_id="desk/shade", name="shade"), Source("desk/shade.py", 1, 1))
            group = RelationshipGroup(None, NodeIdentity(type="invokes", node_id="desk::invokes", name="invokes"), None)
            self.desk.children.extend([*classes, module, group])

        with it("should ask whether to delete it with each kind under it counted, its group of edges left out"):
            expect(data_of(self.desk)["removal_question"]).to(equal('Delete the module "desk", with 2 classes and 1 module? Are you sure?'))

    with context("joined to another by an edge"):
        with it("should send the edge's kind, display, the ids of its ends and its facts"):
            edge = Edge(EdgeType("invokes", 0, "relationship"), self.switch_on, self.light, {"named_on": ["14"]})
            expect(data_of(edge)).to(equal({
                "kind": "invokes",
                "display": "relationship",
                "parent": "desk/lamp.py::Lamp.switch_on",
                "child": "desk/lamp.py::Bulb.light",
                "facts": {"named_on": ["14"]},
            }))

    with context("answered at a place in the explorer tree"):
        with it("should send the node itself, not a copy of its fields"):
            sent = data_of(ExplorerEntry(self.switch_on, label="switch_on"))
            expect((sent["node"], "node_id" in sent)).to(equal((data_of(self.switch_on), False)))

        with context("that is a node of a practice's model, with data of its own"):
            with it("should send the node as the graph holds it, without the model's own data"):
                lamp = Lamp(None, SWITCH_ON, Source("desk/lamp.py", 10, 16))
                expect(data_of(ExplorerEntry(lamp, label="switch_on"))["node"]).to(equal(data_of(self.switch_on)))

    with context("found by a filter under another node, with one below it"):
        with before.all:
            self.lamp = Node(None, NodeIdentity(type="OoadClass", node_id="desk/lamp.py::Lamp", name="Lamp"), Source("desk/lamp.py", 1, 30))
            self.lamp.children.append(self.switch_on)
            self.switch_on.children.append(self.light)
            self.found = data_of(FilteredNode(self.switch_on, [self.lamp], [], [NodeMetric("speed", "speed in s", 0.17, 0.3)]))

        with it("should name the nodes above it by their ids, which names alone cannot tell apart"):
            expect(self.found["ancestors"]).to(equal(["desk/lamp.py::Lamp"]))

        with it("should send its metrics, as its entry in the explorer tree does"):
            expect([metric["said"] for metric in self.found["metrics"]]).to(equal(["speed in s: 0.17, limit 0.3"]))

        with it("should name the nodes below it by their ids"):
            expect(self.found["children"]).to(equal(["desk/lamp.py::Bulb.light"]))


# Card bb0bf9742c04, from the review of 8b9213ee7496: a restarted server holds each node as graph.json saved it, a plain
# node and not the practice's own kind, and the page still has to send an increment's tools the story map's file.
with description("a Stories increment opened again from the graph's save, as a restarted server holds it"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        folder = Path(SPEC_FOLDERS.made(prefix="node-data-"))
        for file in (MAP, SLICE):
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_text(SHOP_FILES[file], encoding="utf-8")
        stories = reopened_from_save(folder).practices.opened["stories"].reading.in_graph
        self.sent = data_of(stories.nodes("Increment")[0])

    with after.all:
        self.made.remove()

    with it("should send the thin slice it is written in as its source"):
        expect(self.sent["source"]["file"]).to(equal(SLICE))

    with it("should send the story map as the file its tools name it by"):
        expect(self.sent["file_named_by_tools"]).to(equal(MAP))
