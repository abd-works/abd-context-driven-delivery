"""BDD spec: the warm read a session's graph begins as a chat opens the session makes the graph current and nothing more,
so a call that waits for it waits for the graph it reads alone (card bdf717056bba, E): every name of the code listed and
every practice's tree placed, 4.3 s on this repository, are worked out by the first call that asks for them."""

import threading
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, description, it

from space.session.session_graph import SessionGraph


class _RecordingGraph:
    """A session's graph that records what a warm read asks of it."""

    def __init__(self, asked: list[str]) -> None:
        self.reads = SimpleNamespace(list_every_name=lambda: asked.append("list_every_name"))
        self.practices = SimpleNamespace(place_trees=lambda *of: asked.append("place_trees"))


class _Warmed(SessionGraph):
    """A session graph whose graph is made current by recording it, its graph a recording one."""

    def __init__(self, asked: list[str]) -> None:
        super().__init__(SimpleNamespace(name="main"), SimpleNamespace(lock=threading.Lock()))
        self._asked = asked
        self._recording = _RecordingGraph(asked)

    @property
    def graph(self):
        return self._recording

    @property
    def made(self):
        return self._recording

    def _warmed_here(self, call) -> None:
        self._asked.append("made current")

    def _counts_kept_current(self) -> None:
        self._asked.append("counts kept current")


with description("the warm read of a session's graph") as self:

    with before.all:
        self.asked = []
        self.warmed = _Warmed(self.asked)
        self.warmed._was_current = True
        self.warmed._warmed(None)

    with it("should make the graph current, then keep the counts current, and ask nothing more"):
        expect(self.asked).to(equal(["made current", "counts kept current"]))
