"""The person's budgets for node edits and validate, held on this repository's story map: a throwaway project holding
its story map and thin slice, each in markdown, draw.io and whiteboard, and every scenarios file, with every one of
those formats chosen in its session, served by the cdd server's toolsets as a chat calls them, with the session's graph
current before anything is timed.

The plan of card 2f5349326f11 gives a node edit, with every format written, 100 ms, and validate of one fidelity 2 s.
Validate holds its budget: 0.17 s here on 2026-12-12, and 0.5 to 1.3 s for one fidelity on a copy of the whole
repository, once it read the graph the server holds rather than its saved file. A node edit does not yet: here a story's
rename took 1.86 s with every format written on the morning of 2026-12-12 and 0.82 to 0.86 s that afternoon, and 1.07
to 1.2 s on a copy of the whole repository, most of it making the story map from the graph before the edit and after
it, and drawing the story map and the thin slice again after it; a step's rename in a scenarios file took 0.11 to
0.14 s here and 181 to 206 ms on the whole repository. That evening, with the map an edit saved kept for the next call
and the lines a rename writes over moving no node, a story's rename took 0.66 to 0.68 s here and 0.84 to 0.99 s on the
whole repository, and a step's 0.083 to 0.097 s here and 119 to 210 ms on the whole repository. With only the renamed
part drawn, and an edit asking only the nodes it changes, a story's rename took 0.20 to 0.27 s here and 135 to 170 ms in
the cdd server's own settings on the whole repository, and a step renamed or added 0.026 to 0.052 s here and 42 to 66 ms
there. A step's budgets are therefore the plan's, and a story's rename its time here with a margin for a loaded machine,
so an edit that grows slower fails here and says how long it took. On 2026-12-13, with an edit inside one top epic drawing
that epic alone over each drawing and a removal keeping the drawings' last renders, a story's rename took 0.17 to 0.18 s
here, a story added 0.27 to 0.32 s, given another actor or kind 0.19 to 0.23 s, moved among the stories beside it 0.24
to 0.30 s, taken off 0.14 to 0.17 s and a top epic's rename 0.20 to 0.21 s (card 2f5349326f11).

Each edit is timed as the cdd server answers a chat's call (*McpHost* ``answer_for_chat``): until it is answered, once the
Change Log, the markdown file and the graph hold it. The draw.io and whiteboard drawings are drawn after the answer
(*WritesAfterAnswer*), as ``mcp-fail-loud.md`` says drawings are, so they have no budget here; each spec checks instead that
they catch up with the edit and that no drawing failed. Timed until its drawings were written too, an added story took
1.2 to 1.6 s on 2026-12-16, of which the answer 0.2 to 0.25 s; a story's rename 0.34 to 0.38 s to its answer once the
project's files it searches for links were read once for the whole edit, rather than four times (card c682c9808a5b)."""

import json
import shutil
import time
from pathlib import Path

from expects import be_below, contain, equal, expect
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from harness.graph.change_log import CHANGE_LOG_FILE_NAME
from harness.graph.file_lines import long_path
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_REPOSITORY = Path(__file__).resolve().parents[2]
_SESSION = "budgets"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_STORY_MAP = ".context/story-map.md"
# The story map and the thin slice, each with the drawings beside it, as this repository keeps them.
_MAPS = [f".context/{name}.{suffix}" for name in ("story-map", "thin-slice") for suffix in ("md", "drawio", "whiteboard")]
_CHOSEN = {"story_map": ("markdown", "drawio", "claude_artifact"), "scenarios": ("markdown",)}
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.actions.validate.validate:Validate",
)
# The plan's budget for validate of one fidelity, which it holds.
_VALIDATE_BUDGET_SECONDS = 2.0
# A story's rename with every format written: 0.17 to 0.18 s here on 2026-12-13 (card 2f5349326f11), so 0.35 s; the
# plan's budget is 100 ms. A top epic's rename takes about as long, 0.20 to 0.21 s.
_STORY_RENAME_BUDGET_SECONDS = 0.35
_EPIC_RENAME_BUDGET_SECONDS = 0.45
# A step renamed, or added, in its scenarios file: the plan's budget, which each holds.
_STEP_RENAME_BUDGET_SECONDS = 0.1
# A story added, or given another actor or kind, draws the story map's drawings again, each the top epic the story is
# under alone: 0.27 to 0.32 s and 0.19 to 0.23 s here on 2026-12-13, where they took 0.39 to 0.50 s the day before on a
# copy of the whole repository, adding 0.76 to 0.86 s and another actor 23 s before that; a story taken off is 0.14 to
# 0.17 s, where it took 0.77 to 0.83 s; a story moved among those beside it 0.24 to 0.30 s, where it took 0.79 s
# (card 2f5349326f11), and 0.18 to 0.26 s once its story and the story it goes before were loaded from one map, made
# once. The plan's budget is 100 ms for each.
_STORY_ADDED_BUDGET_SECONDS = 0.5
_STORY_MOVED_BUDGET_SECONDS = 0.5
_STORY_REMOVED_BUDGET_SECONDS = 0.35
_STEP_ADDED_BUDGET_SECONDS = 0.1
# The most a change of a story map's node keeps in the Change Log, which keeps it in memory too until the graph is saved:
# a rename or removal kept every cell of the story map's and thin slice's drawings, 0.4 to 1 MB each, until 2026-12-13,
# and since then a story's rename 9 KB and a top epic's 45 KB, the cells drawn for it and under it (card 2f5349326f11).
_CHANGE_LINE_BUDGET_BYTES = 150_000
# A refresh after the four drawings beside the maps changed on disk, which reads no story file: 0.66 to 0.77 s on a copy
# of the whole repository, where it took 68 to 98 s before card 1fe90e0e984f, and less here.
_DRAWINGS_REFRESH_BUDGET_SECONDS = 1.0


def _read_path_of(answered: object) -> str:
    """The path of the node an edit answered a chat with: its data, or the node itself."""
    return answered["read_path"] if isinstance(answered, dict) else answered.read_path


class _Told(WriteFailuresTold):
    """What the graph tells a chat of a format that could not write an edit, or a file edited by hand."""

    def __init__(self) -> None:
        self.said: list[str] = []

    def failed(self, failure: FailedWrite) -> None:
        self.said.append(failure.said)

    def hand_edit(self, edit: HandEdit) -> None:
        self.said.append(edit.said)


class _StoryMapProject:
    """A throwaway project holding this repository's story map, thin slice and scenarios files, every format of them
    chosen, served by the cdd server's toolsets, its session's graph current."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        for source in [*(_REPOSITORY / path for path in _MAPS), *_REPOSITORY.glob("story_tests/**/*_story.test.md")]:
            target = long_path(self.root / source.relative_to(_REPOSITORY))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(long_path(source), target)
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for fidelity, formats in _CHOSEN.items():
            for format in formats:
                self._server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "stories", "fidelity": fidelity, "format": format, "is_chosen": True})
        ToolCall({}, self.root).session.session_graph.current()
        self.told = _Told()
        ToolCall({}, self.root).session.graph.failures_told = self.told

    def timed(self, tool: str, **arguments: object) -> tuple[float, str]:
        """The seconds tool took to answer, called with arguments as a chat calls it through the cdd server, and its
        answer as text; then the drawings it draws after its answer are drawn (*WritesAfterAnswer*), untimed, before this
        returns."""
        log = ToolCall({}, self.root).session.graph.changes
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True))
        started = time.perf_counter()
        answered = self._host.answer_for_chat(call, None)
        took = time.perf_counter() - started
        WRITES_AFTER_ANSWER.of(log).write_waiting()
        return took, str(answered)

    def answered_before_drawn(self, tool: str, **arguments: object) -> tuple[float, dict]:
        """The seconds tool took to answer, called with arguments as a chat calls it through the cdd server, and the node
        it answered, leaving the drawings it draws after its answer to be drawn while the next call is made
        (*WritesAfterAnswer*), as a chat's next edit is."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True))
        started = time.perf_counter()
        answered = self._host.answer_for_chat(call, None)
        return time.perf_counter() - started, answered

    def drawings_drawn(self) -> None:
        """Draw every drawing still waiting after the edits' answers."""
        WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()

    def refreshed_after_drawings_change(self, old: str, new: str) -> tuple[float, int]:
        """The seconds a refresh took in this process after new was written in place of old in each drawing beside the
        maps, as a hand edit leaves them, and how many files it read."""
        drawings = [path for path in _MAPS if not path.endswith(".md")]
        for path in drawings:
            (self.root / path).write_text(self.text_of(path).replace(old, new), encoding="utf-8")
        graph = ToolCall({}, self.root).session.graph
        started = time.perf_counter()
        graph.reads.refresh([str(self.root / path) for path in drawings])
        return time.perf_counter() - started, len(graph.scope.named)

    def first(self, kind: str, file: str) -> dict:
        """The first node of kind the Story editor shows of file."""
        waiting: list = [self._host.answer_for_chat(ToolCall({"file": file}, self.root, ToolRequest(tool="story-map.show", mcp_host=self._host)), None)]
        while waiting:
            each = waiting.pop(0)
            if isinstance(each, dict):
                if each.get("type") == kind:
                    return each
                waiting.extend(each.values())
            elif isinstance(each, list):
                waiting.extend(each)
        raise LookupError(f"{file} shows no {kind}")

    def first_scenarios_step(self) -> dict:
        """The first step of the first scenarios file that writes one."""
        for scenarios in sorted(self.root.glob("story_tests/**/*_story.test.md")):
            try:
                return self.first("Step", scenarios.relative_to(self.root).as_posix())
            except LookupError:
                continue
        raise LookupError("no scenarios file of this repository writes a step")

    def text_of(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")


with description("this repository's story map, with every format of it chosen") as self:
    with before.all:
        self.project = _StoryMapProject()
        story = self.project.first("Story", _STORY_MAP)
        renamed = f"{story['name']} Renamed"
        # The first rename is the warm-up: the formats' first render reads what the graph holds of them.
        self.project.timed("story.rename", file=story["file"], read_path=story["read_path"], name=renamed)
        moved = self.project.first("Story", _STORY_MAP)
        self.story_took, _ = self.project.timed("story.rename", file=moved["file"], read_path=moved["read_path"], name=story["name"])
        self.story_name = story["name"]
        # Card 4a59321f0013: a story renamed and named back at once, as a chat's round trip makes them, each answered while
        # the drawings of the one before are drawn: the drawing after the first answer held the edit turn about 6 s on
        # the dev lane, and the second rename waited behind it, 7.4 to 8.0 s in all.
        self.first_in_a_row_took, answered = self.project.answered_before_drawn("story.rename", file=_STORY_MAP, read_path=story["read_path"], name=renamed)
        self.second_in_a_row_took, _ = self.project.answered_before_drawn("story.rename", file=_STORY_MAP, read_path=_read_path_of(answered), name=story["name"])
        self.project.drawings_drawn()
        epic = {"file": _STORY_MAP, "read_path": story["read_path"].rsplit("/", 1)[0]}
        # A story added and taken off again, then each once more: the first of each is the warm-up.
        new = {"file": _STORY_MAP, "read_path": f"{epic['read_path']}/try-a-new-story"}
        self.project.timed("epic.new_story", **epic, name="Try A New Story")
        self.project.timed("story.remove", **new)
        self.story_added_took, _ = self.project.timed("epic.new_story", **epic, name="Try A New Story")
        self.drawn_once_added = [self.project.text_of(path) for path in _MAPS if path.startswith(".context/story-map.") and not path.endswith(".md")]
        self.actor_took, _ = self.project.timed("story.change_actor", **new, actor="Coach")
        self.kind_took, _ = self.project.timed("story.change_kind", **new, kind="system")
        # A story moved before the story above it and back: the first is the warm-up.
        self.project.timed("story.move_before", **new, other={"file": _STORY_MAP, "read_path": story["read_path"]})
        self.moved_took, _ = self.project.timed("story.move_before", file=_STORY_MAP, read_path=story["read_path"], other=new)
        self.story_removed_took, _ = self.project.timed("story.remove", **new)
        self.drawn_once_removed = [self.project.text_of(path) for path in _MAPS if path.startswith(".context/story-map.") and not path.endswith(".md")]
        # A top epic renamed and named back: the first is the warm-up.
        top = self.project.first("Epic", _STORY_MAP)
        self.project.timed("epic.rename", file=_STORY_MAP, read_path=top["read_path"], name=f"{top['name']} Renamed")
        renamed_top = self.project.first("Epic", _STORY_MAP)
        self.epic_took, _ = self.project.timed("epic.rename", file=_STORY_MAP, read_path=renamed_top["read_path"], name=top["name"])
        step = self.project.first_scenarios_step()
        self.project.timed("step.rename", file=step["file"], read_path=step["read_path"], name=f"{step['text']} edited")
        edited = self.project.first("Step", step["file"])
        self.step_took, _ = self.project.timed("step.rename", file=edited["file"], read_path=edited["read_path"], name=step["text"])
        scenario = {"file": step["file"], "read_path": step["read_path"].rsplit("/", 1)[0]}
        # The first edit that moves lines gathers the nodes by the files they name, which the next finds kept.
        self.project.timed("scenario.new_step", **scenario, step_type="then", text="the first step added is shown")
        self.added_took, _ = self.project.timed("scenario.new_step", **scenario, step_type="then", text="the second step added is shown")
        self.change_lines = [len(line) for log in self.project.root.glob(f".sessions/**/{CHANGE_LOG_FILE_NAME}") for line in log.read_text(encoding="utf-8").splitlines()]
        self.scenarios = self.project.text_of(step["file"])
        # The first validate reads every scenarios file the graph, opened by the files named, has not read yet: a first
        # read, 2.9 to 3.1 s here, which the person leaves alone (2026-12-15); the second is timed, 1.6 to 1.8 s.
        self.project.timed("validate.validate", guidance=["stories-story-map"])
        self.validate_took, self.report = self.project.timed("validate.validate", guidance=["stories-story-map"])
        self.failures_told = list(self.project.told.said)
        self.drawings_took, self.files_read = self.project.refreshed_after_drawings_change(self.story_name, f"{self.story_name} Drawn")

    with it("should write the story's name back in the story map's drawing"):
        expect(self.project.text_of(".context/story-map.drawio")).to(contain(self.story_name))

    with it("should draw a story added in the story map's draw.io drawing and whiteboard once it is answered"):
        expect(all("Try A New Story" in text for text in self.drawn_once_added)).to(equal(True))

    with it("should take a story taken off out of the story map's draw.io drawing and whiteboard once it is answered"):
        expect(any("Try A New Story" in text for text in self.drawn_once_removed)).to(equal(False))

    with it("should tell no drawing or other format that failed to write an edit"):
        expect(self.failures_told).to(equal([]))

    with it("should read no story file again once the drawings beside its maps change on disk"):
        expect(self.files_read).to(equal(4))

    with it("should refresh after the drawings beside its maps change on disk, within its budget"):
        expect(self.drawings_took).to(be_below(_DRAWINGS_REFRESH_BUDGET_SECONDS))

    with it("should keep each change in the Change Log within its budget"):
        expect(max(self.change_lines)).to(be_below(_CHANGE_LINE_BUDGET_BYTES))

    with it("should rename a story, answered within its budget"):
        expect(self.story_took).to(be_below(_STORY_RENAME_BUDGET_SECONDS))

    with it("should rename a story twice in a row, each answered within its budget while the drawings of the one before are drawn"):
        expect(max(self.first_in_a_row_took, self.second_in_a_row_took)).to(be_below(_STORY_RENAME_BUDGET_SECONDS))

    with it("should add a story, answered within its budget"):
        expect(self.story_added_took).to(be_below(_STORY_ADDED_BUDGET_SECONDS))

    with it("should take a story off, answered within its budget"):
        expect(self.story_removed_took).to(be_below(_STORY_REMOVED_BUDGET_SECONDS))

    with it("should give a story another actor, answered within its budget"):
        expect(self.actor_took).to(be_below(_STORY_ADDED_BUDGET_SECONDS))

    with it("should make a story a system story, answered within its budget"):
        expect(self.kind_took).to(be_below(_STORY_ADDED_BUDGET_SECONDS))

    with it("should move a story among the stories beside it, answered within its budget"):
        expect(self.moved_took).to(be_below(_STORY_MOVED_BUDGET_SECONDS))

    with it("should rename an epic at the top of the map, answered within its budget"):
        expect(self.epic_took).to(be_below(_EPIC_RENAME_BUDGET_SECONDS))

    with it("should rename a step of a scenarios file, answered within its budget"):
        expect(self.step_took).to(be_below(_STEP_RENAME_BUDGET_SECONDS))

    with it("should add a step to a scenarios file, answered within its budget"):
        expect(self.scenarios).to(contain("the second step added is shown"))
        expect(self.added_took).to(be_below(_STEP_ADDED_BUDGET_SECONDS))

    with it("should report the story map's validation"):
        expect(self.report).to(contain("Validation report for these artifacts"))

    with it("should validate the story map within the plan's budget for one fidelity"):
        expect(self.validate_took).to(be_below(_VALIDATE_BUDGET_SECONDS))
