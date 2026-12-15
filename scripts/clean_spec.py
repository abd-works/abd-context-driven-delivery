"""The clean script /clean runs: it removes the files the last install wrote into the IDE folder it names, or into the
one a plain install goes to, as the install script does for an install."""

import importlib.util
import io
import shutil
from contextlib import redirect_stdout
from pathlib import Path

from expects import be_false, be_true, contain, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.files import CommandInstallation
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_mark import InstallMark
from harness.installation.install_record import InstallRecord
from harness.installation.install_target import InstallTarget
from harness.installation.installer import Installer
from harness.installation.repository_toolsets import RepositoryToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO = Path(__file__).resolve().parents[1]
_SCRIPT = _REPO / "scripts" / "clean.py"


def _clean_script():
    """The clean script, loaded as a module so the spec runs its main without a process of its own."""
    spec = importlib.util.spec_from_file_location("cdd_clean_script", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


with description("the /clean command") as self:
    with before.each:
        self.sandbox = Path(SPEC_FOLDERS.made(prefix="clean-spec-"))
        self.folder = self.sandbox / "project" / ".claude"
        self.folder.mkdir(parents=True)

    with after.each:
        shutil.rmtree(self.sandbox, ignore_errors=True)

    with context("as an install writes it"):
        with it("should run the repository's own clean script, since the Installer is made only from the folder it cleans"):
            installation = CommandInstallation.into(InstallTarget(IdeLayout("Claude"), self.folder), RepositoryToolsets(_REPO))
            installation.install(ToolsetReference.of(Installer).made().tools["clean"])
            written = next(self.folder.rglob("clean.md")).read_text(encoding="utf-8")
            expect(written).to(contain(f"{_SCRIPT}\" --ide Claude"))

    with context("run for an IDE folder the last install wrote a command into"):
        with before.each:
            self.command = self.folder / "commands" / "old.md"
            self.command.parent.mkdir(parents=True)
            self.command.write_text("an installed command", encoding="utf-8")
            record = InstallRecord(InstallTarget(IdeLayout("Claude"), self.folder))
            record.track(self.command)
            record.save()
            self.printed = io.StringIO()
            with redirect_stdout(self.printed):
                self.exit_code = _clean_script().main(["--ide", "Claude", "--path", str(self.folder)])

        with it("should remove that command"):
            expect(self.command.exists()).to(be_false)

        with it("should say which folder it cleaned and what it removed"):
            expect(self.printed.getvalue()).to(contain(str(self.folder)))
            expect(self.printed.getvalue()).to(contain("commands/old.md"))

        with it("should succeed"):
            expect(self.exit_code == 0).to(be_true)

    with context("run for an IDE folder holding a file an install wrote and no longer lists, beside the person's own"):
        with before.each:
            listed = self.folder / "commands" / "harness" / "installation" / "install.md"
            self.stray = self.folder / "commands" / "harness" / "old" / "renamed.md"
            self.own_skill = self.folder / "skills" / "context-mine" / "SKILL.md"
            for file, text in ((listed, "a command"), (self.stray, InstallMark.on("a command")), (self.own_skill, "mine")):
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text, encoding="utf-8")
            record = InstallRecord(InstallTarget(IdeLayout("Claude"), self.folder))
            record.track(listed)
            record.save()
            self.printed = io.StringIO()
            with redirect_stdout(self.printed):
                _clean_script().main(["--ide", "Claude", "--path", str(self.folder)])

        with it("should remove the file the installer's mark proves CDD wrote"):
            expect(self.stray.exists()).to(be_false)

        with it("should name it among the files it removed"):
            expect(self.printed.getvalue()).to(contain("commands/harness/old/renamed.md"))

        with it("should keep the skill a person wrote"):
            expect(self.own_skill.exists()).to(be_true)
