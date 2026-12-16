"""What a cdd server holds in memory on this repository's graph, against budgets set
from what the graph needs (card e7b35642083b): a copy of this repository's files at HEAD, two sessions working on its
whole folder, as two sessions whose worktrees are gone both work on the main checkout. The checkout has one graph and a
session is a filter of it (CDR 0007 of harness/graph; the person, 2026-12-16: "A session with named folders / files is
now a filter on the repo graph; we don't create session specific graphs anymore"): the first session's graph is opened
with every file in the server and saved in the checkout's one file (``Graph.saved_in``), the second session holds that
same graph, adding only its own objects and its filter, and once no session asks for it the idle sweep lets it go; the
next ask restores it from its saved file, and the sweep lets that go too.

Measured on 2026-12-13 on that copy (101,887 nodes): one graph restored from its saved file held 880 to 960 MB in a
process, read whole in one process 1,680 MB, its read caches holding each file's text several times over; the live
server's kept workers held 1,550 to 1,900 MB each. A graph let go of stayed in the server whole, 1,759 MB with two
graphs restored and one let go of against 1,023 MB once the heap was settled whole, since a graph is frozen out of the
collector's reach (*SettledHeap*). The budgets below are those with a margin for a loaded machine.

On 2026-12-16 at 29a502967 (card e615bc11c19a) one session's graph read whole held 2,119 MB, over its budget: that is the
first read's memory, on the Backlog as "Hold a freshly read node as a restore holds it", and its budget stays. The second
session then still made a graph of its own, restored from the checkout's saved file (57.6 MB more), which the two
examples about the second session hold against until sessions of one checkout share its one graph in memory."""

import json
import time
from pathlib import Path

from expects import be, be_above, be_below, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.agent_tools.worker_process import WORKER_PROCESSES
from harness.graph.memory_spec_support import ProcessMemory, copy_of_repository
from harness.graph.spec_support import opened_whole
from space.session import Sessions
from space.session.session_graph import IDLE_GRAPH_SECONDS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_SESSIONS = ("first", "second")
# Fewer nodes than this repository's graph holds by far: a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000
# The server holding one session's graph, taken from its worker's whole read: 880 to 960 MB restored.
_SERVER_BUDGET_MB = 1_400
# What a second session of the same folder may add, holding the checkout's one graph: its own objects and its filter.
# Measured on 2026-12-16 on a small project (card e615bc11c19a): a session with its practices and filter made, and no
# graph of its own, added 0.0 MB and 1,248 objects; a graph of its own restored from the saved file of this repository
# added 57.6 MB at 29a502967.
_SECOND_SESSION_BUDGET_MB = 20
# The share of the objects a graph let go of held that may stay held, counted from the sessions as they stood before it
# was restored, so the sessions' own objects are not counted as the graph's (card 7c0f6f8571de).
_LET_GO_OBJECTS_KEPT_SHARE = 0.05
# The private bytes a graph let go of may leave in the server. Its objects are freed, but the interpreter keeps each
# arena a few objects still hold, made between the graph's: on 2026-12-14 about 3.7 MB of objects stayed and kept 108
# arenas of 1 MB, 117 MB of unused pools, 103 to 119 MB of private bytes whether or not the heap was settled whole after
# (card 7c0f6f8571de).
_LET_GO_ARENAS_BUDGET_MB = 150


class _SessionsOfTheRepository:
    """A copy of this repository at HEAD with two sessions working on its whole folder: the first's graph opened in the
    server with every file opened and saved in the checkout's one file (``Graph.saved_in``), the second session asking
    for the graph of the same folder, then the graph let go of as the idle sweep lets it go, no session asking for it,
    restored from its saved file when asked for again, and let go of again."""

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
        self._second_asking(root)
        self._restored_and_let_go()

    def _read_first(self, root: Path) -> None:
        self.sessions.switch(_SESSIONS[0], root, create=True)
        self.first = self.sessions.current()
        graph = opened_whole(self.first.session_graph.graph, root)
        self.nodes = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        self.with_one_mb = self.server.kept()
        graph.save_json()
        # What the server keeps once the graph is saved: the save's own buffers leave arenas behind that a second
        # session's objects are not, so the second session is counted from here (card 40207a047912).
        self.saved_mb = self.server.kept()

    def _second_asking(self, root: Path) -> None:
        self.sessions.switch(_SESSIONS[1], root, create=True)
        self.second = self.sessions.current()
        # Both sessions work on the whole checkout, so the second holds the checkout's one graph.
        self.is_one_graph = self.second.session_graph.graph is self.first.session_graph.graph
        self.with_two_mb = self.server.kept()

    def _restored_and_let_go(self) -> None:
        """Let the graph go, restore it from its saved file for the second session, and let it go again, counting what
        stays from the sessions as they stood with no graph held."""
        self._idle_swept()
        held_by_none_mb, held_by_none_objects = self.server.kept(), self.server.objects_kept()
        self.second.session_graph.graph
        restored_objects = self.server.objects_kept()
        self._idle_swept()
        self.let_go_kept_mb = self.server.kept() - held_by_none_mb
        self.let_go_objects_kept_share = (self.server.objects_kept() - held_by_none_objects) / (restored_objects - held_by_none_objects)

    def _idle_swept(self) -> None:
        """The idle sweep run on every session of the checkout once none has asked for the graph in a while."""
        later = time.monotonic() + IDLE_GRAPH_SECONDS + 1
        for session in (self.first, self.second):
            session.session_graph.let_go_when_idle(later)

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

    with it("should hold the checkout's one graph for a second session of the same folder"):
        expect(self.run.is_one_graph).to(be(True))

    with it("should add under 20 MB for a second session of the same folder, its filter and its own objects alone"):
        expect(self.run.with_two_mb - self.run.saved_mb).to(be_below(_SECOND_SESSION_BUDGET_MB))

    with it("should free the checkout's one graph restored from its saved file once the idle sweep lets it go, no session asking for it, keeping under 5% of the objects it held"):
        expect(self.run.let_go_objects_kept_share).to(be_below(_LET_GO_OBJECTS_KEPT_SHARE))

    with it("should give back the checkout's one graph restored from its saved file once the idle sweep lets it go, but the arenas a few objects keep, under 150 MB"):
        expect(self.run.let_go_kept_mb).to(be_below(_LET_GO_ARENAS_BUDGET_MB))
