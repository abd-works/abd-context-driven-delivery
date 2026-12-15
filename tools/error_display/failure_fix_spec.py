"""FailureFix: the stage the chat's fix of a failure has reached, kept by the failure's own words for the page that
showed it."""
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, describe, it

from tools.error_display.failure_fix import FailureFixes, FixStateUnknownError
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FAILURE = "The code format was not changed: LastFormatLeftOut"

with describe(FailureFixes):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.fixes = FailureFixes(Path(SPEC_FOLDERS.made()))

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with describe("a failure no chat has reported a fix for"):
        with it("should have no stage"):
            expect(self.fixes.of(FAILURE).get("state", "")).to(equal(""))

    with describe("a fix reported as fixing with its root cause"):
        with before.each:
            self.fixes.report(FAILURE, "fixing", "toggle_guidance refuses the last format", "")

        with it("should be fixing"):
            expect(self.fixes.of(FAILURE)["state"]).to(equal("fixing"))

        with it("should keep the root cause"):
            expect(self.fixes.of(FAILURE)["root_cause"]).to(equal("toggle_guidance refuses the last format"))

        with describe("that is then reported as needing a reload"):
            with before.each:
                self.fixes.report(FAILURE, "reload", "", "Reload the Story UI to get the fix.")

            with it("should need a reload"):
                expect(self.fixes.of(FAILURE)["state"]).to(equal("reload"))

            with it("should still keep the root cause found before"):
                expect(self.fixes.of(FAILURE)["root_cause"]).to(equal("toggle_guidance refuses the last format"))

            with it("should say what the person must do"):
                expect(self.fixes.of(FAILURE)["note"]).to(equal("Reload the Story UI to get the fix."))

    with describe("a fix reported in a stage no fix has"):
        with it("should be refused, naming the stage"):
            expect(lambda: self.fixes.report(FAILURE, "done", "", "")).to(raise_error(FixStateUnknownError, "No stage of a fix is called done: the stages are fixing, fixed, reload, reinstall"))

    with describe("more fixes reported than are kept"):
        with before.each:
            self.fixes = FailureFixes(Path(SPEC_FOLDERS.made()), kept=2)
            for number in range(3):
                self.fixes.report(f"failure {number}", "fixed", "", "")

        with it("should let the oldest go"):
            expect(self.fixes.of("failure 0").get("state", "")).to(equal(""))

        with it("should keep the latest"):
            expect(self.fixes.of("failure 2")["state"]).to(equal("fixed"))
