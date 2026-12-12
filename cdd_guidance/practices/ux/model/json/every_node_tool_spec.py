"""The node tools of a UX map the calls of *every_node_tool_fixture* name: each call names a tool the map's toolsets
publish. Calling each tool from a chat on a project of its own reads a whole session graph and writes every format, about
0.2 s a call, so those runs (raising nothing, changing the JSON document, failing in no format, leaving no format waiting,
writing within a second) sit in *every_node_tool_heavy_spec*, which also draws the drawing (card 2b97d5c37fa7)."""

from expects import be_empty, expect
from mamba import description, it

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import CALLS, TOOLSETS
from harness.agent_tools.agent_tools import ToolsetReference

NODE_TOOLSETS = TOOLSETS[:4]
PREFIXES = {"UxMap": "ux-map", "Screen": "screen", "Region": "region", "Control": "control"}

with description("the node tools of a UX map that every node tool call names") as self:
    with it("should each be published by the map's toolsets"):
        published = {
            f"{PREFIXES[reference.toolset_class.__name__]}.{tool}"
            for reference in map(ToolsetReference.parsed, NODE_TOOLSETS)
            for tool in reference.made().tools
        }
        expect(sorted({tool for tool, _ in CALLS} - published)).to(be_empty)
