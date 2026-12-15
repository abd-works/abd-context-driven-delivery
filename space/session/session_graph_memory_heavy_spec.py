"""What a cdd server and a session graph's kept worker hold in memory on this repository's graph, against budgets set
from what the graph needs (card e7b35642083b): a copy of this repository's files at HEAD, two sessions working on it,
as two sessions whose worktrees are gone both work on the main checkout, the first session's graph read whole in its
kept worker, the second's restored from the first's saved graph, then let go of as the idle sweep lets it go.

Measured on 2026-12-13 on that copy (101,887 nodes): one graph restored from its saved file held 880 to 960 MB in a
process, read whole in one process 1,680 MB, its read caches holding each file's text several times over; the live
server's kept workers held 1,550 to 1,900 MB each. A graph let go of stayed in the server whole, 1,759 MB with two
graphs restored and one let go of against 1,023 MB once the heap was settled whole, since a graph is frozen out of the
collector's reach (*SettledHeap*). The budgets below are those with a margin for a loaded machine."""

import json
import shutil
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.agent_tools.worker_process import WORKER_PROCESSES
from harness.graph.memory_spec_support import ProcessMemory, copy_of_repository, interpreter_of
from space.session import Sessions
from space.session.session_graph import IDLE_GRAPH_SECONDS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_SESSIONS = ("first", "second")
# Fewer nodes than this repository's graph holds by far: a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000
# The server holding one session's graph, taken from its worker's whole read: 880 to 960 MB restored.
_SERVER_BUDGET_MB = 1_400
# The kept worker holding the graph it read whole: 1,680 MB read in one process, 1,550 to 1,900 MB in the live server.
_WORKER_BUDGET_MB = 2_200
# Less than a second graph of the same folder takes in the server while it is held: about 350 MB.
_SECOND_GRAPH_AT_LEAST_MB = 100
# The share of the objects a graph let go of held that may stay held: the session's own objects made while it opened,
# about 1% (card 7c0f6f8571de).
_LET_GO_OBJECTS_KEPT_SHARE = 0.05
# The private bytes a graph let go of may leave in the server. Its objects are freed, but the interpreter keeps each
# arena a few of the session's own objects still hold, made between the graph's: on 2026-12-14 about 3.7 MB of objects
# stayed and kept 108 arenas of 1 MB, 117 MB of unused pools, 103 to 119 MB of private bytes whether or not the heap
# was settled whole after (card 7c0f6f8571de).
_LET_GO_ARENAS_BUDGET_MB = 150


class _SessionsOfTheRepository:
    """A copy of this repository at HEAD with two sessions working on its whole folder: the first's graph read whole in
    its kept worker, the second's restored from the graph the first saved, then let go of as the idle sweep lets it go."""

    def __init__(self) -> None:
        self.project = ThrowawayProject()
        root = self.project.root
        copy_of_repository(root)
        (root / ".git").mkdir(exist_ok=True)
        self.sessions = Sessions.of_project(root)
        for name in _SESSIONS:
            folder = root / ".sessions" / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "session.json").write_text(json.dumps({"name": name}), encoding="utf-8")
        self.server = ProcessMemory()
        self._read_first(root)
        self._restored_and_let_go_second(root)

    def _read_first(self, root: Path) -> None:
        self.sessions.switch(_SESSIONS[0], root, create=True)
        first = self.sessions.current()
        graph = first.session_graph.graph
        graph.reads.current(True)
        self.nodes = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        self.with_one_mb = self.server.kept()
        self.with_one_objects = self.server.objects_kept()
        self.worker_mb = ProcessMemory(interpreter_of(graph.build._worker._process.pid)).private()
        graph.save_json()
        self.saved = first.session_graph.saved_file

    def _restored_and_let_go_second(self, root: Path) -> None:
        self.sessions.switch(_SESSIONS[1], root, create=True)
        second = self.sessions.current()
        second.session_graph.saved_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.saved, second.session_graph.saved_file)
        second.session_graph.graph
        self.with_two_mb = self.server.kept()
        with_two_objects = self.server.objects_kept()
        second.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
        self.let_go_kept_mb = self.server.kept() - self.with_one_mb
        self.let_go_objects_kept_share = (self.server.objects_kept() - self.with_one_objects) / (with_two_objects - self.with_one_objects)

    def leave(self) -> None:
        WORKER_PROCESSES.stop_every()
        OPEN_PROJECTS.close_all()


with description("a cdd server's memory on this repository's graph") as self:
    with before.all:
        self.run = _SessionsOfTheRepository()

    with after.all:
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()
        else:
            OPEN_PROJECTS.close_all()

    with it("should hold the repository's whole graph"):
        expect(self.run.nodes).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should hold one session's graph in the server within 1,400 MB"):
        expect(self.run.with_one_mb).to(be_below(_SERVER_BUDGET_MB))

    with it("should hold the graph in its kept worker within 2,200 MB"):
        expect(self.run.worker_mb).to(be_below(_WORKER_BUDGET_MB))

    with it("should hold a second session's graph of the same folder while it is asked for"):
        expect(self.run.with_two_mb - self.run.with_one_mb).to(be_above(_SECOND_GRAPH_AT_LEAST_MB))

    with it("should free the second session's graph once the idle sweep lets it go, keeping under 5% of the objects it held"):
        expect(self.run.let_go_objects_kept_share).to(be_below(_LET_GO_OBJECTS_KEPT_SHARE))

    with it("should give back the second session's graph once the idle sweep lets it go, but the arenas its session keeps, under 150 MB"):
        expect(self.run.let_go_kept_mb).to(be_below(_LET_GO_ARENAS_BUDGET_MB))
