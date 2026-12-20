"""Specs for the master format of a session: of the formats chosen for a fidelity, the one its others are drawn from.
Each fidelity draws from its own default master (the story map from its diagram, the scenarios from their markdown)
until a person makes a master for the whole session (the person, 2026-12-20: "Can we go back to per fidelity
defaults?"). Each format button of the guidance panel is one three-way toggle, Off, On and Master (the person,
2026-12-16): a format set off is never the master."""

from expects import equal, expect, raise_error
from mamba import before, context, description, it

from space.session.practices.fixtures.formats_session import FormatsSession
from space.session.practices.formats import UnknownFormatError


def _states(session: FormatsSession) -> dict[str, str]:
    """Each format as its button shows it: Off, On or Master."""
    formats = session.formats
    return {name: "master" if name in formats.leading else "on" if name in formats.enabled else "off" for name in formats.names}


with description("the master format of a session") as self:
    with context("that no person made a master yet"):
        with it("should draw Discovery from the diagram"):
            expect(FormatsSession(("diagram", "markdown", "code")).fidelities[0].leading_format).to(equal("diagram"))

        with it("should draw Specification from the markdown"):
            expect(FormatsSession(("diagram", "markdown", "code"), ("specification",)).fidelities[0].leading_format).to(equal("markdown"))

        with it("should draw UX's Specification from the diagram, its Claude artifact"):
            expect(FormatsSession(("diagram", "markdown", "code"), ("specification",), practice="ux").fidelities[0].leading_format).to(equal("diagram"))

        with it("should draw Implementation from the code"):
            expect(FormatsSession(("diagram", "markdown", "code"), ("implementation",)).fidelities[0].leading_format).to(equal("code"))

        with it("should draw from the markdown while the fidelity's own default is not chosen"):
            expect(FormatsSession(("markdown", "code")).fidelities[0].leading_format).to(equal("markdown"))

        with it("should have no master made"):
            expect(FormatsSession(("diagram", "markdown", "code")).formats.master).to(equal(""))

        with it("should show the diagram as the master at Discovery"):
            expect(_states(FormatsSession(("diagram", "markdown", "code")))).to(equal({"diagram": "master", "markdown": "on", "code": "on"}))

    # Card 927e1a9fa8e2: with two stages in view the chip showed the first stage's master, while alignment drew each
    # stage from its own.
    with context("with a Discovery and a Specification fidelity in view and no master made"):
        with before.each:
            self.session = FormatsSession(("diagram", "markdown", "code"), ("discovery", "specification"))

        with it("should show no format as the master of every fidelity"):
            expect(_states(self.session)).to(equal({"diagram": "on", "markdown": "on", "code": "on"}))

        with it("should draw each fidelity from its own default"):
            expect([fidelity.leading_format for fidelity in self.session.fidelities]).to(equal(["diagram", "markdown"]))

    with context("with a Discovery and a Specification fidelity in view and the markdown made the master"):
        with before.each:
            self.session = FormatsSession(("diagram", "markdown", "code"), ("discovery", "specification"))
            self.session.formats.make_master("markdown")

        with it("should keep the markdown as the session's master"):
            expect(self.session.formats.master).to(equal("markdown"))

        with it("should draw every fidelity from the markdown"):
            expect([fidelity.leading_format for fidelity in self.session.fidelities]).to(equal(["markdown", "markdown"]))

    with context("with code made the master and a fidelity that writes no code"):
        with it("should draw that fidelity from its own default"):
            session = FormatsSession(("diagram", "markdown", "code"), ("discovery", "implementation"), offered={"discovery": ("drawio", "markdown")})
            session.formats.make_master("code")
            expect(session.fidelities[0].leading_format).to(equal("diagram"))

    # Card 19c7d566207b: a fidelity keeps the master it was drawn from before another is made the master, so its
    # formats are drawn again from the new master at the next alignment.
    with context("with the markdown made the master of a Discovery fidelity drawn from no master kept yet"):
        with it("should keep that the fidelity was drawn from the diagram"):
            session = FormatsSession(("diagram", "markdown", "code"))
            session.formats.make_master("markdown")
            expect(session.drawn_from()).to(equal("diagram"))

    # Cards 553590a9e6eb and a4bd331c1230: a fidelity whose formats Align compared nowhere had nothing drawn from any
    # master, yet kept one, so the markdown made the master later was drawn over the drawing's content instead of
    # compared with it.
    with context("with the markdown made the master of a Discovery fidelity whose formats Align compares nowhere"):
        with it("should keep no master it was drawn from"):
            session = FormatsSession(("diagram", "markdown", "code"))
            session.fidelities[0].compared = False
            session.formats.make_master("markdown")
            expect(session.drawn_from()).to(equal(""))

    with context("with a format pressed in a session that kept a master for a fidelity whose formats Align compares nowhere"):
        with it("should let go of the master kept"):
            session = FormatsSession(("diagram", "code"))
            session.fidelities[0].compared = False
            session.keep_drawn_from("diagram")
            session.press("markdown")
            expect(session.drawn_from()).to(equal(""))

    with context("with a format pressed in a session that kept a master for a fidelity whose formats Align compares"):
        with it("should keep it"):
            session = FormatsSession(("diagram", "markdown", "code"))
            session.keep_drawn_from("diagram")
            session.press("code")
            expect(session.drawn_from()).to(equal("diagram"))

    with context("with the markdown made the master of a fidelity that kept the code as the master it was drawn from"):
        with it("should keep the code"):
            session = FormatsSession(("diagram", "markdown", "code"))
            session.keep_drawn_from("code")
            session.formats.make_master("markdown")
            expect(session.drawn_from()).to(equal("code"))

    with context("that has code made the master"):
        with before.each:
            self.session = FormatsSession(("diagram", "markdown", "code"))
            self.session.formats.make_master("code")

        with it("should show code as the master and the former master on"):
            expect(_states(self.session)).to(equal({"diagram": "on", "markdown": "on", "code": "master"}))

        with it("should keep code the master once another format is chosen"):
            self.session.press("diagram")
            self.session.press("diagram")
            expect(_states(self.session)["code"]).to(equal("master"))

        with it("should raise the version once for the change"):
            expect(self.session.record.fields.guidance.version).to(equal(1))

    # Card 7dc6d5102729: the person, 2026-12-17, "cant toggle code off".
    with context("with a Discovery fidelity offering no code in view and code made the master"):
        with before.each:
            self.session = FormatsSession(("markdown", "code"), ("discovery", "implementation"), offered={"discovery": ("drawio", "markdown")})
            self.session.formats.make_master("code")

        with it("should show code as the master"):
            expect(_states(self.session)).to(equal({"diagram": "off", "markdown": "on", "code": "master"}))

        with it("should set code off at the next press of its format"):
            self.session.press("code")
            expect(_states(self.session)["code"]).to(equal("off"))

    with context("that has a format that is off made the master"):
        with it("should choose it as well, since a format off is never the master"):
            session = FormatsSession(("markdown",))
            session.formats.make_master("code")
            expect(_states(session)).to(equal({"diagram": "off", "markdown": "on", "code": "master"}))

    with context("that has the master set off"):
        with before.each:
            self.session = FormatsSession(("diagram", "markdown", "code"), ("specification",))
            self.session.formats.make_master("code")
            self.session.press("code")

        with it("should leave it off, not the master"):
            expect(_states(self.session)["code"]).to(equal("off"))

        with it("should draw the fidelity from its own default again"):
            expect(_states(self.session)["markdown"]).to(equal("master"))

        with it("should not make it the master again once it is set on again"):
            self.session.press("code")
            expect(_states(self.session)).to(equal({"diagram": "on", "markdown": "master", "code": "on"}))

    with context("that has a format no fidelity offers made the master"):
        with it("should refuse it, naming the formats offered"):
            expect(lambda: FormatsSession(("markdown",)).formats.make_master("html")).to(raise_error(UnknownFormatError, "the session offers no format 'html': it offers diagram, markdown, code"))
