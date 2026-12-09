"""A cdd server that restarts holds its knowledge graph from the JSON file it saved (``Graph.load_json``) and reads
again only the files whose content changed since, instead of the whole working copy, running no rule on them, which a
validate runs: each example reads a copy of the example working copy for real, through a worker process as for a chat's
call, saves it, then opens a new graph on the same folder, as a restarted server does."""

import json
import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep
from harness.graph.spec_support import graph_state, state_differences
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
# A call the cdd server answers for a chat, whose builds run in a worker process.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))
# A file Clean Engineering and DDD read, which the examples change while the server is down.
_CHANGED = "src/customer/customer.ts"


class _RestartedServer:
    """The graph a cdd server holds for one folder, made new as a restarted server makes it, which records each build
    step it runs: the step, and the files its scope named, none for the whole working copy."""

    def __init__(self, folder: Path) -> None:
        self.graph = Graph()
        self.steps: list[tuple[BuildStep, list[str] | None]] = []
        run = self.graph.build.run

        def recorded(task, state=None) -> None:
            named = self.graph.scope.named
            self.steps.append((task.step, None if named is None else sorted(path.relative_to(folder.resolve()).as_posix() for path in named)))
            run(task, state)

        self.graph.build.run = recorded
        self.rebuilt = self.graph.load_json(folder, _FROM_A_CHAT)


def _working_copy() -> Path:
    folder = Path(tempfile.mkdtemp(prefix="cdd-restart-")) / "input"
    shutil.copytree(_SAMPLE, folder)
    return folder


def _saved_file(folder: Path) -> Path:
    return folder / ".context" / "graph.json"


def _change(folder: Path) -> None:
    path = folder / _CHANGED
    path.write_text(path.read_text(encoding="utf-8") + "\nexport const restartedAt = 1;\n", encoding="utf-8")


with description("a cdd server restarted on a folder whose knowledge graph it saved"):
    with before.all:
        self.folder = _working_copy()
        self.first = _RestartedServer(self.folder)
        self.saved = _saved_file(self.folder).read_bytes()

    with after.all:
        shutil.rmtree(self.folder.parent, ignore_errors=True)

    with it("should read the whole working copy the first time, with no graph saved yet"):
        expect(self.first.steps).to(equal([(BuildStep.READ, None)]))

    with context("on a working copy unchanged since"):
        with before.all:
            _saved_file(self.folder).write_bytes(self.saved)
            self.restarted = _RestartedServer(self.folder)

        with it("should answer from the file without reading the working copy"):
            expect(self.restarted.steps).to(equal([]))

        with it("should hold what the server held before it restarted"):
            expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first.graph))).to(equal({}))

    with context("repinned onto other code"):
        with before.all:
            document = json.loads(self.saved)
            document["manifest"]["graph"]["code"] = "the code before a repin"
            _saved_file(self.folder).write_text(json.dumps(document), encoding="utf-8")
            self.restarted = _RestartedServer(self.folder)

        with it("should answer from the file as saved, with its rule results, reading no file and running no rule"):
            expect(self.restarted.steps).to(equal([]))

        with it("should hold what the server held before it restarted"):
            expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first.graph))).to(equal({}))

    with context("with a file changed while the server was down"):
        with before.all:
            _saved_file(self.folder).write_bytes(self.saved)
            _change(self.folder)
            self.restarted = _RestartedServer(self.folder)
            # A whole read of the working copy as it is now, made in a copy of it, so its save leaves the server's file be.
            self.copy = Path(tempfile.mkdtemp(prefix="cdd-restart-fresh-")) / "input"
            shutil.copytree(self.folder, self.copy)
            _saved_file(self.copy).unlink()
            self.fresh = Graph()
            self.fresh.load_working_copy(str(self.copy), {key: "." for key in self.fresh.practices.held}, force=True)

        with after.all:
            (self.folder / _CHANGED).write_bytes((_SAMPLE / _CHANGED).read_bytes())
            shutil.rmtree(self.copy.parent, ignore_errors=True)

        with it("should read again only that file"):
            expect(self.restarted.steps).to(equal([(BuildStep.REFRESH, [_CHANGED])]))

        with it("should save the graph again, so the next restart reads nothing"):
            expect(_RestartedServer(self.folder).steps).to(equal([]))

        with context("once a validate reads that file again with the rules"):
            with before.all:
                self.restarted.graph.refresh([str(self.folder / _CHANGED)])

            with after.all:
                # The refresh put off its save, made before the next server reads the file; made now, it is not written
                # over what the next example writes there.
                UNSAVED_GRAPHS.save_all()

            with it("should hold what a whole read of the working copy as it is now holds"):
                expect(state_differences(graph_state(self.restarted.graph), graph_state(self.fresh))).to(equal({}))

    with context("whose saved file will not parse"):
        with before.all:
            _saved_file(self.folder).write_text("{ the graph, cut off", encoding="utf-8")
            self.restarted = _RestartedServer(self.folder)

        with it("should refuse the file, naming it"):
            expect(self.restarted.rebuilt.reason).to(contain(f"the saved graph {_saved_file(self.folder).resolve()} cannot be read"))

        with it("should read the whole working copy instead"):
            expect(self.restarted.steps).to(equal([(BuildStep.READ, None)]))

        with it("should hold what the server held before"):
            expect(state_differences(graph_state(self.restarted.graph), graph_state(self.first.graph))).to(equal({}))
