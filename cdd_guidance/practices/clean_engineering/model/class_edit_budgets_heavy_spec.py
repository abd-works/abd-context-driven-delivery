"""The plan's budget for one node edit, one second until every format wrote it, held for a class added to and taken off
a model document with no hand edit before it (card 7244275cad9b): on a slice of this repository, the tools module, its
code, its model document and the drawing beside it, served by the cdd server's toolsets as a chat calls them, the
session's graph current before anything is timed.

On a clone of the whole repository at 9dbf583f8, tools/.context/tools-model.md as it was at d2847aef1^, a second
ooad-class.new_class_after after Echo took 1.66 s, about 1.4 s of it working out the fidelity of every file the Clean
Engineering practice holds (*PracticeFiles*, from ``PersistentNode.fidelities_writing_in``) to find that of one; and an
ooad-class.remove of the class just added took 35 to 41 s, all of it in drawing tools-model.drawio onto no drawing to
find the ids of the class's cells before the removal (*DrawnAgain* ``before_removal`` then ``ids``), which lays out every
card and routes every one of its 105 arrows again, where the same model drawn onto the drawing as it is keeps each
arrow's route and takes 0.05 s.

An ooad-class.rename of the class just added took 46 to 50 s, all of it in drawing tools-model.drawio again onto no
drawing after the rename (*DrawnAgain* ``renamed``), laying out every card and routing every arrow again, so that no cell
kept the class's old name (card 4dbe24d09be7)."""

import json
import shutil
import time
from pathlib import Path

from expects import be_below, contain, expect
from mamba import after, before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.file_lines import long_path
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.copied_tree import copy_tree

_REPOSITORY = Path(__file__).resolve().parents[4]
_SESSION = "budgets"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_MODEL = "tools/.context/tools-model.md"
_DRAWING = "tools/.context/tools-model.drawio"
# The class the new classes go after: Echo, which tools/echo/echo.py declares.
_ECHO = "tools/echo/echo"
# A class added after Echo is declared in the code that declares Echo, tools/echo/echo.py, and held under it (50a5be6b3).
_ADDED = "tools/echo/added-in-budget"
_RENAMED = "tools/echo/renamed-in-budget"
# The class the drawing draws the most arrows to and from, 23 of them: its rename draws those arrows again.
_QUEUE = "tools/prompt-queue/queue"
_CLEAN_ENGINEERING = "clean_engineering"
_COPIED = ("tools", ".context/config.json")
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
)
# The plan's budget for one node edit, until every format wrote it.
_NODE_EDIT_BUDGET_SECONDS = 1.0


class _ToolsProject:
    """A throwaway project holding the slice, served by the cdd server's toolsets, its session's graph current."""

    def __init__(self) -> None:
        self._project = ThrowawayProject()
        self.root = self._project.root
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

    def timed(self, tool: str, **arguments: object) -> float:
        """The seconds tool took, called with arguments as a chat calls it, until every format wrote what it did."""
        log = ToolCall({}, self.root).session.graph.changes
        started = time.perf_counter()
        self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        WRITES_AFTER_ANSWER.of(log).write_waiting()
        return time.perf_counter() - started

    def added(self, name: str) -> float:
        """The seconds a class called name took to be written after Echo, in every format."""
        return self.timed("ooad-class.new_class_after", file=_MODEL, read_path=_ECHO, name=name, description=f"{name}, added to be timed.")

    def opened(self, read_path: str) -> None:
        """Have the session's graph read the files the class at read_path is written in, as the calls a chat made before
        it renames the class have: the first read of a file is left out of the budget for an edit (`mcp-fail-loud.md`),
        and read in the rename of the class with the most arrows it took 1.0 s of it (card 70f94bcaf3b0)."""
        ToolCall({}, self.root).session.graph.reads.open_path(_CLEAN_ENGINEERING, read_path)

    def renamed(self, path: str, name: str) -> float:
        """The seconds the class at path took to be called name, in every format."""
        return self.timed("ooad-class.rename", file=_MODEL, read_path=path, name=name)

    def removed(self, path: str) -> float:
        """The seconds the class at path took to be taken off the model document, in every format."""
        return self.timed("ooad-class.remove", file=_MODEL, read_path=path)

    def text_of(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")

    def closed(self) -> None:
        """Remove the project."""
        self._project.close()


with description("a class of a model document with a drawing beside it, edited by its node tools") as self:
    with before.all:
        self.project = _ToolsProject()
        # The first edit after the graph is current is the warm-up; the next two are timed.
        self.project.added("WarmedUp")
        self.add_took = self.project.added("AddedInBudget")
        self.added_model = self.project.text_of(_MODEL)
        self.rename_took = self.project.renamed(_ADDED, "RenamedInBudget")
        self.renamed_model = self.project.text_of(_MODEL)
        self.renamed_drawing = self.project.text_of(_DRAWING)
        self.remove_took = self.project.removed(_RENAMED)
        self.project.opened(_QUEUE)
        self.queue_rename_took = self.project.renamed(_QUEUE, "ChatQueue")
        self.queue_drawing = self.project.text_of(_DRAWING)
        self.removed_model = self.project.text_of(_MODEL)
        self.removed_drawing = self.project.text_of(_DRAWING)

    with after.all:
        self.project.closed()

    with it("should add a class after another within the budget for one node edit"):
        expect(self.add_took).to(be_below(_NODE_EDIT_BUDGET_SECONDS))

    with it("should write the added class's card in the model document"):
        expect(self.added_model).to(contain("## AddedInBudget"))

    with it("should rename the added class within the budget for one node edit"):
        expect(self.rename_took).to(be_below(_NODE_EDIT_BUDGET_SECONDS))

    with it("should write the class's new name on its card in the model document"):
        expect(self.renamed_model).to(contain("## RenamedInBudget"))

    with it("should write the class's new name on its cell of the drawing"):
        expect(self.renamed_drawing).to(contain("RenamedInBudget"))

    with it("should leave the class's old name on no cell of the drawing"):
        expect(self.renamed_drawing).not_to(contain("AddedInBudget"))

    with it("should rename the class with the most arrows within the budget for one node edit"):
        expect(self.queue_rename_took).to(be_below(_NODE_EDIT_BUDGET_SECONDS))

    with it("should write the new name on the cell of the class with the most arrows"):
        expect(self.queue_drawing).to(contain("ChatQueue"))

    with it("should take the renamed class off within the budget for one node edit"):
        expect(self.remove_took).to(be_below(_NODE_EDIT_BUDGET_SECONDS))

    with it("should take the class's card out of the model document"):
        expect(self.removed_model).not_to(contain("## RenamedInBudget"))

    with it("should take the class's cell off the drawing"):
        expect(self.removed_drawing).not_to(contain("RenamedInBudget"))
