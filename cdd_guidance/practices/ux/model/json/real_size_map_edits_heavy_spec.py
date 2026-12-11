"""A UX map the size of the guidance page's, kept in its JSON document with its board beside it and every format the
session offers active, edited from a chat: each node edit writes every format within a second, and a batch of ten
edits keeps its writes held, reading the map once for each new part, so it takes far less than ten edits made apart
(card b5f1327aa861, fix-plan steps 9 and 10: each new part read the whole map five times and wrote a batch's held
files to disk to read them back, and every write read the file's text again for each node it moved). Heavy, for the
size of the map: forty screens, each with three regions of three controls and four interactions."""

import json
import time

from expects import be_below, equal, expect
from mamba import before, description, it

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as fixture
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of

SCREENS = 40


def _screen(number: int) -> dict:
    """Screen number of the real-size map: three regions of three controls, and four interactions."""
    regions = [{"name": f"Region {area}", "area": "main", "controls": [{"name": f"Control {area}.{each}", "control_type": "button", "label": f"Do {each}"} for each in range(3)]} for area in range(3)]
    interactions = [{"name": f"the Customer acts {each}", "pair": {"when": fixture.PICKS, "thens": [fixture.SHOWN]}, "state": {"page": f"page {each}"}} for each in range(4)]
    return {"name": f"Screen {number}", "story_keys": [f"[Browse Book List](#{fixture.BROWSE})"], "state": {"page": f"screen {number}"}, "regions": regions, "interactions": interactions}


REAL_SIZE_MAP = JsonUxMap().parse(json.dumps({"name": "Shop", "screens": [_screen(number) for number in range(SCREENS)]}))


def _at(path: str) -> dict:
    return {"file": MAP_FILE, "read_path": path}


EDITS = (
    ("ux-map.new_screen", {**_at("shop"), "name": "Checkout"}),
    ("screen.rename", {**_at("shop/screen-3"), "name": "Book Shelf"}),
    ("screen.new_region", {**_at("shop/screen-20"), "name": "Basket"}),
    ("region.new_control", {**_at("shop/screen-21/region-1"), "name": "Search", "control_type": "input"}),
    ("control.edit_field", {**_at("shop/screen-22/region-2/control-2-1"), "field": "label", "text": "Open the book"}),
    ("screen.move_before", {**_at("shop/screen-30"), "other": _at("shop/screen-1")}),
    ("screen.remove", _at("shop/screen-39")),
)


# A batch like the one of 26 UX edits that ran six minutes before the server died at 05:07:06Z on 2026-12-11 (GitHub
# #189): new screens, regions and controls, renames and field edits, spread over the map.
BATCH_OF_26 = (
    [{"tool": "ux-map.new_screen", "arguments": {**_at("shop"), "name": f"Added Screen {number}"}} for number in range(4)]
    + [{"tool": "screen.new_region", "arguments": {**_at(f"shop/screen-{number}"), "name": "Added Region"}} for number in range(15, 23)]
    + [{"tool": "region.new_control", "arguments": {**_at(f"shop/screen-{number}/region-0"), "name": "Added Control", "control_type": "button"}} for number in range(23, 29)]
    + [{"tool": "screen.rename", "arguments": {**_at(f"shop/screen-{number}"), "name": f"Renamed Screen {number}"}} for number in range(31, 35)]
    + [{"tool": "control.edit_field", "arguments": {**_at(f"shop/screen-{number}/region-1/control-1-0"), "field": "label", "text": "Edited"}} for number in range(35, 39)]
)
# How long the batch of 26 may take: the one it replays held a server thread for six minutes.
BATCH_OF_26_MOST_SECONDS = 15.0


class RealSizeProject(ShopProject):
    """The shop project holding the real-size map and its board in place of the shop's own."""

    def __init__(self) -> None:
        super().__init__(ux_map=REAL_SIZE_MAP.save(), beside={"ux/ux.whiteboard": WhiteboardUxMap().render(REAL_SIZE_MAP)})

    def batch_from_chat(self, edits: list[dict]) -> dict:
        """graph.batch called from a chat with edits, through the project's own toolsets, as the cdd server answers it."""
        host = type("ProjectServer", (), {"checkout_toolsets": self.server})()
        call = ToolCall({"edits": edits}, self.root, ToolRequest(tool="graph.batch", mcp_host=host, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self.server.answer("graph.batch", call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer


with description("a UX map the size of the guidance page's, edited from a chat while every format the session offers is active") as self:
    with before.all:
        self.project = RealSizeProject()
        self.took = {}
        self.raised = {}
        for tool, arguments in EDITS:
            started = time.monotonic()
            self.raised[tool] = self.project.call_from_chat(tool, arguments)
            self.took[tool] = time.monotonic() - started
        started = time.monotonic()
        self.batch = self.project.batch_from_chat([{"tool": "screen.new_region", "arguments": {**_at(f"shop/screen-{number}"), "name": "Added"}} for number in range(5, 15)])
        self.batch_took = time.monotonic() - started
        started = time.monotonic()
        self.batch_of_26 = self.project.batch_from_chat(BATCH_OF_26)
        self.batch_of_26_took = time.monotonic() - started

    with it("should take every edit"):
        expect({tool: raised for tool, raised in self.raised.items() if raised}).to(equal({}))

    with it("should write every format of each edit within a second"):
        expect({tool: round(took, 3) for tool, took in self.took.items() if took >= 1.0}).to(equal({}))

    with it("should fail in no format"):
        expect(self.project.failures()).to(equal({}))

    with it("should take each edit of a batch of ten"):
        expect([edit["failure"] for edit in self.batch["edits"] if edit["failure"]]).to(equal([]))

    with it("should write a batch of ten edits in less time than five edits made apart"):
        expect(self.batch_took).to(be_below(5 * max(self.took.values())))

    with it("should take each edit of the batch of 26 that once ran six minutes"):
        expect([edit["failure"] for edit in self.batch_of_26["edits"] if edit["failure"]]).to(equal([]))

    with it("should write the batch of 26 well within a minute"):
        expect(self.batch_of_26_took).to(be_below(BATCH_OF_26_MOST_SECONDS))

    with it("should leave every format written after the batches"):
        expect(self.project.behind()).to(equal({}))
