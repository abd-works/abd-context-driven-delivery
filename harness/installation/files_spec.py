"""Writing an operation's skill or slash-command markdown at install."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import agent_instructions, agent_tool, agent_toolset
from harness.installation.files import CommandInstallation, InstructionsUnreadableAtInstall, command
from harness.installation.home_path import HomePath
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_mark import InstallMark
from harness.installation.install_target import InstallTarget
from harness.installation.repository_toolsets import RepositoryToolsets


@agent_toolset
class _UnreadableInstructions:
    """A toolset whose instructions cannot be read outside a session."""

    @property
    @command
    @agent_instructions
    def instructions(self) -> str:
        """overview"""
        raise RuntimeError("no session open")


@agent_toolset
class _Installs:
    """A toolset whose command runs the repository's own install script."""

    @command(name="install")
    @agent_tool
    def install(self) -> None:
        """Install CDD."""


def _installed_command(installation: CommandInstallation) -> str:
    """The text of the one command installation wrote."""
    return next(installation.path.rglob("install.md")).read_text(encoding="utf-8")


with description("an operation installed as a slash command"):
    with context("with instructions that fail when they are read"):
        with before.each:
            self.tool = _UnreadableInstructions().tools["instructions"]
            self.installation = CommandInstallation.into(InstallTarget(IdeLayout("Claude"), tempfile.mkdtemp()))

        with it("should stop the install instead of writing the docstring as the command"):
            expect(lambda: self.installation.install(self.tool)).to(raise_error(InstructionsUnreadableAtInstall))

        with it("should name the operation and the failure"):
            expect(lambda: self.installation.install(self.tool)).to(
                raise_error(
                    InstructionsUnreadableAtInstall,
                    "_UnreadableInstructions.instructions: reading its instructions to write its slash command "
                    "failed: RuntimeError: no session open",
                )
            )

    with context("run by the repository's own script"):
        with before.each:
            self.folder = Path(tempfile.mkdtemp(prefix="files-spec-"))
            self.checkout = self.folder / "cdd"
            (self.checkout / "scripts").mkdir(parents=True)
            (self.checkout / "scripts" / "install.py").write_text("", encoding="utf-8")
            self.other_project = self.folder / "other-project"
            self.other_project.mkdir()
            self.tool = _Installs().tools["install"]

        with after.each:
            shutil.rmtree(self.folder, ignore_errors=True)

        def _install_into(self, folder: Path) -> str:
            installation = CommandInstallation.into(InstallTarget(IdeLayout("Claude"), folder), RepositoryToolsets(self.checkout))
            installation.install(self.tool)
            return _installed_command(installation)

        with context("installed into the checkout's own folder"):
            with it("should run the script with no arguments, so a plain install goes where the checkout last installed"):
                expect(self._install_into(self.checkout / ".claude")).to(contain('install.py"\n```'))

        with context("installed into another project"):
            with it("should name that project's IDE folder and its IDE, so the command refreshes that project, not the checkout"):
                expect(self._install_into(self.other_project / ".claude")).to(
                    contain(f'install.py" --ide Claude --path {HomePath(self.other_project / ".claude").shell_argument}')
                )


with description("a file an install writes"):
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="files-spec-"))
        self.installation = CommandInstallation.into(InstallTarget(IdeLayout("Claude"), self.folder))
        self.installation.install(_Installs().tools["install"])
        self.written = next(self.folder.rglob("install.md"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should carry the installer's mark, so a later install or clean can tell it from a file a person wrote"):
        expect(InstallMark.is_on(self.written)).to(equal(True))

    with it("should hold its text before the mark"):
        expect(self.written.read_text(encoding="utf-8")).to(contain("Install CDD."))

    with context("that a person wrote with the same text"):
        with before.each:
            self.own = self.folder / "commands" / "mine.md"
            self.own.write_text("Install CDD.", encoding="utf-8")

        with it("should not read as one the installer wrote"):
            expect(InstallMark.is_on(self.own)).to(equal(False))
