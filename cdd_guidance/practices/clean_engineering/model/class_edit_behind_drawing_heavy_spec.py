"""The plan's budget for one node edit's answer, one second, held on a model document whose drawing is several arrows
behind it, as one is once classes related on the document were added by hand while a node tool failed (card
31d9b81ec20e): on a slice of this repository, the tools module, its code, its model document and the drawing beside it
with ten of its arrows taken off, served by the cdd server's toolsets as a chat calls them, the session's graph current
before anything is timed. Only the answer is timed: the drawing catches up, every missing arrow routed, in the writes
made after it.

On tools-model.md, 44 arrows behind its drawing, the next node edit routed every missing arrow, about 1.5 s an arrow,
65 s in all: a rename's answer drew the model onto the drawing to find its cells' ids before the graph took it
(*DrawnAgain* ``before``), and an edit made while an earlier one's drawing caught up waited for it
(*WritesAfterAnswer* ``write_waiting``)."""

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from expects import be_above_or_equal, be_below, contain, equal, expect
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
_SESSION = "behind"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_MODEL = "tools/.context/tools-model.md"
_DRAWING = "tools/.context/tools-model.drawio"
_ECHO = "tools/echo/echo"
_CLEAN_ENGINEERING = "clean_engineering"
# The class the drawing draws the most arrows to and from, 23 of them.
_QUEUE = "tools/prompt-queue/queue"
_CHAT_QUEUE = "tools/prompt-queue/chat-queue"
# The name the second rename gives the class: one no other class of the module has, since the slice's TypeScript
# declares a PromptQueue too (queue-order.ts), and a card two classes of one name are at joins neither (card 70f94bcaf3b0).
_SECOND_NAME = "RobotsQueue"
_COPIED = ("tools", ".context/config.json")
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
)
# How many arrows the drawing is behind its model document.
_ARROWS_TAKEN_OFF = 10
# The plan's budget for one node edit's answer.
_ANSWER_BUDGET_SECONDS = 1.0
_ARROW = re.compile(r'[ \t]*<mxCell [^>]*edge="1"[^>]*>.*?</mxCell>\r?\n', re.DOTALL)
# The cells an arrow joins, and the start of the id of each cell the drawing draws for a class of the slice's module.
_ENDS = re.compile(r'\b(?:source|target)="([^"]+)"')
_MODULE_CELL = "tools--"


def _arrows_on(drawing: str) -> int:
    return len(_ARROW.findall(drawing))


def _drawn_twice(arrows: list) -> list:
    """The ends of each arrow drawn more than once: an arrow taken off whose twin stays leaves the drawing no arrow
    behind, so the catch-up routes none and the drawing reads short. tools-model.drawio held 20 arrows twice from
    015e11306 (2026-12-18) to 2026-12-19, and this spec read 80 arrows against 90 (card f894abe55676)."""
    drawn: dict = {}
    for arrow in arrows:
        ends = tuple(_ENDS.findall(arrow.group(0)))
        drawn[ends] = drawn.get(ends, 0) + 1
    return [ends for ends, times in drawn.items() if times > 1]


class _BehindProject:
    """A throwaway project holding the slice, its drawing several arrows behind its model document, served by the cdd
    server's toolsets, its session's graph current."""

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
        self._committed(_MODEL, _DRAWING)
        self.arrows_before = self._arrows_taken_off()
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        ToolCall({}, self.root).session.session_graph.current()

    def _committed(self, *paths: str) -> None:
        """Write each of paths in the copy as the repository's last commit holds it: a model document or drawing left
        changed in the checkout by another chat's work is not the slice this spec times. A tools-model.drawio left with a
        second page since 2026-12-11 drew its catch-up on that page and read as 7 arrows short (card 7d05ab79fe6c)."""
        for path in paths:
            committed = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=_REPOSITORY, capture_output=True, check=True).stdout
            (self.root / path).write_bytes(committed)

    def _arrows_taken_off(self) -> int:
        """Take the drawing's last arrows between two classes of the slice off it, as a drawing is left when its
        document gained related classes by hand; answer how many arrows it drew before. An arrow to a class of another
        module, such as PromptNotify's to harness's HookServer, stays: the slice holds no such class, so no render of it
        draws that arrow, and since 2026-12-15 the drawing's last ten arrows were all such (card 70f94bcaf3b0)."""
        drawing = self.root / _DRAWING
        text = drawing.read_text(encoding="utf-8")
        arrows = list(_ARROW.finditer(text))
        self.arrows_drawn_twice = _drawn_twice(arrows)
        within = [arrow for arrow in arrows if all(end.startswith(_MODULE_CELL) for end in _ENDS.findall(arrow.group(0)))]
        for arrow in reversed(within[-_ARROWS_TAKEN_OFF:]):
            text = text[:arrow.start()] + text[arrow.end():]
        drawing.write_text(text, encoding="utf-8")
        return len(arrows)

    def opened(self, read_path: str) -> None:
        """Have the session's graph read the files the class at read_path is written in, as the calls a chat made before
        it renames the class have: the first read of a file is left out of the budget for an edit's answer
        (`mcp-fail-loud.md`), and read in the first rename it took 1.0 s of it (card 70f94bcaf3b0)."""
        ToolCall({}, self.root).session.graph.reads.open_path(_CLEAN_ENGINEERING, read_path)

    def answered_in(self, tool: str, **arguments: object) -> float:
        """The seconds tool took to answer, called with arguments as a chat calls it; the writes after its answer are
        not waited for. It is answered through the host, as a chat's call is (``McpHost.answer_for_chat``), so the call
        is the one being answered and the edit's other formats are written after its answer: answered by the toolsets
        alone, no call was, and the first rename routed every arrow the drawing lacked before it answered, 34 to 64 s
        (card 7d05ab79fe6c)."""
        started = time.perf_counter()
        self._host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)), None)
        return time.perf_counter() - started

    def written_everywhere(self) -> None:
        """Wait until every format wrote every edit answered."""
        WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()

    def text_of(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")

    def closed(self) -> None:
        """Wait for the writes still to make and remove the project."""
        self.written_everywhere()
        self._project.close()


with description("a class of a model document whose drawing is several arrows behind it, edited by its node tools") as self:
    with before.all:
        self.project = _BehindProject()
        self.project.opened(_QUEUE)
        self.first_rename_took = self.project.answered_in("ooad-class.rename", file=_MODEL, read_path=_QUEUE, name="ChatQueue")
        self.added_meanwhile_took = self.project.answered_in("ooad-class.new_class_after", file=_MODEL, read_path=_ECHO, name="AddedWhileDrawing", description="AddedWhileDrawing, added while the drawing caught up.")
        self.project.written_everywhere()
        self.caught_up = self.project.text_of(_DRAWING)
        self.second_rename_took = self.project.answered_in("ooad-class.rename", file=_MODEL, read_path=_CHAT_QUEUE, name=_SECOND_NAME)
        self.project.written_everywhere()
        self.renamed_again = self.project.text_of(_DRAWING)

    with after.all:
        self.project.closed()

    with it("should find each arrow drawn once on the drawing the slice starts from"):
        expect(self.project.arrows_drawn_twice).to(equal([]))

    with it("should answer the first rename after a start within the budget for one node edit's answer"):
        expect(self.first_rename_took).to(be_below(_ANSWER_BUDGET_SECONDS))

    with it("should answer an edit made while the drawing catches up within the budget for one node edit's answer"):
        expect(self.added_meanwhile_took).to(be_below(_ANSWER_BUDGET_SECONDS))

    with it("should draw every arrow the drawing was behind once the writes after the answers are made"):
        expect(_arrows_on(self.caught_up)).to(be_above_or_equal(self.project.arrows_before))

    with it("should draw the class added while the drawing caught up"):
        expect(self.caught_up).to(contain("AddedWhileDrawing"))

    with it("should answer a rename on the drawing caught up within the budget for one node edit's answer"):
        expect(self.second_rename_took).to(be_below(_ANSWER_BUDGET_SECONDS))

    with it("should write the second new name on the renamed class's cell"):
        expect(self.renamed_again).to(contain(_SECOND_NAME))

    with it("should leave the first new name on no cell of the drawing"):
        expect(self.renamed_again).not_to(contain("ChatQueue"))
