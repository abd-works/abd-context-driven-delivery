"""graph.batch makes many node edits in one call through the cdd server's own tools, as a chat calls them, on a real
throwaway project whose story map is active in markdown, draw.io and a whiteboard: each file is written once, at the
end, and a failed edit stops the batch there, the edits before it kept."""

import functools
import json
import time
from typing import Any

from expects import be_below, be_true, contain, equal, expect
from mamba import description, context, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

_STORIES = 50
_STORY_MAP = ".context/story-map.md"
_FORMATS = ("drawio", "whiteboard")
_DRAWING = ".context/story-map.drawio"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
)


class _BatchedProject:
    """A throwaway project with a story map of fifty stories, active in every format, served by the cdd server's
    toolsets through an MCP host, as a chat's call is."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        (self.root / ".sessions/batch").mkdir(parents=True)
        (self.root / ".sessions/batch/session.json").write_text(json.dumps({"name": "batch"}), encoding="utf-8")
        (self.root / ".context").mkdir()
        lines = ["# (E) Sell Books", "## (E) Fill Cart", *(f"### (S) Shopper --> Add Book {each}" for each in range(_STORIES))]
        (self.root / _STORY_MAP).write_text("\n".join(lines) + "\n", encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": "batch", "create": True})
        self._drawn()

    def _drawn(self) -> None:
        """Render the story map in each drawn format beside it and switch every format on."""
        from cdd_guidance.practices.stories.stories import Stories

        formats = Stories().formats
        model = formats.adapter_class("markdown")().parse(self.text(_STORY_MAP))
        for format in _FORMATS:
            (self.root / f".context/story-map.{format}").write_text(formats.adapter_class(format)().render(model), encoding="utf-8")
        for format in ("markdown", *_FORMATS):
            self._server.invoke("fidelity-session-output.choose_format", {"session": ".sessions/batch/session.json", "practice": "stories", "fidelity": "story_map", "format": format, "is_chosen": True})

    def call(self, tool: str, **arguments: Any) -> Any:
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def changing_by_hand(self, file: str, before_edit: int) -> None:
        """Have another hand change file just before the server answers its call numbered before_edit, the batch's own
        call first and each of its edits after, while the batch holds its writes: a comment added to the drawing."""
        answering, edits = self._server.answer, [0]

        def answered(tool: str, call: ToolCall) -> object:
            edits[0] += 1
            if edits[0] == before_edit:
                time.sleep(0.05)
                (self.root / file).write_text(self.text(file).replace("</mxfile>", "<!-- by hand --></mxfile>"), encoding="utf-8")
            return answering(tool, call)

        self._server.answer = answered


def _renames(stories: range) -> list[dict[str, Any]]:
    return [{"tool": "story.rename", "arguments": {"file": _STORY_MAP, "read_path": f"sell-books/fill-cart/add-book-{each}", "name": f"Add Title {each}"}} for each in stories]


@functools.cache
def _batched() -> tuple[_BatchedProject, dict[str, Any], float]:
    """Fifty story renames made in one batch, with what the batch answered and the seconds it took."""
    project = _BatchedProject()
    started = time.perf_counter()
    answer = project.call("graph.batch", edits=_renames(range(_STORIES)))
    return project, answer, time.perf_counter() - started


@functools.cache
def _failed() -> tuple[_BatchedProject, dict[str, Any]]:
    """A batch whose eleventh edit names a story the map does not hold."""
    project = _BatchedProject()
    missing = {"tool": "story.rename", "arguments": {"file": _STORY_MAP, "read_path": "sell-books/fill-cart/no-such-story", "name": "Lost"}}
    return project, project.call("graph.batch", edits=[*_renames(range(10)), missing, *_renames(range(10, 20))])


@functools.cache
def _changed_by_hand() -> tuple[_BatchedProject, dict[str, Any]]:
    """Fifty story renames made in one batch while another hand changes the drawing before the twenty-sixth: what the
    batch answered, the project left with its drawing written by graph.synch afterwards."""
    project = _BatchedProject()
    project.changing_by_hand(_DRAWING, 27)
    return project, project.call("graph.batch", edits=_renames(range(_STORIES)))


with description("graph.batch") as self:
    with context("fifty story renames in one call"):
        with it("renames every story in the markdown story map"):
            project, _, _ = _batched()
            expect(all(f"Add Title {each}" in project.text(_STORY_MAP) for each in range(_STORIES))).to(be_true)

        with it("renames every story in each drawn format"):
            project, _, _ = _batched()
            expect([all(f"Add Title {each}" in project.text(f".context/story-map.{format}") for each in range(_STORIES)) for format in _FORMATS]).to(equal([True, True]))

        with it("writes each file once, in the format that keeps it"):
            _, answer, _ = _batched()
            expect((answer["files_written"], answer["formats_written"])).to(equal((
                [_STORY_MAP, ".context/story-map.drawio", ".context/story-map.whiteboard"], ["markdown", "drawio", "whiteboard"],
            )))

        with it("answers the change-log position each edit kept its change at"):
            _, answer, _ = _batched()
            expect([edit["position"] for edit in answer["edits"]]).to(equal(list(range(answer["first_position"], answer["last_position"] + 1))))

        with it("finishes in a couple of seconds"):
            _, _, seconds = _batched()
            expect(seconds).to(be_below(5))

    with context("an edit that fails part way"):
        with it("keeps the edits before it"):
            project, _ = _failed()
            expect([f"Add Title {each}" in project.text(_STORY_MAP) for each in (0, 9)]).to(equal([True, True]))

        with it("makes no edit after it"):
            project, _ = _failed()
            expect(project.text(_STORY_MAP)).to(contain("Add Book 10"))

        with it("names its failure as the last edit answered"):
            _, answer = _failed()
            expect((answer["failed"], len(answer["edits"]), answer["edits"][-1]["failure"].split(":")[0])).to(equal((True, 11, "StoryNodeNotFound")))

    with context("a drawing changed by hand while the batch holds its writes"):
        with it("keeps the hand edit in the drawing"):
            project, _ = _changed_by_hand()
            expect(project.text(_DRAWING)).to(contain("by hand"))

        with it("names the drawing as waiting for graph.synch"):
            _, answer = _changed_by_hand()
            expect(answer["files_waiting"]).to(equal([_DRAWING]))

        with it("still writes the story map and its whiteboard"):
            _, answer = _changed_by_hand()
            expect(answer["files_written"]).to(equal([_STORY_MAP, ".context/story-map.whiteboard"]))

        with it("ends the call without a failure"):
            _, answer = _changed_by_hand()
            expect(answer["failed"]).to(equal(False))

        with it("leaves every edit of the batch for graph.synch to write on top of the hand edit"):
            project, _ = _changed_by_hand()
            expect(project.call("graph.synch")["written"]).to(equal(_STORIES))

        with it("renames every story in the drawing once graph.synch has written them"):
            project, _ = _changed_by_hand()
            project.call("graph.synch")
            expect(all(f"Add Title {each}" in project.text(_DRAWING) for each in range(_STORIES))).to(be_true)
