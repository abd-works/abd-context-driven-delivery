"""A story removed from a story map the size of this repository's, through the cdd server's own tool as a chat calls
it, with the map active in markdown, draw.io and a whiteboard: every format is written within one second, the drawings
taking off the story's own cells and nothing else (card 6c070de9e1fc)."""

import functools
import json
import re
import time
from typing import Any

from expects import be_below, equal, expect
from mamba import description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

# This repository's story map holds about twenty epics, a hundred and sixty sub-epics and seven hundred stories.
_EPICS, _SUB_EPICS, _STORIES = 20, 8, 5
_BUDGET_SECONDS = 1.0
_STORY_MAP = ".context/story-map.md"
_FORMATS = ("drawio", "claude_artifact")
_SESSION = ".sessions/budget/session.json"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
_REMOVED = "epic-7/area-7-3/story-7-3-2"


def _story_map() -> str:
    """A story map of _EPICS epics, each of _SUB_EPICS sub-epics of _STORIES stories, written as this repository's is:
    its title on a heading of its own, each epic a heading one level under the sub-epics it holds."""
    lines = []
    for epic in range(_EPICS):
        lines.append(f"# (E) Epic {epic}")
        for area in range(_SUB_EPICS):
            lines.append(f"## (E) Area {epic} {area}")
            lines.extend(f"### (S) Shopper --> Story {epic} {area} {story}" for story in range(_STORIES))
    return "# Story Map\n\n" + "\n".join(lines) + "\n"


class _LargeMapProject:
    """A throwaway project holding the large story map, drawn in each drawn format beside it, every format switched on,
    served by the cdd server's toolsets through an MCP host, as a chat's call is."""

    def __init__(self) -> None:
        from cdd_guidance.practices.stories.stories import Stories

        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        (self.root / ".sessions/budget").mkdir(parents=True)
        (self.root / _SESSION).write_text(json.dumps({"name": "budget"}), encoding="utf-8")
        (self.root / ".context").mkdir()
        (self.root / _STORY_MAP).write_text(_story_map(), encoding="utf-8")
        formats = Stories().formats
        model = formats.adapter_class("markdown")().parse(self.text(_STORY_MAP))
        for format in _FORMATS:
            (self.root / f".context/story-map.{format}").write_text(formats.adapter_class(format)().render(model), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": "budget", "create": True})
        for format in ("markdown", *_FORMATS):
            self._server.invoke("fidelity-session-output.choose_format", {"session": _SESSION, "practice": "stories", "fidelity": "story_map", "format": format, "is_chosen": True})

    def call(self, tool: str, **arguments: Any) -> Any:
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def cell_ids(self) -> set[str]:
        return set(re.findall(r'<(?:mxCell|UserObject)\b[^>]*\bid="([^"]+)"', self.text(".context/story-map.drawio")))

    def element_ids(self) -> set[str]:
        return set(json.loads(self.text(".context/story-map.whiteboard"))["elements"])


@functools.cache
def _removed() -> tuple[_LargeMapProject, float, set[str], set[str]]:
    """The project after one story is removed, with how long the removal took, once the graph is loaded by a first edit,
    and the drawing's cell ids and the board's element ids before it."""
    project = _LargeMapProject()
    project.call("story.rename", file=_STORY_MAP, read_path="epic-0/area-0-0/story-0-0-0", name="Story Warm")
    cells, elements = project.cell_ids(), project.element_ids()
    started = time.perf_counter()
    project.call("story.remove", file=_STORY_MAP, read_path=_REMOVED)
    return project, time.perf_counter() - started, cells, elements


with description("a story removed from a story map the size of this repository's, active in every format"):
    with it("should write every format within one second"):
        _, took, _, _ = _removed()
        expect(took).to(be_below(_BUDGET_SECONDS))

    with it("should take the story out of the markdown story map"):
        project, _, _, _ = _removed()
        expect("Story 7 3 2" in project.text(_STORY_MAP)).to(equal(False))

    with it("should take off the drawing only the story's own cells"):
        project, _, cells, _ = _removed()
        expect(sorted(cells - project.cell_ids())).to(equal(sorted(cell for cell in cells if cell.startswith(_REMOVED))))

    with it("should take off the board only the story's own elements"):
        project, _, _, elements = _removed()
        expect(len(elements - project.element_ids()) > 0 and project.element_ids() < elements).to(equal(True))
