"""A cdd server that restarts holds its knowledge graph from the JSON file it saved (``Graph.load_json``) and reads
again only the files whose content changed since, once a node of them is opened, running no rule on them, which a
validate runs: each example opens a copy of the example working copy by names with every file opened and its rules
run, saves it (``saved_by_names``), then opens a new graph on the same folder for a chat's call, as a restarted server
does."""

import json
import threading
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import WaitedLock
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep
from harness.graph.spec_support import graph_state, opened_whole, saved_by_names, state_differences
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.git.folder_deletion import FolderDeletion
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
# A call the cdd server answers for a chat, whose builds run in this process.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))
# A file Clean Engineering and DDD read, which the examples change while the server is down.
_CHANGED = "src/customer/customer.ts"


class _RestartedServer:
    """The graph a cdd server holds for one folder, made new as a restarted server makes it, opened the one way, by
    names, which records each build step it runs: the step, and the files its scope named, none for the whole working
    copy. With overlays, the session's own overlays are laid on it before it opens."""

    def __init__(self, folder: Path, overlays: list[str] | None = None, waits_reported: float | None = None) -> None:
        self.graph = Graph()
        if waits_reported is not None:
            self.graph.reads.changing = WaitedLock(report_seconds=waits_reported)
        self.steps: list[tuple[BuildStep, list[str] | None]] = []
        # The practices each build read from nothing of them, as a whole read and a views-first read start; none for a
        # build from what the graph holds.
        self.read_from_nothing: list[list[str] | None] = []
        run = self.graph.build.run

        def recorded(task, state=None) -> None:
            named = self.graph.scope.named
            self.steps.append((task.step, None if named is None else sorted(path.relative_to(folder.resolve()).as_posix() for path in named)))
            self.read_from_nothing.append(None if state is None else sorted(state.practices))
            run(task, state)

        self.graph.build.run = recorded
        if overlays is not None:
            self.graph.overlays = overlays
        self.folder = folder
        self.rebuilt = self.graph.load_json(folder, _FROM_A_CHAT) if waits_reported is None else None

    def made_current_while_another_call_waits(self) -> list[str]:
        """Make the graph current for a chat's call, and answer what a second call, made while the first reads, hears
        while it waits for that read before it is made current too."""
        heard: list[str] = []
        first_reading = threading.Event()

        def first() -> None:
            call = ToolCall(request=ToolRequest(tool="ux.render_story_canvas", answers_a_chat=True), reporter=lambda _message: first_reading.set())
            with CALLS_BEING_ANSWERED.answering(call):
                self.rebuilt = self.graph.load_json(self.folder, call)

        reading = threading.Thread(target=first)
        reading.start()
        first_reading.wait(60)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True), reporter=heard.append)):
            self.graph.load_json(self.folder, _FROM_A_CHAT)
        reading.join()
        return heard


def _working_copy() -> Path:
    folder = Path(SPEC_FOLDERS.made(prefix="restart-")) / "input"
    copy_tree(_SAMPLE, folder)
    return folder


def _saved_file(folder: Path) -> Path:
    return folder / ".context" / "graph.json"


def _change(folder: Path) -> None:
    path = folder / _CHANGED
    path.write_text(path.read_text(encoding="utf-8") + "\nexport const restartedAt = 1;\n", encoding="utf-8")


with description("a cdd server restarted on a folder whose knowledge graph it saved"):
    with before.all:
        self.folder = _working_copy()
        self.first = saved_by_names(self.folder)
        self.saved = _saved_file(self.folder).read_bytes()

    with after.all:
        FolderDeletion(self.folder.parent).delete_unheld()

    with context("on a working copy unchanged since"):
        with before.all:
            _saved_file(self.folder).write_bytes(self.saved)
            self.restarted = _RestartedServer(self.folder)

        with it("should answer from the file without reading the working copy"):
            expect(self.restarted.steps).to(equal([]))

        with it("should hold what the server held before it restarted"):
            expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first))).to(equal({}))

    with context("repinned onto other code"):
        with before.all:
            document = json.loads(self.saved)
            document["manifest"]["graph"]["code"] = "the code before a repin"
            _saved_file(self.folder).write_text(json.dumps(document), encoding="utf-8")
            self.restarted = _RestartedServer(self.folder)

        with it("should answer from the file as saved, with its rule results, reading no file and running no rule"):
            expect(self.restarted.steps).to(equal([]))

        with it("should hold what the server held before it restarted"):
            expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first))).to(equal({}))

    with context("with a file changed while the server was down"):
        with before.all:
            _saved_file(self.folder).write_bytes(self.saved)
            _change(self.folder)
            self.restarted = _RestartedServer(self.folder)
            # What the restart itself read, before any node of the changed file was opened.
            self.read_at_restart = list(self.restarted.steps)
            # A node of the changed file opened, as a view opening it does.
            self.restarted.graph.reads.open_files([self.folder / _CHANGED])
            # The working copy as it is now with every file opened and its rules run, made in a copy of it, so its
            # save leaves the server's file be.
            self.copy = Path(SPEC_FOLDERS.made(prefix="restart-fresh-")) / "input"
            copy_tree(self.folder, self.copy)
            _saved_file(self.copy).unlink()
            self.fresh = saved_by_names(self.copy)

        with after.all:
            (self.folder / _CHANGED).write_bytes((_SAMPLE / _CHANGED).read_bytes())
            FolderDeletion(self.copy.parent).delete_unheld()

        with it("should read nothing as it restarts, then refresh only that file once a node of it is opened"):
            expect((self.read_at_restart, self.restarted.steps)).to(equal(([], [(BuildStep.REFRESH, [_CHANGED])])))

        with it("should save the graph again once its put-off save is made, so the next restart reads nothing"):
            UNSAVED_GRAPHS.save_all()
            expect(_RestartedServer(self.folder).steps).to(equal([]))

        with context("once a validate reads that file again with the rules"):
            with before.all:
                self.restarted.graph.refresh([str(self.folder / _CHANGED)])

            with after.all:
                # The refresh put off its save, made before the next server reads the file; made now, it is not written
                # over what the next example writes there.
                UNSAVED_GRAPHS.save_all()

            with it("should hold what the working copy as it is now holds, every file opened"):
                expect(state_differences(graph_state(self.restarted.graph), graph_state(self.fresh))).to(equal({}))

    with context("whose saved file will not parse"):
        with before.all:
            _saved_file(self.folder).write_text("{ the graph, cut off", encoding="utf-8")
            self.restarted = _RestartedServer(self.folder)

        with it("should refuse the file, naming it"):
            expect(self.restarted.rebuilt.reason).to(contain(f"the saved graph {_saved_file(self.folder).resolve()} cannot be read"))

        with it("should open the working copy by names instead"):
            expect([step for step, _named in self.restarted.steps]).to(equal([BuildStep.NAMES]))

        with context("once every file is opened and its rules run, as views and a validate open them"):
            with before.all:
                opened_whole(self.restarted.graph, self.folder, rules=True)

            with it("should hold what the server held before"):
                expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first))).to(equal({}))


# Card c68d1011c2f3: a session laid its pattern overlays on the graph it opened from a graph saved with none, and the
# next save kept the manifest of the read with none, so each restart read the repository again for minutes, while a
# call waiting for that read heard nothing and Claude Code gave up on it.
with description("a cdd server restarted on a folder whose session lays pattern overlays on the graph it saved with none"):
    with before.all:
        self.folder = _working_copy()
        saved_by_names(self.folder, rules=False)
        self.overlaid = _RestartedServer(self.folder, ["cdd_architecture"], waits_reported=0.05)
        self.heard = self.overlaid.made_current_while_another_call_waits()
        # The save a server makes of the graph it opened, put off until the file is read or the server ends.
        UNSAVED_GRAPHS.save_all()
        self.again = _RestartedServer(self.folder, ["cdd_architecture"])

    with after.all:
        FolderDeletion(self.folder.parent).delete_unheld()

    # The saved graph cannot be used, so the working copy is opened by names once, with every practice.
    with it("should open the working copy by names once, with the session's overlays"):
        expect([step for step, _named in self.overlaid.steps if step is BuildStep.NAMES]).to(equal([BuildStep.NAMES]))

    with it("should tell a call waiting for that read which call reads and what it is doing"):
        expect([message for message in self.heard if message.startswith("Waiting for ux.render_story_canvas to finish with the graph: ")]).not_to(equal([]))

    with it("should save the overlays with a manifest made with them, once its put-off save is made"):
        saved = json.loads(_saved_file(self.folder).read_text(encoding="utf-8"))
        expect([Path(path).name for path in saved["manifest"]["graph"]["overlays"]]).to(equal(["cdd_architecture"]))

    with it("should answer the next restart from the file without reading the working copy"):
        expect(self.again.steps).to(equal([]))
