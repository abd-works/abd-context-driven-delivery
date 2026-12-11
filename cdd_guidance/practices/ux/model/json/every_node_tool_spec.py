"""Every node tool of a UX map, called from a chat on a map kept in its JSON document while every format the session
offers is active: the map's board and context of the information architecture beside it, the mockup's page, and the
code formats other fidelities choose, the drawing active with none drawn yet (*every_node_tool_heavy_spec* draws it).
Each tool is called on a project of its own, so one tool's failure leaves no change waiting in front of another's, and
each must change the JSON document, fail in no format, leave no format waiting and write every format within a second
(card b5f1327aa861, fix-plan step 8: tools were fixed one at a time as the canvas met them, and no spec held them all
against every format; a front-end view refused every interaction edit and a screen's stories moved)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import CALLS, ToolRun

with description("every node tool of a UX map, called from a chat while every format the session offers is active") as self:
    with before.all:
        self.runs = {f"{tool} {arguments.get('field', '')}".strip(): ToolRun(tool, arguments) for tool, arguments in CALLS}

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
