"""The node tools of a UX map and the calls of *every_node_tool_fixture*: each call names a tool the map's toolsets
publish, and each tool they publish has a call. Calling each tool from a chat on a project of its own reads a whole
session graph and writes every format, about 0.2 s a call, so those runs (raising nothing, changing the JSON document,
failing in no format, leaving no format waiting, writing within a second), with the drawing not drawn yet and drawn,
sit in *every_node_tool_heavy_spec* (card 2b97d5c37fa7)."""

from expects import be_empty, expect
from mamba import description, it

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import CALLS, TOOLSETS
from harness.agent_tools.agent_tools import ToolsetReference
from harness.annotations.name import Name

NODE_TOOLSETS = [toolset for toolset in TOOLSETS if toolset.startswith("cdd_guidance.practices.ux")]


# Every node's show reads it and changes nothing, so it has no call here: *every_node_tool_heavy_spec* holds each call to
# changing the map, and PersistentNode's own specs prove show.
_READ = "show"


def _published() -> set[str]:
    return {
        f"{Name(reference.toolset_class.__name__).kebab}.{tool}"
        for reference in map(ToolsetReference.parsed, NODE_TOOLSETS)
        for tool in reference.made().tools
        if tool != _READ
    }


with description("the node tools of a UX map and the calls that run each of them") as self:
    with it("should have each call name a published tool"):
        expect(sorted({tool for tool, _ in CALLS} - _published())).to(be_empty)

    with it("should have a call for each published tool"):
        expect(sorted(_published() - {tool for tool, _ in CALLS})).to(be_empty)
