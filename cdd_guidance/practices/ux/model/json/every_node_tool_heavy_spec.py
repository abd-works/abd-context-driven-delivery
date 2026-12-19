"""Every node tool of a UX map, called from a chat on a map kept in its JSON document while every format the session
offers is active, as the cdd server answers a chat: with the map's drawing not drawn yet, and with it drawn, so each edit
a drawing draws runs the drawio_ux command line in Node. Each call builds a project of its own, writes its files, reads a
whole session graph and writes every format, about 0.2 s a call over every tool, so these runs sit here and not in the
unit tier; *every_node_tool_spec* only checks that each published tool has a call (card 2b97d5c37fa7). The six checks
are written once, as a shared context, and run for each."""

from expects import equal, expect
from mamba import before, context, description, included_context, it, shared_context

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import CALLS, REFUSED_BY_SCHEMA, ToolRun, drawn_shop_map


def _runs(drawing: str) -> dict[str, ToolRun]:
    return {f"{tool} {arguments.get('field', '')}".strip(): ToolRun(tool, arguments, drawing) for tool, arguments in CALLS}


with shared_context("the runs of every node tool"):
    with it("should raise nothing but the refusals the schema leaves"):
        expect({tool: run.raised for tool, run in self.runs.items() if run.raised and tool not in REFUSED_BY_SCHEMA}).to(equal({}))

    with it("should refuse each call the schema leaves no change for, naming why"):
        expect({tool: self.runs[tool].raised.split(":")[0] for tool in REFUSED_BY_SCHEMA}).to(equal(REFUSED_BY_SCHEMA))

    with it("should change the map's JSON document"):
        expect([tool for tool, run in self.runs.items() if not run.changed_map and tool not in REFUSED_BY_SCHEMA]).to(equal([]))

    with it("should fail in no format"):
        expect({tool: run.failures for tool, run in self.runs.items() if run.failures}).to(equal({}))

    with it("should leave no format waiting"):
        expect({tool: run.behind for tool, run in self.runs.items() if run.behind}).to(equal({}))

    with it("should write every format within a second"):
        expect({tool: round(run.took, 3) for tool, run in self.runs.items() if run.took >= 1.0}).to(equal({}))


with description("every node tool of a UX map, called from a chat while every format the session offers is active") as self:
    with context("its drawing not drawn yet"):
        with before.all:
            self.runs = _runs("")

        with included_context("the runs of every node tool"):
            pass

    with context("its drawing drawn"):
        with before.all:
            self.runs = _runs(drawn_shop_map())

        with included_context("the runs of every node tool"):
            pass
