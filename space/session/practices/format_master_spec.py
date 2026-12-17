"""Specs for the master format of a session's guidance selection: of the format groups chosen, the one the others
follow. Each format button of the guidance panel is one three-way toggle, Off, On and Master (the person, 2026-12-16:
"given the requirement to have a master format at any one time the format buttons need a three way toggle eg off on
and master right?"): exactly one chosen format is the master at a time, and a format set off is never the master."""

from types import SimpleNamespace

from expects import equal, expect, raise_error
from mamba import before, context, description, it

from space.session.practices.guidance_selection import GuidanceSelection, UnknownSelectionName

# The format groups a session's fidelities offer, in the order a page shows them: diagrams, prose, code.
OFFERED = ["diagram", "markdown", "code"]


class _Fidelity:
    """One fidelity writing a drawing, prose and code, as a session's practice keeps it: the formats it offers and the
    ones chosen for it, each group's formats followed as a chip is pressed, and whether format alignment compares its
    formats, which it does unless told."""

    def __init__(self, stage: str = "discovery", practice: str = "stories", offered: tuple[str, ...] = ("drawio", "markdown", "python")) -> None:
        self.name = "story_map"
        self.stage = stage
        self.practice_guidance = SimpleNamespace(key=practice)
        self.session_output = SimpleNamespace(
            offered_formats=list(offered), chosen_formats=list(offered),
            formats=SimpleNamespace(wanted_from=lambda in_group: list(in_group)), is_compared=True, follow_in_log=lambda chosen, left_out: None,
        )


class _Fields:
    """The guidance selection's part of session.json, and what each practice keeps for its fidelities."""

    def __init__(self, chips: dict[str, bool]) -> None:
        self.guidance = SimpleNamespace(version=0, chips=dict(chips), master_format="")
        self._fidelities: dict[tuple[str, str], SimpleNamespace] = {}

    def practice(self, practice: str):
        return SimpleNamespace(fidelity=lambda name: self._fidelities.setdefault((practice, name), SimpleNamespace(formats=None, drawn_from="")))


class _Record:
    """A session's record holding the fields a guidance selection reads and writes, as session.json holds them."""

    def __init__(self, chips: dict[str, bool]) -> None:
        self.fields = _Fields(chips)

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


class _Offering(GuidanceSelection):
    """A guidance selection covering one fidelity that offers OFFERED: the session's practices are the boundary, so the
    fidelity here is the formats it offers and keeps, with no files behind it."""

    fidelity = _Fidelity()

    @property
    def covered(self):
        return [self.fidelity]


class _TwoStages(GuidanceSelection):
    """A guidance selection covering a Discovery and a Specification fidelity, each offering OFFERED."""

    discovery, specification = _Fidelity("discovery"), _Fidelity("specification")

    @property
    def covered(self):
        return [self.discovery, self.specification]


class _CodeAtImplementationOnly(GuidanceSelection):
    """A guidance selection covering a Discovery fidelity that offers a drawing and markdown but no code, as the story
    map does, and an Implementation fidelity offering OFFERED."""

    discovery, implementation = _Fidelity("discovery", offered=("drawio", "markdown")), _Fidelity("implementation")

    @property
    def covered(self):
        return [self.discovery, self.implementation]


def _two_stages(*chosen: str) -> GuidanceSelection:
    return _TwoStages(SimpleNamespace(record=_Record({label: label in chosen for label in OFFERED})))


def _masters_at(selection: GuidanceSelection) -> dict[str, list[str]]:
    """The stages each format is the master of, by format."""
    return {group.label: group.master_at for group in selection.formats}


def _selection(*chosen: str, stage: str = "discovery", practice: str = "stories") -> GuidanceSelection:
    selection = _Offering(SimpleNamespace(record=_Record({label: label in chosen for label in OFFERED})))
    selection.fidelity = _Fidelity(stage, practice)
    return selection


def _states(selection: GuidanceSelection) -> dict[str, str]:
    """Each format as its button shows it: Off, On or Master."""
    return {group.label: "master" if group.is_master else "on" if group.is_chosen else "off" for group in selection.formats}


with description("the master format of a session's guidance selection") as self:
    # The person, 2026-12-16: "one note for master / discovery --> diagram / spec-> markdown (expect UX-> claude
    # aritifact) / imple-> code / but setting master set master for all fidelities".
    with context("that no person made a master yet"):
        with it("should make the diagram the master at Discovery"):
            expect(_states(_selection("diagram", "markdown", "code"))).to(equal({"diagram": "master", "markdown": "on", "code": "on"}))

        with it("should make the markdown the master at Specification"):
            expect(_states(_selection("diagram", "markdown", "code", stage="specification"))).to(equal({"diagram": "on", "markdown": "master", "code": "on"}))

        with it("should make the diagram, UX's Claude artifact, the master at UX's Specification"):
            expect(_states(_selection("diagram", "markdown", "code", stage="specification", practice="ux"))).to(equal({"diagram": "master", "markdown": "on", "code": "on"}))

        with it("should make the code the master at Implementation"):
            expect(_states(_selection("diagram", "markdown", "code", stage="implementation"))).to(equal({"diagram": "on", "markdown": "on", "code": "master"}))

        with it("should make the markdown the master while the stage's own is not chosen"):
            expect(_states(_selection("markdown", "code"))).to(equal({"diagram": "off", "markdown": "master", "code": "on"}))

    # Card 927e1a9fa8e2: with two stages in view the chip showed the first stage's master, while alignment led each
    # stage from its own.
    with context("with a Discovery and a Specification fidelity in view and no master made"):
        with it("should make no format the master of every stage"):
            expect(_states(_two_stages("diagram", "markdown", "code"))).to(equal({"diagram": "on", "markdown": "on", "code": "on"}))

        with it("should name the stage each format is the master of"):
            expect(_masters_at(_two_stages("diagram", "markdown", "code"))).to(equal({"diagram": ["Discovery"], "markdown": ["Specification"], "code": []}))

    with context("with a Discovery and a Specification fidelity in view and the markdown made the master"):
        with it("should make the markdown the master of every stage"):
            selection = _two_stages("diagram", "markdown", "code")
            selection.toggle("master", "markdown")
            expect(_masters_at(selection)).to(equal({"diagram": [], "markdown": ["Discovery", "Specification"], "code": []}))

    # Format alignment renders a fidelity's other formats from the format this answers (cdd_guidance/align).
    with context("asked which format a fidelity's formats are aligned from"):
        with it("should answer the master a person made, at every fidelity"):
            selection = _selection("diagram", "markdown", "code", stage="implementation")
            selection.toggle("master", "markdown")
            expect(selection.leading_group(_Fidelity("discovery"), ["diagram", "markdown"])).to(equal("markdown"))

        with it("should answer the fidelity's stage's master while no person made one"):
            expect(_selection("diagram", "markdown").leading_group(_Fidelity("discovery"), ["markdown", "diagram"])).to(equal("diagram"))

        with it("should answer the stage's master while the master a person made is not among the fidelity's formats"):
            selection = _selection("diagram", "markdown", "code")
            selection.toggle("master", "code")
            expect(selection.leading_group(_Fidelity("specification"), ["diagram", "markdown"])).to(equal("markdown"))

    # Card 19c7d566207b: a fidelity keeps the master it was drawn from before another is made the master, so its
    # formats are drawn again from the new master at the next alignment.
    with context("with the markdown made the master of a Discovery fidelity drawn from no master kept yet"):
        with it("should keep that the fidelity was drawn from the diagram"):
            selection = _selection("diagram", "markdown", "code")
            selection.toggle("master", "markdown")
            expect(selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal("diagram"))

    # Cards 553590a9e6eb and a4bd331c1230: a fidelity whose formats Align compared nowhere had nothing drawn from any
    # master, yet kept one, so the markdown made the master later was drawn over the drawing's content instead of
    # compared with it. Whether they are compared is Align's own test, asked of the fidelity: a markdown chosen but not
    # written is compared with nothing.
    with context("with the markdown made the master of a Discovery fidelity whose formats Align compares nowhere"):
        with it("should keep no master it was drawn from"):
            selection = _selection("diagram", "markdown", "code")
            selection.fidelity.session_output.is_compared = False
            selection.toggle("master", "markdown")
            expect(selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal(""))

    # Card a4bd331c1230: a session saved by an older CDD can keep a master for a fidelity whose formats were compared
    # nowhere; once a second format is chosen and made the master, Align would draw over what the first held alone.
    with context("with a format pressed in a session that kept a master for a fidelity whose formats Align compares nowhere"):
        with it("should let go of the master kept"):
            selection = _selection("diagram", "code")
            selection.fidelity.session_output.is_compared = False
            selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from = "diagram"
            selection.toggle("format", "markdown")
            expect(selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal(""))

    with context("with a format pressed in a session that kept a master for a fidelity whose formats Align compares"):
        with it("should keep it"):
            selection = _selection("diagram", "markdown", "code")
            selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from = "diagram"
            selection.toggle("format", "code")
            expect(selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal("diagram"))

    with context("with the markdown made the master of a fidelity that kept the code as the master it was drawn from"):
        with it("should keep the code"):
            selection = _selection("diagram", "markdown", "code")
            selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from = "code"
            selection.toggle("master", "markdown")
            expect(selection._session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal("code"))

    with context("that has code made the master"):
        with before.each:
            self.selection = _selection("diagram", "markdown", "code")
            self.selection.toggle("master", "code")

        with it("should make code the master and the former master on"):
            expect(_states(self.selection)).to(equal({"diagram": "on", "markdown": "on", "code": "master"}))

        with it("should keep code the master once another format is chosen"):
            self.selection.toggle("format", "diagram")
            self.selection.toggle("format", "diagram")
            expect(_states(self.selection)["code"]).to(equal("master"))

        with it("should raise the version once for the change"):
            expect(self.selection.version).to(equal(1))

    # Card 7dc6d5102729: the person, 2026-12-17, "cant toggle code off". With Discovery in view code leads no Discovery
    # fidelity, so it was called the master of Implementation alone, and each press made it the master again.
    with context("with a Discovery fidelity offering no code in view and code made the master"):
        with before.each:
            self.selection = _CodeAtImplementationOnly(SimpleNamespace(record=_Record({label: label in ("markdown", "code") for label in OFFERED})))
            self.selection.toggle("master", "code")

        with it("should make code the master"):
            expect(_states(self.selection)).to(equal({"diagram": "off", "markdown": "on", "code": "master"}))

        with it("should set code off at the next press of its format"):
            self.selection.toggle("format", "code")
            expect(_states(self.selection)["code"]).to(equal("off"))

    with context("that has a format that is off made the master"):
        with it("should choose it as well, since a format off is never the master"):
            selection = _selection("markdown")
            selection.toggle("master", "code")
            expect(_states(selection)).to(equal({"diagram": "off", "markdown": "on", "code": "master"}))

    with context("that has the master set off"):
        with before.each:
            self.selection = _selection("diagram", "markdown", "code", stage="specification")
            self.selection.toggle("master", "code")
            self.selection.toggle("format", "code")

        with it("should leave it off, not the master"):
            expect(_states(self.selection)["code"]).to(equal("off"))

        with it("should make another chosen format the master"):
            expect(_states(self.selection)["markdown"]).to(equal("master"))

        with it("should not make it the master again once it is set on again"):
            self.selection.toggle("format", "code")
            expect(_states(self.selection)).to(equal({"diagram": "on", "markdown": "master", "code": "on"}))

    with context("that has a format no fidelity offers made the master"):
        with it("should refuse it, naming the formats offered"):
            expect(lambda: _selection("markdown").toggle("master", "html")).to(raise_error(UnknownSelectionName))
