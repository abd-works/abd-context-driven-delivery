"""An install's diagnostics: what an install deployed, against the last install in the same IDE folder."""

from pathlib import Path

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.ide_layout import IdeLayout
from harness.installation.install_diagnostics import Deployed, InstallDiagnosis
from harness.installation.install_target import InstallTarget
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("an install's diagnostics"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.target = InstallTarget(IdeLayout("Claude"), Path(SPEC_FOLDERS.made(prefix="install-diagnostics-")))
        self.diagnostics = self.target.diagnostics
        self.deployed = Deployed.of_folder(self.target, ["space.repo.repo:Repo"], {"mcp": ["repo.push_commit"], "hook": []})

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should know of no install before the first"):
        expect(self.diagnostics.last_deployed()).to(be_none)

    with context("of a folder an install deployed into"):
        with it("should count the toolsets the install deployed"):
            expect(self.deployed.items("toolset")).to(equal(["space.repo.repo:Repo"]))

        with it("should count what the MCP channel published"):
            expect(self.deployed.items("mcp")).to(equal(["repo.push_commit"]))

    with context("diagnosed as the first install in the folder"):
        with before.each:
            self.diagnosis = InstallDiagnosis(self.deployed, self.deployed.changes_since(None), ["cdd server: running"])

        with it("should be green"):
            expect(self.diagnosis.colour).to(equal("green"))

        with it("should report what each channel holds now, and each channel's status"):
            expect(self.diagnosis.report).to(contain("green", "mcp 0 -> 1 (delta 1)", "cdd server: running"))

        with context("with a warning the install gave"):
            with before.each:
                self.warned = InstallDiagnosis(
                    self.deployed, self.deployed.changes_since(None), ["cdd server: running"], ["config.json lists the guideline old_name"]
                )

            with it("should be yellow at least, so the person sees the install needs a look"):
                expect(self.warned.colour).to(equal("yellow"))

            with it("should report the warning"):
                expect(self.warned.report).to(contain("config.json lists the guideline old_name"))

        with context("and recorded"):
            with before.each:
                self.diagnostics.record(self.diagnosis)

            with it("should keep what the MCP channel published for the next diagnosis"):
                expect(self.diagnostics.installed_items("mcp")).to(equal(["repo.push_commit"]))

            with it("should keep the colour in the history, not only in the report"):
                expect(self.diagnostics.last_deployed().items("toolset")).to(equal(["space.repo.repo:Repo"]))

            with context("then compared with a next install that deployed nothing of it"):
                with it("should be red"):
                    empty = Deployed({})
                    expect(empty.changes_since(self.diagnostics.last_deployed()).colour).to(equal("red"))
