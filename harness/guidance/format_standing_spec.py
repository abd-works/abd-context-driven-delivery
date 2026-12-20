"""Specs for how far each format of a session has written the session graph's change log,
and for writing what waits there. The guidance panel's format chips show it: how many changes each format has not
written and what failed on its last write, and a press on that count writes the waiting changes (story Switch Format
On And Synch It; the person, 2026-12-18, of the Story UI's format badges: "aslo belongs on the panel")."""

import time
from types import SimpleNamespace

from expects import be_below, equal, expect
from mamba import before, context, description, it

from harness.graph.change_log import FidelityFormat, FormatState
from harness.guidance.fixtures.formats_session import FormatsSession
from space.session.practices.guidance_selection import GuidanceSelection

HAND_EDIT = ".context/story-map.md was changed by hand"


class _Graph:
    """The session's graph as far as a format's standing goes: each fidelity's format behind by a number of changes,
    with what failed on its last write, and a synch that writes them, counting each synch."""

    def __init__(self, behind: dict[str, int], failures: dict[str, str]) -> None:
        self.behind = dict(behind)
        self.failures = dict(failures)
        self.synched = 0

    def format_state(self, written: FidelityFormat, active: bool) -> FormatState:
        return FormatState(written.format, active, self.behind.get(written.format, 0), self.failures.get(written.format, ""))

    def synch(self, call) -> None:
        self.synched += 1
        self.behind = {format: 0 for format in self.behind}


class _Log:
    """The change log of a session whose graph is not made yet, read from its file: its last position, and each format's
    standing."""

    def __init__(self, last_position: int, behind: dict[str, int]) -> None:
        self.last_position = last_position
        self._behind = behind

    def state_of(self, written: FidelityFormat, active: bool) -> FormatState:
        return FormatState(written.format, active, self._behind.get(written.format, 0), "")


def _session(chosen: tuple[str, ...], graph: _Graph | None, log: _Log | None = None) -> FormatsSession:
    """A session covering the story map's fidelity, writing a drawing in draw.io and Miro and its markdown, with the
    formats chosen."""
    session_graph = SimpleNamespace(made=graph, changes=log or _Log(7, {}), graph=graph)
    return FormatsSession(chosen, offered={"discovery": ("drawio", "miro", "markdown")}, session_graph=session_graph)


def _format(session: FormatsSession, name: str):
    """The story map's format called name."""
    return session.formats[name][0]


with description("how far each format of a session has written") as self:
    with context("with the drawing switched on and 2 changes behind"):
        with before.each:
            self.session = _session(("diagram", "markdown"), _Graph({"drawio": 2, "miro": 2}, {}))

        with it("should say the diagram is 2 changes behind"):
            expect(_format(self.session, "diagram").behind).to(equal(2))

        with it("should say nothing failed"):
            expect(_format(self.session, "diagram").failure).to(equal(""))

    with context("with the markdown switched on and its last write failed on a hand edit"):
        with before.each:
            self.session = _session(("markdown",), _Graph({"markdown": 1}, {"markdown": HAND_EDIT}))

        with it("should say the markdown is 1 change behind"):
            expect(_format(self.session, "markdown").behind).to(equal(1))

        with it("should say what failed"):
            expect(_format(self.session, "markdown").failure).to(equal(HAND_EDIT))

    with context("with the drawing switched off and 3 changes behind"):
        with before.each:
            self.session = _session(("markdown",), _Graph({"drawio": 3, "miro": 3}, {}))

        with it("should say the diagram is 3 changes behind while it is off"):
            expect(("diagram" in self.session.formats.enabled, _format(self.session, "diagram").behind)).to(equal((False, 3)))

    with context("with the drawio 2 changes behind and the Miro board 1"):
        with it("should say the diagram is as far behind as the format furthest behind"):
            expect(_format(_session(("diagram",), _Graph({"drawio": 2, "miro": 1}, {})), "diagram").behind).to(equal(2))

    with context("of a session whose graph is not made yet"):
        with it("should read how far each format has written from the change log, never making the graph"):
            session = _session(("markdown",), None, _Log(4, {"markdown": 4}))
            expect(_format(session, "markdown").behind).to(equal(4))

    with context("asked where the change log stands"):
        with it("should answer the log's last position"):
            expect(GuidanceSelection(_session(("markdown",), None, _Log(9, {}))).changes_at).to(equal(9))

    with context("with the drawing switched off and its changes written from its chip"):
        with before.each:
            self.graph = _Graph({"drawio": 3, "miro": 3}, {})
            self.session = _session(("markdown",), self.graph)
            self.session.formats.synch("diagram", call=None)

        with it("should switch the diagram on"):
            expect("diagram" in self.session.formats.enabled).to(equal(True))

        with it("should write the waiting changes once"):
            expect(self.graph.synched).to(equal(1))

        with it("should say the diagram is caught up"):
            expect(_format(self.session, "diagram").behind).to(equal(0))

    with context("with the markdown switched on, its changes waiting, and written from its chip"):
        with before.each:
            self.graph = _Graph({"markdown": 1}, {})
            self.session = _session(("markdown",), self.graph)
            self.version = self.session.guidance_version.number
            self.session.formats.synch("markdown", call=None)

        with it("should leave the markdown on"):
            expect("markdown" in self.session.formats.enabled).to(equal(True))

        with it("should raise the version, so every page hears the formats caught up"):
            expect(self.session.guidance_version.number).to(equal(self.version + 1))

    with context("that a page waits on, having drawn the change log at a position it has moved past"):
        with it("should answer at once"):
            version = _session(("markdown",), None, _Log(9, {})).guidance_version
            started = time.monotonic()
            version.wait_past(version.number, changes_at=8)
            expect(time.monotonic() - started).to(be_below(0.5))
