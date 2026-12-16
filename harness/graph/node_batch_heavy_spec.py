"""graph.batch makes many node edits in one call through the cdd server's own tools, as a chat calls them, on a real
throwaway project whose story map is active in markdown, draw.io and a whiteboard: each file of the current format is
written once, at the end, each drawing is drawn after the answer (*WritesAfterAnswer*), and a failed edit stops the
batch there, the edits before it kept."""

import functools
import json
import time
from typing import Any

from expects import be_true, contain, equal, expect
from mamba import description, context, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.markdown.format import Format
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

_STORIES = 50
_STORY_MAP = ".context/story-map.md"
_FORMATS = ("drawio", "claude_artifact")
_DRAWING = ".context/story-map.drawio"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
)
# The scenarios file of the sub-epic Fill Cart, which holds the story Add Book 0's scenario.
_SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
_SCENARIOS_TEXT = "# Sub-epic: Fill Cart\n\n## Story: Add Book 0\n\n#### Scenario: Add one book\n\n*Given* a cart\n"
# A box a person adds to the story map's drawing in draw.io, which only the file holds.
_HAND_CELL = '<mxCell id="by-hand" value="drawn by hand" vertex="1" parent="1"><mxGeometry x="900" y="900" width="80" height="40" as="geometry"/></mxCell></root>'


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
        (self.root / _SCENARIOS).parent.mkdir(parents=True)
        (self.root / _SCENARIOS).write_text(_SCENARIOS_TEXT, encoding="utf-8")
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
            (self.root / f".context/story-map{Format(format).extension}").write_text(formats.adapter_class(format)().render(model), encoding="utf-8")
        for fidelity, format in (("story_map", "markdown"), *(("story_map", format) for format in _FORMATS), ("scenarios", "markdown")):
            self._server.invoke("fidelity-session-output.choose_format", {"session": ".sessions/batch/session.json", "practice": "stories", "fidelity": fidelity, "format": format, "is_chosen": True})

    def call(self, tool: str, **arguments: Any) -> Any:
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    def drawn(self) -> None:
        """Wait until every drawing waiting after the edits' answers is drawn, or refused as changed by hand."""
        WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def changing_by_hand(self, file: str, before_edit: int) -> None:
        """Have another hand change file just before the server answers its call numbered before_edit, the batch's own
        call first and each of its edits after, while the batch holds its writes: a box added to a drawing, as draw.io
        adds one, a line to a document."""
        answering, edits = self._server.answer, [0]
        by_hand = _HAND_CELL if file.endswith(".drawio") else "\nBy hand.\n"

        def answered(tool: str, call: ToolCall) -> object:
            edits[0] += 1
            if edits[0] == before_edit:
                time.sleep(0.05)
                text = self.text(file)
                (self.root / file).write_text(text.replace("</root>", by_hand) if file.endswith(".drawio") else text + by_hand, encoding="utf-8")
            return answering(tool, call)

        self._server.answer = answered


def _renames(stories: range) -> list[dict[str, Any]]:
    return [{"tool": "story.rename", "arguments": {"file": _STORY_MAP, "read_path": f"sell-books/fill-cart/add-book-{each}", "name": f"Add Title {each}"}} for each in stories]


@functools.cache
def _batched() -> tuple[_BatchedProject, dict[str, Any]]:
    """Fifty story renames made in one batch, with what the batch answered."""
    project = _BatchedProject()
    answer = project.call("graph.batch", edits=_renames(range(_STORIES)))
    project.drawn()
    return project, answer


@functools.cache
def _failed() -> tuple[_BatchedProject, dict[str, Any]]:
    """A batch whose eleventh edit names a story the map does not hold."""
    project = _BatchedProject()
    missing = {"tool": "story.rename", "arguments": {"file": _STORY_MAP, "read_path": "sell-books/fill-cart/no-such-story", "name": "Lost"}}
    return project, project.call("graph.batch", edits=[*_renames(range(10)), missing, *_renames(range(10, 20))])


@functools.cache
def _changed_by_hand() -> tuple[_BatchedProject, dict[str, Any]]:
    """Fifty story renames made in one batch while another hand changes the drawing before the twenty-sixth: what the
    batch answered, and the project, its drawing drawn after the answer."""
    project = _BatchedProject()
    project.changing_by_hand(_DRAWING, 27)
    answer = project.call("graph.batch", edits=_renames(range(_STORIES)))
    project.drawn()
    return project, answer


@functools.cache
def _scenarios_joined() -> tuple[_BatchedProject, dict[str, Any]]:
    """A batch that renames a scenario in the scenarios file, then adds a story to the story map, while another hand
    changes the scenarios file between the two: what the batch answered, and the project."""
    project = _BatchedProject()
    project.changing_by_hand(_SCENARIOS, 3)
    return project, project.call("graph.batch", edits=[
        {"tool": "scenario.rename", "arguments": {"file": _SCENARIOS, "read_path": "sell-books/fill-cart/add-book-0/add-one-book", "name": "Add a single book"}},
        {"tool": "epic.new_story", "arguments": {"file": _STORY_MAP, "read_path": "sell-books/fill-cart", "name": "Empty Cart"}},
    ])


with description("graph.batch") as self:
    with context("fifty story renames in one call"):
        with it("renames every story in the markdown story map"):
            project, _ = _batched()
            expect(all(f"Add Title {each}" in project.text(_STORY_MAP) for each in range(_STORIES))).to(be_true)

        with it("renames every story in each drawn format"):
            project, _ = _batched()
            expect([all(f"Add Title {each}" in project.text(f".context/story-map{Format(format).extension}") for each in range(_STORIES)) for format in _FORMATS]).to(equal([True, True]))

        with it("writes each file of the current format once, its drawings drawn after the answer"):
            _, answer = _batched()
            expect((answer["files_written"], answer["formats_written"])).to(equal(([_STORY_MAP, _SCENARIOS], ["markdown"])))

        with it("answers the change-log position each edit kept its change at"):
            _, answer = _batched()
            expect([edit["position"] for edit in answer["edits"]]).to(equal(list(range(answer["first_position"], answer["last_position"] + 1))))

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

        with it("names no file waiting, since the batch writes no drawing"):
            _, answer = _changed_by_hand()
            expect(answer["files_waiting"]).to(equal([]))

        with it("still writes the story map and its scenarios file"):
            _, answer = _changed_by_hand()
            expect(answer["files_written"]).to(equal([_STORY_MAP, _SCENARIOS]))

        with it("still draws every rename in the whiteboard"):
            project, _ = _changed_by_hand()
            expect(all(f"Add Title {each}" in project.text(".context/story-map.whiteboard") for each in range(_STORIES))).to(be_true)

        with it("ends the call without a failure"):
            _, answer = _changed_by_hand()
            expect(answer["failed"]).to(equal(False))

        # The edits are drawn onto the drawing with what the person changed put back onto it (*DrawingMerge*, card
        # 8821c7a75dd6), so none waits for graph.synch.
        with it("renames every story in the drawing beside the hand edit"):
            project, _ = _changed_by_hand()
            expect(all(f"Add Title {each}" in project.text(_DRAWING) for each in range(_STORIES))).to(be_true)

        with it("leaves nothing for graph.synch to write"):
            project, _ = _changed_by_hand()
            expect(project.call("graph.synch")["written"]).to(equal(0))

    # A file changed outside the session is joined with the batch's edit line by line (*JoinedText*, card 8821c7a75dd6).
    with context("a scenarios file changed by hand while a later edit of the batch adds a story to the story map"):
        with it("names no file waiting for graph.synch"):
            _, answer = _scenarios_joined()
            expect(answer["files_waiting"]).to(equal([]))

        with it("writes the scenario's rename beside the hand edit"):
            project, _ = _scenarios_joined()
            expect((project.text(_SCENARIOS).count("Add a single book"), "By hand." in project.text(_SCENARIOS))).to(equal((1, True)))

        with it("holds the story it added once on the story map, graph.synch adding it no second time"):
            project, _ = _scenarios_joined()
            project.call("graph.synch")
            expect(project.text(_STORY_MAP).count("Empty Cart")).to(equal(1))
