"""Writing an operation's skill or slash-command markdown at install."""

import shutil
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import agent_instructions, agent_tool, agent_toolset
from harness.installation.files import CommandInstallation, InstructionsUnreadableAtInstall, SkillInstallation, command
from harness.installation.home_path import HomePath
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_mark import InstallMark
from harness.installation.install_target import InstallTarget
from harness.installation.repository_toolsets import RepositoryToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS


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
    with context("installed for VS Code"):
        with before.each:
            self.folder = Path(SPEC_FOLDERS.made(prefix="files-spec-"))
            self.installation = CommandInstallation.into(InstallTarget(IdeLayout("VS Code"), self.folder))

        with after.each:
            shutil.rmtree(self.folder, ignore_errors=True)

        with it("should use the prompt extension VS Code discovers"):
            self.installation.install(_Installs().tools["install"])
            expect((self.folder / "prompts" / "install.prompt.md").is_file()).to(equal(True))

        with it("should add the prompt description VS Code discovers"):
            self.installation.install(_Installs().tools["install"])
            text = (self.folder / "prompts" / "install.prompt.md").read_text(encoding="utf-8")
            expect(text).to(contain("description: 'Install CDD.'"))

    with context("with instructions that fail when they are read"):
        with before.each:
            self.tool = _UnreadableInstructions().tools["instructions"]
            self.installation = CommandInstallation.into(InstallTarget(IdeLayout("Claude"), SPEC_FOLDERS.made()))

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
            self.folder = Path(SPEC_FOLDERS.made(prefix="files-spec-"))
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
        self.folder = Path(SPEC_FOLDERS.made(prefix="files-spec-"))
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


def _described(writer, overview: str) -> str:
    """The front matter the installer writes for a skill named render whose toolset has this overview."""
    tool = type("Tool", (), {"toolset": type("Host", (), {"overview": overview})()})()
    return writer.front_matter(tool, Path("skills") / "render" / "SKILL.md", [overview], "")


with description("a skill's description, which every chat's start-up lists for each skill"):
    with before.each:
        self.writer = SkillInstallation.into(InstallTarget(IdeLayout("Claude"), SPEC_FOLDERS.made()))

    with context("with an overview whose first paragraph runs to many sentences"):
        with it("should describe the skill with its first sentence alone, as the body holds the rest"):
            text = _described(self.writer, "Convert generated content into a format. Returns one result per guidance. Every render ends in saved files.")
            expect(text).to(equal("---\nname: render\ndescription: >-\n  Convert generated content into a format.\n---\n\n"))

    with context("with a first sentence that runs past two hundred characters"):
        with it("should cut it at the last whole word within two hundred, marked with an ellipsis"):
            text = _described(self.writer, "Convert " + "generated content " * 20 + "into a format.")
            line = text.split("\n")[3].strip()
            expect([len(line) <= 200, line.endswith("…"), line.startswith("Convert generated")]).to(equal([True, True, True]))

    with context("with a first sentence that names a file with a dot in it, such as story-map.md"):
        with it("should keep the file name whole"):
            text = _described(self.writer, "Render the story map into story-map.md beside it. Then publish it.")
            expect(text).to(contain("  Render the story map into story-map.md beside it.\n"))

    with context("with no overview, and a body that opens with the preamble every sub-agent skill shares"):
        with it("should describe the skill with the operation's own docstring"):
            tool = type("Tool", (), {"toolset": type("Host", (), {"overview": ""})(), "docstring": "Find and fix a hard bug in six phases. Then test it."})()
            text = self.writer.front_matter(tool, Path("skills") / "diagnose" / "SKILL.md", ["Hand work to a background sub-agent and continue without waiting.", "Find and fix"], "")
            expect(text).to(contain("  Find and fix a hard bug in six phases.\n"))
