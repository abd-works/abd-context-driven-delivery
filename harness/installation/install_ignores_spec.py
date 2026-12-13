"""The files an install keeps for one machine in the IDE folder, which a project that commits the folder leaves out of git:
each names that machine's own paths or its own history, so committing them makes every install on another machine a
change."""
import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.install_diagnostics import InstallDiagnostics
from harness.installation.install_ignores import InstallIgnores
from harness.installation.install_lock import InstallLock
from harness.installation.install_record import InstallRecord
from harness.installation.json_file import LEFT_BESIDE
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("the files an IDE folder keeps for one machine") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="install-ignores-")) / ".claude"
        self.folder.mkdir()
        self.ignore_file = self.folder / ".gitignore"

    with after.each:
        shutil.rmtree(self.folder.parent, ignore_errors=True)

    with context("in a folder with no ignore file"):
        with before.each:
            InstallIgnores(self.folder).write()
            self.lines = self.ignore_file.read_text(encoding="utf-8").splitlines()

        with it("should leave out the install record, which holds the folder's whole path"):
            expect(self.lines).to(contain(InstallRecord.NAME))

        with it("should leave out the lock, which names the process installing"):
            expect(self.lines).to(contain(InstallLock.NAME))

        with it("should leave out the diagnostics, which are this machine's install history"):
            expect(self.lines).to(contain(InstallDiagnostics.NAME))

        with it("should leave out what a write leaves beside a JSON file"):
            expect(self.lines).to(contain(*LEFT_BESIDE))

    with context("in a folder whose ignore file holds lines of the person's own"):
        with before.each:
            self.ignore_file.write_text("settings.local.json\n" + InstallLock.NAME + "\n", encoding="utf-8")
            InstallIgnores(self.folder).write()
            self.lines = self.ignore_file.read_text(encoding="utf-8").splitlines()

        with it("should keep the person's lines"):
            expect(self.lines[0]).to(equal("settings.local.json"))

        with it("should add only the lines it lacks"):
            expect(self.lines.count(InstallLock.NAME)).to(equal(1))
            expect(self.lines).to(contain(InstallRecord.NAME))

    with context("written a second time"):
        with it("should change nothing"):
            InstallIgnores(self.folder).write()
            first = self.ignore_file.read_text(encoding="utf-8")
            InstallIgnores(self.folder).write()
            expect(self.ignore_file.read_text(encoding="utf-8")).to(equal(first))
