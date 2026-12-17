"""A single node edit answers the person before its drawings are drawn: one rename of a class, an aggregate, a
spec and a screen, an aggregate's description edited, an aggregate moved and removed, a class added after another,
made through the cdd server's own node tools as a chat calls them, and one story rename and one step edit made as the
Story editor calls them, on a throwaway project holding a generated story map as large as this repository's and
scenarios of a few of its sub-epics (generated_stories.py), with markdown, drawio, whiteboard and code active. The
session's graph is current before the edit, as it is once the session is open and a view shows the node; only the call's
answer is timed. The Story editor's edits are answered as the cdd server
answers a call (``McpHost.answer_for_chat``), which writes the markdown and code files before the answer and draws the drawings after it. The
change log is the record of the edit: each is checked by the line the call wrote in the change log file, never by the
graph's JSON, which is saved later and onto which a load replays the log. The first edit after a restart is made by a
cdd server started in a process of its own on the same project once the first process ended, which warms the graph of
every session open there as it starts."""

import functools
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.agent_tools.agent_tools import ToolsetReference  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.annotations.name import Name  # noqa: E402
from harness.graph.change_log import FidelityFormat  # noqa: E402
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.markdown.format import Format  # noqa: E402
from harness.mcp.mcp_server import McpHost, ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "write-edits-to-active-formats"))
from node_edit_examples import (  # noqa: E402
    AGGREGATE_CODE, AGGREGATE_CODE_TEXT, BDD_REALIZATION, BDD_REALIZATION_TEXT, BDD_SPEC_CODE, BDD_SPEC_CODE_TEXT, BOUNDED_CONTEXT,
    CLASS_CODE, CLASS_CODE_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_USER, CLASS_USER_TEXT, DOMAIN_MODEL, DOMAIN_MODEL_TEXT,
    SCREEN_AGGREGATE, SCREEN_AGGREGATE_TEXT, SCREEN_VIEW, SCREEN_VIEW_TEXT, UX_MAP, UX_MAP_TEXT,
)

sys.path.insert(0, str(_REPO / "story_tests"))
from generated_stories import SCENARIOS_FILE, GeneratedStories, write_stories  # noqa: E402
from written_targets import WrittenTargets  # noqa: E402

# The story whose scenarios write the targets held here, and those targets.
_STORY = "map-work-into-knowledge-graph/record-graph-changes/keep-node-edit-in-change-log"
_TARGETS = WrittenTargets(f"story_tests/{_STORY}/keep_node_edit_in_change_log_story.test.md")
_SINGLE_EDIT = f"{_STORY}/a-single-node-edit-answers-the-person-before-its-drawings-are-drawn"
_EDIT_AFTER_EDIT = f"{_STORY}/a-node-edit-made-just-after-another-is-answered-without-waiting-for-the-drawings-of-the-one-before"
# What the first of two renames in a row adds to the story's name; the second takes it back off.
_NAMED_AGAIN = " Named Again"
_SESSION = "size"
_STORY_MAP = ".context/story-map.md"
# The story map's drawings, written after a Story editor edit is answered.
_STORY_MAP_DRAWINGS = {format: FidelityFormat("stories", "story_map", format) for format in ("drawio", "claude_artifact")}
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
# The domain model with a second aggregate, Payment, after Book in the Catalog context: both are read from the model
# alone, so a move puts Payment before Book and a removal takes it out.
_DOMAIN_MODEL_TEXT = DOMAIN_MODEL_TEXT + "\n### Payment\n\nTaking the money for a book.\n\n#### Payment <<Aggregate Root>> <<Entity>>\n\n+ amount: int\n"
# A class model of classes no code declares yet, each read from its card alone, after one of which a class is added.
_LEDGER_MODEL = "ledger/.context/ledger-model.md"
_LEDGER_MODEL_TEXT = "# Ledger Model\n\n## Ledger\n\nEvery entry, in order.\n\n## Entry\n\nOne amount moved.\n"
# The longest a restarted server's start may take to warm the session's graph before the spec gives up on it.
_WARM_SECONDS = 120
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.ddd.model.building_blocks:DomainClass",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
    "cdd_guidance.practices.bdd.model.nodes:Context",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)
# Every format each practice offers its fidelities, chosen in the session.
_CHOSEN = {
    "stories": {"story_map": ("markdown", "drawio", "claude_artifact"), "scenarios": ("markdown",), "acceptance_tests": ("python",)},
    "clean_engineering": {"model": ("markdown", "drawio", "claude_artifact"), "code": ("python",)},
    "ddd": {"model": ("markdown", "drawio", "claude_artifact"), "tactics": ("python",)},
    "bdd": {"realization": ("markdown",), "development": ("python",)},
    "ux": {"ia": ("drawio", "claude_artifact"), "front_end_code": ("typescript",)},
}


def _drawn(practice: type, text: str, file: str, written_in: str = "markdown") -> str:
    """text, written in the practice's format written_in, as the practice draws file, by its extension's format at the
    fidelity that declares file (``PracticeFormats.writing``), since UX draws a Claude artifact by each fidelity's own
    adapter."""
    formats = practice().formats.writing(file)
    return formats.adapter_class(Format.from_extension(Path(file).suffix))().render(formats.adapter_class(written_in)().parse(text))


def _drawings_beside(file: str) -> list[str]:
    """The draw.io and Claude artifact drawings kept beside file, under its name, each by its format's extension."""
    return [str(Path(file).with_suffix(Format(format).extension).as_posix()) for format in ("drawio", "claude_artifact")]


class _SizedProject:
    """A throwaway project holding the generated story map and scenarios files, beside one file of each other practice and the drawings and code of it, every format chosen, served by the cdd server's toolsets through an MCP
    host, with the session's graph current."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        write_stories(self.root)
        files = {
            CLASS_MODEL: CLASS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT, CLASS_USER: CLASS_USER_TEXT, DOMAIN_MODEL: _DOMAIN_MODEL_TEXT,
            AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n", _LEDGER_MODEL: _LEDGER_MODEL_TEXT, BDD_REALIZATION: BDD_REALIZATION_TEXT,
            BDD_SPEC_CODE: BDD_SPEC_CODE_TEXT, UX_MAP: UX_MAP_TEXT, SCREEN_AGGREGATE: SCREEN_AGGREGATE_TEXT, SCREEN_VIEW: SCREEN_VIEW_TEXT,
            **{drawing: _drawn(CleanEngineering, CLASS_MODEL_TEXT, drawing) for drawing in _drawings_beside(CLASS_MODEL)},
            **{drawing: _drawn(Ddd, DOMAIN_MODEL_TEXT, drawing) for drawing in _drawings_beside(DOMAIN_MODEL)},
            **{drawing: _drawn(Ux, UX_MAP_TEXT, drawing, "json") for drawing in _drawings_beside(UX_MAP)},
            **{drawing: _drawn(Stories, (self.root / _STORY_MAP).read_text(encoding="utf-8"), drawing) for drawing in _drawings_beside(_STORY_MAP)},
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
        before = ToolCall({}, self.root).session.graph.changes.last_position
        started = time.perf_counter()
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        took = time.perf_counter() - started
        return _Renamed(took, json.dumps(answered, default=data_of), self.logged_since(before))

    def logged_since(self, position: int) -> list[str]:
        """The operation of each change the change log file holds after position, in the order its lines write them: the
        file of the checkout's one graph, kept in its main session's folder whichever session made the edit."""
        file = ToolCall({}, self.root).session.graph.changes.file
        lines = (json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip())
        return [line["operation"] for line in lines if "operation" in line and line["position"] > position]

    def restarted(self, edits: list[tuple[str, dict[str, str]]]) -> dict[str, float]:
        """The seconds each of edits took to answer, made in order by a cdd server started in a process of its own on
        this project once this one has ended as a process ends: its writes after the answers made, its graph saved."""
        WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()
        UNSAVED_GRAPHS.save_all()
        ran = subprocess.run([sys.executable, "-c", _RESTARTED_SERVER, str(self.root), str(_REPO), json.dumps(_TOOLSETS), json.dumps(edits), str(_WARM_SECONDS)], capture_output=True, text=True, encoding="utf-8", timeout=_WARM_SECONDS * 2)
        if ran.returncode != 0:
            raise RuntimeError(f"the restarted cdd server failed: {ran.stderr[-2000:]}")
        return json.loads(ran.stdout.strip().splitlines()[-1])


    def edited_from_the_story_editor(self, tool: str, **arguments: str) -> "_EditedFromView":
        """The edit tool makes with arguments, answered as the cdd server answers the Story editor's call, with how long
        its answer took and how far the story map's drawings had written it when it answered. The test holds the change
        log's turn until then, as the call does, so the drawings' writes, made after the answer, wait for it."""
        log = ToolCall({}, self.root).session.graph.changes
        before = log.last_position
        with log.taking_turns:
            started = time.perf_counter()
            answered = self._host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True, from_a_view=True)), None)
            took = time.perf_counter() - started
            behind = {format: log.behind(drawing) for format, drawing in _STORY_MAP_DRAWINGS.items()}
        WRITES_AFTER_ANSWER.of(log).write_waiting()
        caught_up = {format: log.behind(drawing) for format, drawing in _STORY_MAP_DRAWINGS.items()}
        return _EditedFromView(_Renamed(took, json.dumps(answered), self.logged_since(before)), behind, caught_up)

    def renamed_and_named_back(self, story: dict[str, Any]) -> "_NamedBack":
        """story renamed from the Story editor, then named back at once while the story map's drawings of the first
        rename are still to be drawn: the test holds the change log's turn over both answers, as the drawings' writes
        wait for it, then lets them write. How long the second answer took, how many changes each drawing had still to
        write when it answered, and each drawing's text once the writes after the answers were made."""
        log = ToolCall({}, self.root).session.graph.changes
        renamed = f"{story['name']}{_NAMED_AGAIN}"
        files = {Format.from_extension(Path(drawing).suffix).name: self.root / drawing for drawing in _drawings_beside(_STORY_MAP)}
        with _WritesMade(WRITES_AFTER_ANSWER.of(log), log) as made:
            with log.taking_turns:
                watching = _DrawingsWatched(log, files)
                self._answered_for_the_story_editor("story.rename", file=story["file"], read_path=story["read_path"], name=renamed)
                renames = [log.last_position]
                started = time.perf_counter()
                answered = self._answered_for_the_story_editor("story.rename", file=story["file"], read_path=f"{story['read_path'].rpartition('/')[0]}/{Name(renamed).kebab}", name=story["name"])
                took = time.perf_counter() - started
                renames.append(log.last_position)
                behind = {format: log.behind(drawing) for format, drawing in _STORY_MAP_DRAWINGS.items()}
                watching.look()
            watching.start()
            WRITES_AFTER_ANSWER.of(log).write_waiting()
            watching.stop()
        drawn = {format: file.read_text(encoding="utf-8") for format, file in files.items()}
        return _NamedBack(took, json.dumps(answered), behind, drawn, watching, renames, made.positions)

    def _answered_for_the_story_editor(self, tool: str, **arguments: str) -> Any:
        return self._host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True, from_a_view=True)), None)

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


class _NamedBack:
    """A story renamed and named back at once from the Story editor: the seconds the second answer took, that answer as
    its JSON, how many changes each story map drawing had still to write when it answered (behind), and the text of
    each drawing, by its format, once the writes after both answers were made (drawn)."""

    def __init__(self, seconds: float, answer: str, behind: dict[str, int], drawn: dict[str, str], watched: "_DrawingsWatched", renames: list[int], made: list[int]) -> None:
        self.seconds = seconds
        self.answer = answer
        self.behind = behind
        self.drawn = drawn
        self.watched = watched
        # The change log's position of each rename, in the order they were made, and of the edit each write after the
        # answers was for, in the order the writes were made.
        self.renames = renames
        self.made = made


class _WritesMade:
    """A spy on the writes after edits' answers of one change log (*WritesAfterAnswer*) while the block runs: each
    drawing added (``add``) is noted with the change log's last position as it is added, the position of the edit that
    just added it, and each write made (``_made``) with the position of the edit it was added for, in the order the
    writes are made. A drawing is drawn from the graph as it stands, so its text and the changes still waiting can look
    the same whichever edit's write ran first: the order of the writes made is what tells a queue that writes the second
    edit's drawings before the first's."""

    def __init__(self, writes: Any, log: Any) -> None:
        self._writes = writes
        self._log = log
        self._added: dict[Any, int] = {}
        self.positions: list[int] = []

    def __enter__(self) -> "_WritesMade":
        add, made = self._writes.add, self._writes._made

        def added(drawn: Any) -> None:
            self._added[drawn] = self._log.last_position
            add(drawn)

        def made_now(asking: str, write: Any) -> None:
            if write in self._added:
                self.positions.append(self._added[write])
            made(asking, write)

        self._writes.add, self._writes._made = added, made_now
        return self

    def __exit__(self, *raised: object) -> None:
        del self._writes.add, self._writes._made


class _DrawingsWatched:
    """The changes each story map drawing still had to write each time the test looked while the writes after the
    answers were made, by the positions of the changes in the change log, the first made first: each state kept once
    while it stayed (waiting, by the drawing's format). The drawings are drawn from the graph as it stands, so a drawing
    of the first rename holds the name the second gave back: what shows the writes were made, and in the order the
    edits were, is the changes waiting leaving the drawing one by one, the first made first."""

    _LOOK_SECONDS = 0.002

    def __init__(self, log: Any, files: dict[str, Path]) -> None:
        self._log = log
        self._formats = list(files)
        self._running = threading.Event()
        self._thread = threading.Thread(target=self._look, daemon=True)
        self.waiting: dict[str, list[tuple[int, ...]]] = {format: [] for format in files}

    def start(self) -> None:
        self._running.set()
        self._thread.start()

    def stop(self) -> None:
        self._running.clear()
        self._thread.join()
        self.look()

    def written_in_order(self, format: str) -> bool:
        """Whether each state of the drawing's waiting changes is what the one before it still waited for, less the
        changes written first: a write out of order or twice leaves a state that is no such rest."""
        states = self.waiting[format]
        return all(later == earlier[len(earlier) - len(later):] and len(later) < len(earlier) for earlier, later in zip(states, states[1:]))

    def _look(self) -> None:
        while self._running.is_set():
            self.look()
            time.sleep(self._LOOK_SECONDS)

    def look(self) -> None:
        """Note which changes each drawing waits for now."""
        for format in self._formats:
            waiting = tuple(change.position for change in self._log.waiting_for(_STORY_MAP_DRAWINGS[format]))
            if not self.waiting[format] or self.waiting[format][-1] != waiting:
                self.waiting[format].append(waiting)


class _Renamed:
    """One rename's answer: the seconds it took, the answer as its JSON, and the operation of each change its call
    wrote in the change log file."""

    def __init__(self, seconds: float, answer: str, logged: list[str]) -> None:
        self.seconds = seconds
        self.answer = answer
        self.logged = logged


@functools.cache
def _project() -> _SizedProject:
    return _SizedProject()


@functools.cache
def _single_edit_limit() -> float:
    """What the person waits for after the click, in seconds: the limit the scenario of a single node edit writes."""
    return _TARGETS.of(_SINGLE_EDIT).limit


# A cdd server started on the project: its toolsets made, the graph of every session open there warmed as a server
# warms them when it starts, then each edit made as a chat calls it, the seconds each answer took printed as JSON.
_RESTARTED_SERVER = """
import json, sys, time
from pathlib import Path
root, repo = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo))
from harness.installation.repository_toolsets import RepositoryToolsets
RepositoryToolsets(repo).ensure_import_path()
import cdd_guidance.practices
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import SESSION_OPENING, ToolCall, ToolRequest
from harness.mcp.mcp_server import McpHost, ProjectToolsets
server = ProjectToolsets(project=root)
server.start([ToolsetReference.parsed(reference) for reference in json.loads(sys.argv[3])])
host = McpHost(server)
SESSION_OPENING.warm_open_in(ToolCall(project=root, request=ToolRequest(mcp_host=host, answers_a_chat=True)))
graph, given_up = ToolCall({}, root).session.graph, time.monotonic() + float(sys.argv[5])
while not graph.reads.holds_whole_read and time.monotonic() < given_up:
    time.sleep(0.05)
answered = {}
for tool, arguments in json.loads(sys.argv[4]):
    started = time.perf_counter()
    server.answer(tool, ToolCall(arguments, root, ToolRequest(tool=tool, mcp_host=host, answers_a_chat=True)))
    answered[tool] = time.perf_counter() - started
print(json.dumps(answered))
"""


@functools.cache
def _after_restart() -> dict[str, float]:
    """Each rename's answer, in seconds, made by a cdd server restarted after the first server's renames."""
    for renamed in (_class_renamed, _aggregate_renamed, _spec_renamed, _screen_renamed):
        renamed()
    return _project().restarted([
        ("ooad-class.rename", {"file": CLASS_CODE, "read_path": "graph/change-journal", "name": "ChangeRecord"}),
        ("aggregate.rename", {"file": DOMAIN_MODEL, "read_path": "ordering/purchase", "name": "Sale"}),
        ("spec.rename", {"file": BDD_REALIZATION, "read_path": "change-journal", "name": "Change Record"}),
        ("screen.rename", {"file": UX_MAP, "read_path": "ordering/story-map", "name": "Story Board"}),
    ])


@functools.cache
def _story_renamed() -> _EditedFromView:
    story = _project().first_story()
    return _project().edited_from_the_story_editor("story.rename", file=story["file"], read_path=story["read_path"], name=f"{story['name']} Renamed")


@functools.cache
def _edit_after_edit_limit() -> float:
    """What the person waits for the second of two edits in a row, in seconds: the limit its scenario writes."""
    return _TARGETS.of(_EDIT_AFTER_EDIT).limit


def _first_story_name() -> str:
    return _project().first_story()["name"]


@functools.cache
def _named_back() -> _NamedBack:
    return _project().renamed_and_named_back(_project().first_story())


@functools.cache
def _step_edited() -> _EditedFromView:
    step = _project().first_step()
    return _project().edited_from_the_story_editor("step.rename", file=step["file"], read_path=step["read_path"], name=f"{step['text']} edited")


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
def _aggregate_moved() -> _Renamed:
    other = {"file": DOMAIN_MODEL, "read_path": "catalog/book"}
    return _project().renamed("aggregate.move_before", file=DOMAIN_MODEL, read_path="catalog/payment", other=other)


@functools.cache
def _aggregate_removed() -> _Renamed:
    _aggregate_moved()
    return _project().renamed("aggregate.remove", file=DOMAIN_MODEL, read_path="catalog/payment")


@functools.cache
def _aggregate_described() -> _Renamed:
    return _project().renamed("aggregate.edit_description", file=DOMAIN_MODEL, read_path="catalog/book", description="A book keeps one price at a time.")


@functools.cache
def _class_added() -> _Renamed:
    return _project().renamed("ooad-class.new_class_after", file=_LEDGER_MODEL, read_path="ledger", name="Account", description="Where entries are kept.")


@functools.cache
def _member_added() -> _Renamed:
    return _project().renamed("ooad-class.new_member", file=_LEDGER_MODEL, read_path="entry", declaration="amount: int")


@functools.cache
def _block_marked() -> _Renamed:
    # The aggregate Order is renamed Purchase first, so the block is named under the aggregate's path as it is then.
    _aggregate_renamed()
    return _project().renamed("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/purchase/order-line", stereotypes=["Entity"])


@functools.cache
def _it_added() -> _Renamed:
    # The spec is renamed Change Journal first, which renames its first top describe with it, so the context is named
    # under both as they are then.
    _spec_renamed()
    return _project().renamed("context.new_observation", file=BDD_REALIZATION, read_path="change-journal/change-journal/that-an-edit-is-appended", name="should flush the change")


@functools.cache
def _screen_renamed() -> _Renamed:
    return _project().renamed("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")


with description("a single node edit, made from a chat's node tool on a project the size of this repository's story map with every format active") as self:
    with context("a class renamed"):
        with it("answers within a second"):
            expect(_class_renamed().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the renamed class"):
            expect(_class_renamed().answer).to(contain("ChangeJournal"))

        with it("writes the rename in the change log"):
            expect(_class_renamed().logged).to(equal(["rename"]))

    with context("an aggregate renamed"):
        with it("answers within a second"):
            expect(_aggregate_renamed().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the renamed aggregate"):
            expect(_aggregate_renamed().answer).to(contain("Purchase"))

        with it("writes the rename in the change log"):
            expect(_aggregate_renamed().logged).to(equal(["rename"]))

    with context("a spec renamed"):
        with it("answers within a second"):
            expect(_spec_renamed().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the renamed spec"):
            expect(_spec_renamed().answer).to(contain("Change Journal"))

        with it("writes the rename in the change log"):
            expect(_spec_renamed().logged).to(equal(["rename"]))

    with context("a screen renamed"):
        with it("answers within a second"):
            expect(_screen_renamed().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the renamed screen"):
            expect(_screen_renamed().answer).to(contain("Story Map"))

        with it("writes the rename in the change log"):
            # Each record naming the screen is led to its new path by its own relink, kept in the log beside the rename.
            expect(_screen_renamed().logged).to(equal(["rename", "relink", "relink"]))

    with context("an aggregate's description edited"):
        with it("answers within a second"):
            expect(_aggregate_described().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the described aggregate"):
            expect(_aggregate_described().answer).to(contain("Book"))

        with it("writes the description edit in the change log"):
            expect(_aggregate_described().logged).to(equal(["edit_description"]))

    with context("an aggregate moved before another"):
        with it("answers within a second"):
            expect(_aggregate_moved().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the moved aggregate"):
            expect(_aggregate_moved().answer).to(contain("Payment"))

        with it("writes the move in the change log"):
            expect(_aggregate_moved().logged).to(equal(["move_before"]))

    with context("an aggregate removed"):
        with it("answers within a second"):
            expect(_aggregate_removed().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the removed aggregate"):
            expect(_aggregate_removed().answer).to(contain("Payment"))

        with it("writes the removal in the change log"):
            expect(_aggregate_removed().logged).to(equal(["remove"]))

    with context("a class added after another"):
        with it("answers within a second"):
            expect(_class_added().seconds).to(be_below(_single_edit_limit()))

        with it("answers with the added class"):
            expect(_class_added().answer).to(contain("Account"))

        with it("writes the addition in the change log"):
            expect(_class_added().logged).to(equal(["new_class_after"]))

    with context("a member added to a class"):
        with it("answers within a second"):
            expect(_member_added().seconds).to(be_below(_single_edit_limit()))

        with it("writes the addition in the change log"):
            expect(_member_added().logged).to(equal(["new_member"]))

    with context("a building block marked an entity"):
        with it("answers within a second"):
            expect(_block_marked().seconds).to(be_below(_single_edit_limit()))

        with it("writes the edit in the change log"):
            # Made an entity, the block is given its identity, an edit logged as its own (e108277ab).
            expect(_block_marked().logged).to(equal(["set_stereotypes", "set_identity"]))

    with context("an it added to a spec's context"):
        with it("answers within a second"):
            expect(_it_added().seconds).to(be_below(_single_edit_limit()))

        with it("writes the addition in the change log"):
            expect(_it_added().logged).to(equal(["new_observation"]))

with description("a single node edit, made from the Story editor on a project the size of this repository's story map with markdown, drawio, whiteboard and code active") as self:
    with context("a story renamed"):
        with it("answers within a second"):
            expect(_story_renamed().answered.seconds).to(be_below(_single_edit_limit()))

        with it("answers with the renamed story"):
            expect(_story_renamed().answered.answer).to(contain(" Renamed"))

        with it("writes the rename in the change log"):
            expect(_story_renamed().answered.logged).to(equal(["rename"]))

        with it("answers before the story map's drawings hold the rename, each badge yellow"):
            expect(_story_renamed().behind).to(equal({"drawio": 1, "claude_artifact": 1}))

        with it("writes the rename in the story map's drawings after the answer"):
            expect(_story_renamed().caught_up).to(equal({"drawio": 0, "claude_artifact": 0}))

    with context("a step's text edited"):
        with it("answers within a second"):
            expect(_step_edited().answered.seconds).to(be_below(_single_edit_limit()))

        with it("answers with the edited step"):
            expect(_step_edited().answered.answer).to(contain(" edited"))

        with it("writes the edit in the change log"):
            expect(len(_step_edited().answered.logged)).to(equal(1))

    with context("a story renamed, then named back at once while the drawings of the first rename are still to be drawn"):
        with it("answers the second rename within its limit"):
            expect(_named_back().seconds).to(be_below(_edit_after_edit_limit()))

        with it("shows the story under its first name"):
            expect(_named_back().answer).not_to(contain(_NAMED_AGAIN))

        with it("answers before the story map's drawings hold either rename"):
            expect(_named_back().behind).to(equal({"drawio": 2, "claude_artifact": 2}))

        with it("draws both renames after the second answer, so no drawing shows the name the first rename gave"):
            expect([text for text in _named_back().drawn.values() if _NAMED_AGAIN in text]).to(equal([]))

        with it("draws the story's own name in the drawio drawing"):
            expect(_named_back().drawn["drawio"]).to(contain(_first_story_name()))

        with it("draws the story's own name in the Claude artifact drawing"):
            expect(_named_back().drawn["claude_artifact"]).to(contain(_first_story_name()))

        with it("starts the drawio drawing with the first rename and the second waiting, in the order they were made"):
            expect(len(_named_back().watched.waiting["drawio"][0])).to(equal(2))

        with it("starts the Claude artifact drawing with the first rename and the second waiting, in the order they were made"):
            expect(len(_named_back().watched.waiting["claude_artifact"][0])).to(equal(2))

        with it("writes the first rename into the drawio drawing, leaving the second waiting, before the second"):
            expect(_named_back().watched.waiting["drawio"][1:2]).to(equal([_named_back().watched.waiting["drawio"][0][1:]]))

        with it("writes the first rename into the Claude artifact drawing, leaving the second waiting, before the second"):
            expect(_named_back().watched.waiting["claude_artifact"][1:2]).to(equal([_named_back().watched.waiting["claude_artifact"][0][1:]]))

        with it("makes the writes of the first rename's drawings before those of the second, once each"):
            expect(_named_back().made).to(equal(_named_back().renames))

        with it("ends the drawio drawing with no change waiting, each written once and in order"):
            expect((_named_back().watched.waiting["drawio"][-1], _named_back().watched.written_in_order("drawio"))).to(equal(((), True)))

        with it("ends the Claude artifact drawing with no change waiting, each written once and in order"):
            expect((_named_back().watched.waiting["claude_artifact"][-1], _named_back().watched.written_in_order("claude_artifact"))).to(equal(((), True)))

with description("the first node edits after the cdd server restarts, on a project the size of this repository's story map with every format active") as self:
    with it("answers the first, a class renamed, within a second"):
        expect(_after_restart()["ooad-class.rename"]).to(be_below(_single_edit_limit()))

    with it("answers an aggregate renamed next within a second"):
        expect(_after_restart()["aggregate.rename"]).to(be_below(_single_edit_limit()))

    with it("answers a spec renamed next within a second"):
        expect(_after_restart()["spec.rename"]).to(be_below(_single_edit_limit()))

    with it("answers a screen renamed next within a second"):
        expect(_after_restart()["screen.rename"]).to(be_below(_single_edit_limit()))


class _Batch:
    """count steps of the 250-node scenarios file changed in one batch, with what the batch answered and wrote."""

    def __init__(self, stories: GeneratedStories, count: int) -> None:
        self._scenario = f"{_STORY}/a-batch-of-{count}-node-edits-is-answered-with-its-files-written"
        edits = stories.step_edits(count)
        answered = stories.call("graph.batch", edits=edits)
        self._seconds = answered.seconds
        self.places = [edit["position"] for edit in json.loads(answered.answer)["edits"] if not edit["failure"]]
        self.written = stories.written_in(edits[0]["arguments"]["name"].rsplit(" ", 1)[0])

    def missed_target(self) -> str:
        """How the batch missed the target of the scenario of its size, its time kept as that target's measured fact."""
        return _TARGETS.missed(self._scenario, self._seconds)


with description("a single node edit of a story, a step, a class, an aggregate, a spec and a screen, on a project with every format active") as self:
    with it("keeps its slowest answer to the target its scenario writes"):
        edits = (_class_renamed(), _aggregate_renamed(), _spec_renamed(), _screen_renamed(), _story_renamed().answered, _step_edited().answered)
        expect(_TARGETS.missed(_SINGLE_EDIT, max(edit.seconds for edit in edits))).to(equal(""))

with description("a batch of node edits, made from a chat on a scenarios file of 250 nodes and the story test code of its scenarios, in a project with a story map the size of this repository's and its drawings off") as self:
    with before.all:
        self.stories = GeneratedStories()
        self.nodes = self.stories.nodes_of_the_scenarios_file
        # The warm-up: the first batch reads what the next ones find kept.
        _Batch(self.stories, 5)

    with after.all:
        self.stories.close()

    with it("changes a file of 250 nodes"):
        expect(self.nodes).to(equal(250))

    with context("of 5"):
        with before.all:
            self.batch = _Batch(self.stories, 5)

        with it("answers with the place of each edit in the change log"):
            expect(len(set(self.batch.places))).to(equal(5))

        with it("writes each changed step in the scenarios file and in its story test code"):
            expect(self.batch.written).to(equal((5, 5)))

        with it("keeps to the target its scenario writes"):
            expect(self.batch.missed_target()).to(equal(""))

    with context("of 20"):
        with before.all:
            self.batch = _Batch(self.stories, 20)

        with it("answers with the place of each edit in the change log"):
            expect(len(set(self.batch.places))).to(equal(20))

        with it("writes each changed step in the scenarios file and in its story test code"):
            expect(self.batch.written).to(equal((20, 20)))

        with it("keeps to the target its scenario writes"):
            expect(self.batch.missed_target()).to(equal(""))

    with context("of 50"):
        with before.all:
            self.batch = _Batch(self.stories, 50)

        with it("answers with the place of each edit in the change log"):
            expect(len(set(self.batch.places))).to(equal(50))

        with it("writes each changed step in the scenarios file and in its story test code"):
            expect(self.batch.written).to(equal((50, 50)))

        with it("keeps to the target its scenario writes"):
            expect(self.batch.missed_target()).to(equal(""))

with description("graph.synch, with edits waiting behind a file changed by hand, in a project with a story map the size of this repository's and its drawings off") as self:
    with before.all:
        self.stories = GeneratedStories()

    with after.all:
        self.stories.close()

    with context("a scenarios file of 250 nodes"):
        with before.all:
            # The first synch is the warm-up.
            for _ in range(2):
                self.waiting = self.stories.edit_waiting_behind_a_hand_edit(SCENARIOS_FILE, self.stories.step_edits(2))
                self.before = self.stories.text(SCENARIOS_FILE)
                self.seconds = self.stories.call("graph.synch").seconds
            self.after = self.stories.text(SCENARIOS_FILE)

        with it("writes the edit that waited, and keeps the line written by hand"):
            expect([self.waiting in self.before, self.waiting in self.after, self.stories.by_hand in self.after]).to(equal([False, True, True]))

        with it("keeps to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/an-edit-waiting-behind-a-scenarios-file-changed-by-hand-is-written-by-a-synch", self.seconds)).to(equal(""))

    with context("the story map"):
        with before.all:
            for _ in range(2):
                self.waiting = self.stories.edit_waiting_behind_a_hand_edit(_STORY_MAP, self.stories.story_edits(2))
                self.before = self.stories.text(_STORY_MAP)
                self.seconds = self.stories.call("graph.synch").seconds
            self.after = self.stories.text(_STORY_MAP)

        with it("writes the edit that waited, and keeps the line written by hand"):
            expect([self.waiting in self.before, self.waiting in self.after, self.stories.by_hand in self.after]).to(equal([False, True, True]))

        with it("keeps to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/an-edit-waiting-behind-the-story-map-changed-by-hand-is-written-by-a-synch", self.seconds)).to(equal(""))
