"""A single node edit answers the person within a second: one rename of a class, an aggregate, a spec and a screen,
made through the cdd server's own node tools as a chat calls them, and one story rename and one step edit made as the
Story editor calls them, on a throwaway project holding this repository's story map and its scenarios, with markdown,
drawio, whiteboard and code active. The session's graph is current before the edit, as it is once the session is open
and a view shows the node; only the call's answer is timed. The Story editor's edits are answered as the cdd server
answers a call (``McpHost.answer_for_chat``), which writes the formats other than the node's own after the answer."""

import functools
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below, contain, equal, expect
from mamba import context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.agent_tools.agent_tools import ToolsetReference  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.graph.change_log import FidelityFormat  # noqa: E402
from harness.graph.file_lines import long_path  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import McpHost, ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "write-edits-to-active-formats"))
from node_edit_examples import (  # noqa: E402
    AGGREGATE_CODE, AGGREGATE_CODE_TEXT, BDD_REALIZATION, BDD_REALIZATION_TEXT, BDD_SPEC_CODE, BDD_SPEC_CODE_TEXT, BOUNDED_CONTEXT,
    CLASS_CODE, CLASS_CODE_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_USER, CLASS_USER_TEXT, DOMAIN_MODEL, DOMAIN_MODEL_TEXT,
    SCREEN_AGGREGATE, SCREEN_AGGREGATE_TEXT, SCREEN_VIEW, SCREEN_VIEW_TEXT, UX_MAP, UX_MAP_TEXT,
)

# What the person waits for after the click: the view shows the edit within this.
_ANSWER_BUDGET_SECONDS = 1.0
_SESSION = "size"
_STORY_MAP = ".context/story-map.md"
# The story map's drawings, written after a Story editor edit is answered.
_STORY_MAP_DRAWINGS = {format: FidelityFormat("stories", "story_map", format) for format in ("drawio", "whiteboard")}
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)
# Every format each practice offers its fidelities, chosen in the session.
_CHOSEN = {
    "stories": {"story_map": ("markdown", "drawio", "whiteboard"), "scenarios": ("markdown",), "acceptance_tests": ("python",)},
    "clean_engineering": {"model": ("markdown", "drawio", "whiteboard"), "code": ("python",)},
    "ddd": {"model": ("markdown", "drawio", "whiteboard"), "tactics": ("python",)},
    "bdd": {"realization": ("markdown",), "development": ("python",)},
    "ux": {"ia": ("drawio", "whiteboard"), "front_end_code": ("typescript",)},
}


def _drawn(practice: type, text: str, format: str, written_in: str = "markdown") -> str:
    """text, written in the practice's format written_in, as the practice's format renders it."""
    formats = practice().formats
    return formats.adapter_class(format)().render(formats.adapter_class(written_in)().parse(text))


class _SizedProject:
    """A throwaway project holding this repository's story map and every scenarios file, beside one file of each other
    practice and the drawings and code of it, every format chosen, served by the cdd server's toolsets through an MCP
    host, with the session's graph current."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        for source in [_REPO / ".context/story-map.md", *_REPO.glob("story_tests/**/*_story.test.md")]:
            target = long_path(self.root / source.relative_to(_REPO))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(long_path(source), target)
        files = {
            CLASS_MODEL: CLASS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT, CLASS_USER: CLASS_USER_TEXT, DOMAIN_MODEL: DOMAIN_MODEL_TEXT,
            AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n", BDD_REALIZATION: BDD_REALIZATION_TEXT,
            BDD_SPEC_CODE: BDD_SPEC_CODE_TEXT, UX_MAP: UX_MAP_TEXT, SCREEN_AGGREGATE: SCREEN_AGGREGATE_TEXT, SCREEN_VIEW: SCREEN_VIEW_TEXT,
            CLASS_MODEL.replace(".md", ".drawio"): _drawn(CleanEngineering, CLASS_MODEL_TEXT, "drawio"),
            CLASS_MODEL.replace(".md", ".whiteboard"): _drawn(CleanEngineering, CLASS_MODEL_TEXT, "whiteboard"),
            DOMAIN_MODEL.replace(".md", ".drawio"): _drawn(Ddd, DOMAIN_MODEL_TEXT, "drawio"),
            DOMAIN_MODEL.replace(".md", ".whiteboard"): _drawn(Ddd, DOMAIN_MODEL_TEXT, "whiteboard"),
            "ux/ux.drawio": _drawn(Ux, UX_MAP_TEXT, "drawio", "json"),
            "ux/ux.whiteboard": _drawn(Ux, UX_MAP_TEXT, "whiteboard", "json"),
            **{_STORY_MAP.replace(".md", f".{format}"): _drawn(Stories, (_REPO / _STORY_MAP).read_text(encoding="utf-8"), format) for format in _STORY_MAP_DRAWINGS},
        }
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for practice, fidelities in _CHOSEN.items():
            for fidelity, formats in fidelities.items():
                for format in formats:
                    self._server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": format, "is_chosen": True})
        ToolCall({}, self.root).session.session_graph.current()

    def renamed(self, tool: str, **arguments: str) -> "_Renamed":
        """The rename tool makes with arguments, called as a chat calls it, with how long its answer took."""
        log = ToolCall({}, self.root).session.graph.changes
        before = log.last_position
        started = time.perf_counter()
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        took = time.perf_counter() - started
        return _Renamed(took, json.dumps(answered, default=data_of), log.last_position - before)


    def edited_from_the_story_editor(self, tool: str, **arguments: str) -> "_EditedFromView":
        """The edit tool makes with arguments, answered as the cdd server answers the Story editor's call, with how long
        its answer took and how far the story map's drawings had written it when it answered. The test holds the change
        log's turn until then, as the call does, so the drawings' writes, made after the answer, wait for it."""
        log = ToolCall({}, self.root).session.graph.changes
        before = log.last_position
        with log.taking_turns:
            started = time.perf_counter()
            answered = self._host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host)), None)
            took = time.perf_counter() - started
            behind = {format: log.behind(drawing) for format, drawing in _STORY_MAP_DRAWINGS.items()}
        WRITES_AFTER_ANSWER.of(log).write_waiting()
        caught_up = {format: log.behind(drawing) for format, drawing in _STORY_MAP_DRAWINGS.items()}
        return _EditedFromView(_Renamed(took, json.dumps(answered), log.last_position - before), behind, caught_up)

    def first_story(self) -> dict[str, Any]:
        """The first story the Story editor shows on the story map."""
        return _first(self._host.answer_for_chat(ToolCall({"file": _STORY_MAP}, self.root, ToolRequest(tool="story-map.show", mcp_host=self._host)), None), "Story")

    def first_step(self) -> dict[str, Any]:
        """The first step of a scenario the Story editor shows, in the first scenarios file that writes one."""
        for scenarios in sorted(self.root.glob("story_tests/**/*_story.test.md")):
            file = scenarios.relative_to(self.root).as_posix()
            step = _first(self._host.answer_for_chat(ToolCall({"file": file}, self.root, ToolRequest(tool="story-map.show", mcp_host=self._host)), None), "Step")
            if step is not None:
                return step
        raise LookupError("no scenarios file of this repository writes a step")


def _first(shown: Any, kind: str) -> dict[str, Any] | None:
    """The first node of kind in shown, a map as a view's call answers it."""
    waiting = [shown]
    while waiting:
        each = waiting.pop(0)
        if isinstance(each, dict):
            if each.get("type") == kind:
                return each
            waiting.extend(each.values())
        elif isinstance(each, list):
            waiting.extend(each)
    return None


class _EditedFromView:
    """One Story editor edit's answer, with how many changes each story map drawing had still to write when it answered
    (behind), and once the writes after the answer were made (caught_up)."""

    def __init__(self, answered: "_Renamed", behind: dict[str, int], caught_up: dict[str, int]) -> None:
        self.answered = answered
        self.behind = behind
        self.caught_up = caught_up


class _Renamed:
    """One rename's answer: the seconds it took, the answer as its JSON, and how many changes the change log kept."""

    def __init__(self, seconds: float, answer: str, logged: int) -> None:
        self.seconds = seconds
        self.answer = answer
        self.logged = logged


@functools.cache
def _project() -> _SizedProject:
    return _SizedProject()


@functools.cache
def _story_renamed() -> _EditedFromView:
    story = _project().first_story()
    return _project().edited_from_the_story_editor("story.rename", file=story["file"], read_path=story["read_path"], name=f"{story['name']} Renamed")


@functools.cache
def _step_edited() -> _EditedFromView:
    step = _project().first_step()
    return _project().edited_from_the_story_editor("step.edit_text", file=step["file"], read_path=step["read_path"], text=f"{step['text']} edited")


@functools.cache
def _class_renamed() -> _Renamed:
    return _project().renamed("ooad-class.rename", file=CLASS_CODE, read_path="graph/change-log", name="ChangeJournal")


@functools.cache
def _aggregate_renamed() -> _Renamed:
    return _project().renamed("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")


@functools.cache
def _spec_renamed() -> _Renamed:
    return _project().renamed("spec.rename", file=BDD_REALIZATION, read_path="change-log", name="Change Journal")


@functools.cache
def _screen_renamed() -> _Renamed:
    return _project().renamed("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")


with description("a single node edit, made from a chat's node tool on a project the size of this repository's story map with every format active") as self:
    with context("a class renamed"):
        with it("answers within a second"):
            expect(_class_renamed().seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the renamed class"):
            expect(_class_renamed().answer).to(contain("ChangeJournal"))

        with it("keeps the rename in the change log"):
            expect(_class_renamed().logged).to(equal(1))

    with context("an aggregate renamed"):
        with it("answers within a second"):
            expect(_aggregate_renamed().seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the renamed aggregate"):
            expect(_aggregate_renamed().answer).to(contain("Purchase"))

        with it("keeps the rename in the change log"):
            expect(_aggregate_renamed().logged).to(equal(1))

    with context("a spec renamed"):
        with it("answers within a second"):
            expect(_spec_renamed().seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the renamed spec"):
            expect(_spec_renamed().answer).to(contain("Change Journal"))

        with it("keeps the rename in the change log"):
            expect(_spec_renamed().logged).to(equal(1))

    with context("a screen renamed"):
        with it("answers within a second"):
            expect(_screen_renamed().seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the renamed screen"):
            expect(_screen_renamed().answer).to(contain("Story Map"))

        with it("keeps the rename in the change log"):
            expect(_screen_renamed().logged).to(equal(1))

with description("a single node edit, made from the Story editor on a project the size of this repository's story map with markdown, drawio, whiteboard and code active") as self:
    with context("a story renamed"):
        with it("answers within a second"):
            expect(_story_renamed().answered.seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the renamed story"):
            expect(_story_renamed().answered.answer).to(contain(" Renamed"))

        with it("keeps the rename in the change log"):
            expect(_story_renamed().answered.logged).to(equal(1))

        with it("answers before the story map's drawings hold the rename, each badge yellow"):
            expect(_story_renamed().behind).to(equal({"drawio": 1, "whiteboard": 1}))

        with it("writes the rename in the story map's drawings after the answer"):
            expect(_story_renamed().caught_up).to(equal({"drawio": 0, "whiteboard": 0}))

    with context("a step's text edited"):
        with it("answers within a second"):
            expect(_step_edited().answered.seconds).to(be_below(_ANSWER_BUDGET_SECONDS))

        with it("answers with the edited step"):
            expect(_step_edited().answered.answer).to(contain(" edited"))

        with it("keeps the edit in the change log"):
            expect(_step_edited().answered.logged).to(equal(1))
