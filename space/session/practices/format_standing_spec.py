"""Specs for how far each format group of a session's guidance selection has written the session graph's change log,
and for writing what waits there. The guidance panel's format chips show it: how many changes each group has not
written and what failed on its last write, and a press on that count writes the waiting changes (story Switch Format
On And Synch It; the person, 2026-12-18, of the Story UI's format badges: "aslo belongs on the panel")."""

import time
from types import SimpleNamespace

from expects import be_below, equal, expect
from mamba import before, context, description, it

from harness.graph.change_log import FidelityFormat, FormatState
from space.session.practices.guidance_selection import GuidanceSelection

HAND_EDIT = ".context/story-map.md was changed by hand"


class _Fidelity:
    """The story map's fidelity, writing a drawing in draw.io and Miro and its markdown, with formats chosen."""

    def __init__(self, chosen: tuple[str, ...]) -> None:
        self.name = "story_map"
        self.stage = "discovery"
        self.practice_guidance = SimpleNamespace(key="stories")
        self.session_output = SimpleNamespace(
            offered_formats=["drawio", "miro", "markdown"], chosen_formats=list(chosen),
            formats=SimpleNamespace(
                is_chosen_from=lambda group: all(name in self.session_output.chosen_formats for name in group),
                wanted_from=lambda group: list(group),
                choose_from=lambda group, is_chosen: self._choose(group, is_chosen),
            ),
            is_compared=False, follow_in_log=lambda chosen, left_out: None,
        )

    def _choose(self, group: list[str], is_chosen: bool) -> None:
        kept = [name for name in self.session_output.chosen_formats if name not in group]
        self.session_output.chosen_formats = kept + (list(group) if is_chosen else [])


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


class _Fields:
    """The guidance selection's part of session.json, and what each practice keeps for its fidelities."""

    def __init__(self) -> None:
        self.guidance = SimpleNamespace(version=0, chips={}, master_format="", stages=None)
        self._fidelities: dict[tuple[str, str], SimpleNamespace] = {}

    def practice(self, practice: str):
        return SimpleNamespace(fidelity=lambda name: self._fidelities.setdefault((practice, name), SimpleNamespace(formats=None, drawn_from="")))


class _Record:
    def __init__(self) -> None:
        self.fields = _Fields()

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


class _Covering(GuidanceSelection):
    """A guidance selection covering the story map's fidelity alone."""

    fidelity: _Fidelity

    @property
    def covered(self):
        return [self.fidelity]


def _selection(chosen: tuple[str, ...], graph: _Graph | None, log: _Log | None = None) -> _Covering:
    session_graph = SimpleNamespace(made=graph, changes=log or _Log(7, {}), graph=graph)
    selection = _Covering(SimpleNamespace(record=_Record(), session_graph=session_graph))
    selection.fidelity = _Fidelity(chosen)
    return selection


def _group(selection: GuidanceSelection, label: str):
    return next(group for group in selection.formats if group.label == label)


with description("how far each format group of a guidance selection has written") as self:
    with context("with the drawing switched on and 2 changes behind"):
        with before.each:
            self.selection = _selection(("drawio", "miro", "markdown"), _Graph({"drawio": 2, "miro": 2}, {}))

        with it("should say the diagram is 2 changes behind"):
            expect(_group(self.selection, "diagram").behind).to(equal(2))

        with it("should say nothing failed"):
            expect(_group(self.selection, "diagram").failure).to(equal(""))

    with context("with the markdown switched on and its last write failed on a hand edit"):
        with before.each:
            self.selection = _selection(("markdown",), _Graph({"markdown": 1}, {"markdown": HAND_EDIT}))

        with it("should say the markdown is 1 change behind"):
            expect(_group(self.selection, "markdown").behind).to(equal(1))

        with it("should say what failed"):
            expect(_group(self.selection, "markdown").failure).to(equal(HAND_EDIT))

    with context("with the drawing switched off and 3 changes behind"):
        with before.each:
            self.selection = _selection(("markdown",), _Graph({"drawio": 3, "miro": 3}, {}))

        with it("should say the diagram is 3 changes behind while it is off"):
            group = _group(self.selection, "diagram")
            expect((group.is_chosen, group.behind)).to(equal((False, 3)))

    with context("with the drawio 2 changes behind and the Miro board 1"):
        with it("should say the diagram is as far behind as the format furthest behind"):
            expect(_group(_selection(("drawio", "miro"), _Graph({"drawio": 2, "miro": 1}, {})), "diagram").behind).to(equal(2))

    with context("of a session whose graph is not made yet"):
        with it("should read how far each format has written from the change log, never making the graph"):
            selection = _selection(("markdown",), None, _Log(4, {"markdown": 4}))
            expect(_group(selection, "markdown").behind).to(equal(4))

    with context("asked where the change log stands"):
        with it("should answer the log's last position"):
            expect(_selection(("markdown",), None, _Log(9, {})).changes_at).to(equal(9))

    with context("with the drawing switched off and its changes written from its chip"):
        with before.each:
            self.graph = _Graph({"drawio": 3, "miro": 3}, {})
            self.selection = _selection(("markdown",), self.graph)
            self.selection.synch("diagram", call=None)

        with it("should switch the diagram on"):
            expect(_group(self.selection, "diagram").is_chosen).to(equal(True))

        with it("should write the waiting changes once"):
            expect(self.graph.synched).to(equal(1))

        with it("should say the diagram is caught up"):
            expect(_group(self.selection, "diagram").behind).to(equal(0))

    with context("with the markdown switched on, its changes waiting, and written from its chip"):
        with before.each:
            self.graph = _Graph({"markdown": 1}, {})
            self.selection = _selection(("markdown",), self.graph)
            self.version = self.selection.version
            self.selection.synch("markdown", call=None)

        with it("should leave the markdown on"):
            expect(_group(self.selection, "markdown").is_chosen).to(equal(True))

        with it("should raise the version, so every page hears the formats caught up"):
            expect(self.selection.version).to(equal(self.version + 1))

    with context("that a page waits on, having drawn the change log at a position it has moved past"):
        with it("should answer at once"):
            selection = _selection(("markdown",), None, _Log(9, {}))
            started = time.monotonic()
            selection.wait_past(selection.version, changes_at=8)
            expect(time.monotonic() - started).to(be_below(0.5))
