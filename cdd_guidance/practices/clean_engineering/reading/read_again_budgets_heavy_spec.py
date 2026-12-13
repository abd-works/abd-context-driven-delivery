"""The person's budgets for a read again after a hand edit (card 3f1a7a65122c), held on a slice of this repository: the
tools module, its code and its model document, the project's config, the story map, and the sub-epic of story tests
whose scenarios file was reworded, served by the cdd server's toolsets as a chat calls them, every practice open, with
the session's graph current before anything is timed.

On a copy of the whole repository, with the cdd server's settings for the collector, a validate of one scenarios file
after one of its steps was reworded took 11.5 to 12 s warm before this card and 1.6 to 1.9 s after it, the step's links
to the code and the compared facts of its story tests kept and only its own story's files read again; a validate of
tools/.context/tools-model.md after one card was reworded by hand took 5.4 to 5.7 s before and 1.3 to 1.5 s after, the
code of only the class whose card changed read again. An ooad-class.new_class_after right after a hand edit of that
document keeps the hand edit and waits in the change log, and the graph.synch the chat then calls reads the document
again and writes the class on top of the hand edit.

Here, on the slice, that add and its synch took 2.0 s at 92b1ccf7c, before the card's change to the model documents'
read, which this spec failed, and 0.6 to 0.7 s after it. The validate of the reworded scenarios file is within its
budget here either way: the whole repository it is slow on is too large to copy for each run of this spec."""

import json
import shutil
import time
from pathlib import Path

from expects import be_below, contain, expect
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.file_lines import long_path
from harness.graph.write_failures import EditWaitsInChangeLog
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.copied_tree import copy_tree

_REPOSITORY = Path(__file__).resolve().parents[4]
_SESSION = "budgets"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_SUB_EPIC = "story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats"
_SCENARIOS = f"{_SUB_EPIC}/switch-format-on-and-synch-it/switch_format_on_and_synch_it_story.test.md"
_STEP = "*When* the **Person** clicks the markdown badge"
_MODEL = "tools/.context/tools-model.md"
_CARD_LINE = "Launch a non-blocking sub-agent with custom instructions"
# The class the new classes go after: Echo, which tools/echo/echo.py declares.
_ECHO = "tools/echo/echo"
_COPIED = ("tools", _SUB_EPIC, ".context/story-map.md", ".context/config.json")
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.actions.validate.validate:Validate",
)
# The plan's budget for validate of one fidelity (card 2f5349326f11).
_VALIDATE_BUDGET_SECONDS = 2.0
# The plan's budget for a class added to a model document reworded by hand just before, and written on top of the hand
# edit by the graph.synch the add asks the chat for.
_ADD_AFTER_HAND_EDIT_BUDGET_SECONDS = 1.0


class _ToolsProject:
    """A throwaway project holding the slice, served by the cdd server's toolsets, its session's graph current."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        left_out = shutil.ignore_patterns("__pycache__", "node_modules", "graph.json")
        for path in _COPIED:
            source, target = _REPOSITORY / path, self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                copy_tree(long_path(source), long_path(target), ignore=left_out)
            else:
                shutil.copyfile(long_path(source), long_path(target))
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        ToolCall({}, self.root).session.session_graph.current()

    def timed(self, tool: str, **arguments: object) -> tuple[float, str]:
        """The seconds tool took, called with arguments as a chat calls it, until every format wrote what it did, and its
        answer as text."""
        log = ToolCall({}, self.root).session.graph.changes
        started = time.perf_counter()
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        WRITES_AFTER_ANSWER.of(log).write_waiting()
        return time.perf_counter() - started, str(answered)

    def added_after_hand_edit(self, name: str) -> float:
        """The seconds a class called name took to be written after Echo on the model document a hand changed since the
        graph read it: the add, which keeps the hand edit and waits in the change log, telling the chat so, and the
        graph.synch the chat then calls, which reads the document again and writes the add on top of the hand edit."""
        started = time.perf_counter()
        try:
            self.timed("ooad-class.new_class_after", file=_MODEL, read_path=_ECHO, name=name, description=f"{name}, added after a hand edit.")
        except EditWaitsInChangeLog:
            pass
        self.timed("graph.synch")
        return time.perf_counter() - started

    def written_by_hand(self, path: str, old: str, new: str) -> None:
        """Write new in place of old in the file at path, as a person's editor does."""
        file = self.root / path
        file.write_text(file.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")

    def text_of(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")


with description("a slice of this repository, its files reworded by hand") as self:
    with before.all:
        self.project = _ToolsProject()
        # Each pair: the first is the warm-up, the second is timed.
        self.project.written_by_hand(_SCENARIOS, _STEP, f"{_STEP} once")
        self.project.timed("validate.validate", guidance=["stories-scenarios"], paths=[_SCENARIOS], edited_only=True)
        self.project.written_by_hand(_SCENARIOS, f"{_STEP} once", f"{_STEP} twice")
        self.validate_took, _ = self.project.timed("validate.validate", guidance=["stories-scenarios"], paths=[_SCENARIOS], edited_only=True)
        self.project.written_by_hand(_MODEL, _CARD_LINE, _CARD_LINE.replace("non-blocking", "non blocking"))
        self.project.added_after_hand_edit("TriedFirst")
        self.project.written_by_hand(_MODEL, _CARD_LINE.replace("non-blocking", "non blocking"), _CARD_LINE)
        self.add_took = self.project.added_after_hand_edit("TriedSecond")
        self.model = self.project.text_of(_MODEL)

    with it("should validate a scenarios file after one step's rewording within the plan's budget for one fidelity"):
        expect(self.validate_took).to(be_below(_VALIDATE_BUDGET_SECONDS))

    with it("should add a class to a model document reworded by hand within its budget"):
        expect(self.add_took).to(be_below(_ADD_AFTER_HAND_EDIT_BUDGET_SECONDS))

    with it("should write the class added after the hand edit, the hand edit kept"):
        expect(self.model).to(contain("## TriedSecond", _CARD_LINE))
