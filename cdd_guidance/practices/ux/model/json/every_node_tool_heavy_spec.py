"""Every node tool of a UX map, called from a chat while every format the session offers is active, as in
*every_node_tool_spec*, the map's drawing drawn beside it, so each edit a drawing draws runs the drawio_ux command line
in Node: heavy for that. Each call also reads a whole session graph and writes every format on a project of its own,
about 0.2 s a call over 47 calls, so these five checks live only here (card 2b97d5c37fa7); the unit spec only checks each
call names a published tool."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import CALLS, ToolRun, drawn_shop_map

with description("every node tool of a UX map, called from a chat while every format the session offers is active, its drawing drawn") as self:
    with before.all:
        drawing = drawn_shop_map()
        self.runs = {f"{tool} {arguments.get('field', '')}".strip(): ToolRun(tool, arguments, drawing) for tool, arguments in CALLS}

    with it("should raise nothing"):
        expect({tool: run.raised for tool, run in self.runs.items() if run.raised}).to(equal({}))

    with it("should change the map's JSON document"):
        expect([tool for tool, run in self.runs.items() if not run.changed_map]).to(equal([]))

    with it("should fail in no format"):
        expect({tool: run.failures for tool, run in self.runs.items() if run.failures}).to(equal({}))

    with it("should leave no format waiting"):
        expect({tool: run.behind for tool, run in self.runs.items() if run.behind}).to(equal({}))

    with it("should write every format within a second"):
        expect({tool: round(run.took, 3) for tool, run in self.runs.items() if run.took >= 1.0}).to(equal({}))
