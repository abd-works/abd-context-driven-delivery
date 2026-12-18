"""Where one format stands against the change log, as a page's badge for it shows: its standing and what to say of it,
said by Python so the Story UI's badges draw them and decide nothing (card 1fdf43015170, P4 of the refactor's sorting)."""

from expects import equal, expect
from mamba import description, context, it

from harness.graph.change_log import FormatState


with description("a format of a fidelity as its badge shows it"):
    with context("that is on and has written every change"):
        with it("should stand caught up"):
            expect(FormatState("markdown", True, 0, "").standing).to(equal("caught-up"))

        with it("should say it holds every change and a press turns it off"):
            expect(FormatState("markdown", True, 0, "").said).to(equal("markdown holds every change. Click to turn it off."))

    with context("that is on and has changes it has not written"):
        with it("should stand behind"):
            expect(FormatState("drawio", True, 3, "").standing).to(equal("behind"))

        with it("should say how many changes it is behind and a press writes them"):
            expect(FormatState("drawio", True, 3, "").said).to(equal("drawio is 3 changes behind. Click to write them."))

    with context("that is off"):
        with it("should stand off"):
            expect(FormatState("drawio", False, 0, "").standing).to(equal("off"))

        with it("should say it is off and a press turns it on"):
            expect(FormatState("drawio", False, 0, "").said).to(equal("drawio is off. Click to turn it on and write every change."))

        with context("with changes it has not written"):
            with it("should say how many changes it is behind as well"):
                expect(FormatState("drawio", False, 2110, "").said).to(equal("drawio is off and 2110 changes behind. Click to turn it on and write every change."))

    with context("whose last write failed"):
        with it("should stand failed, whether it is on or off"):
            expect([FormatState("drawio", True, 1, "it failed").standing, FormatState("drawio", False, 1, "it failed").standing]).to(equal(["failed", "failed"]))

        with it("should say what failed, ended by one full stop, and that a press writes it again"):
            expect([FormatState("drawio", True, 1, "it failed").said, FormatState("drawio", True, 1, "it failed.").said]).to(equal(["it failed. Click to write it again.", "it failed. Click to write it again."]))
