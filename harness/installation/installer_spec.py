"""The installer's diagnose-install instructions, as a skill or an MCP client asks for them."""

import shutil
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, description, it

from harness.agent_tools.agent_tools import AgentInstructions, ToolsetReference
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_record import InstallRecord, LastInstall
from harness.installation.install_target import InstallTarget
from harness.installation.installer import Installer, InstallRun, ServerChannels, ServersNotRegistered, ToolsetInstallFailed
from harness.installation.repository_toolsets import RepositoryToolsets, ToolsetUnloadable
from harness.mcp.cdd_home import RuntimeRecordUnreadable
import harness.hooks  # noqa: F401 - registers the hook installation with the Installer, as the cdd server does
import harness.mcp.mcp_server  # noqa: F401 - registers the MCP server's installation with the Installer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO = Path(__file__).resolve().parents[2]


with description("the installer's diagnose-install instructions"):
    with before.each:
        installer = Installer.create(ide="Claude", path=SPEC_FOLDERS.made(prefix="installer-diagnose-"), repo=_REPO)
        self.text = AgentInstructions.for_callable(Installer.diagnose_install, installer).expand({}).instructions

    with it("should say how the install compares with the last one, asked with no arguments"):
        expect(self.text).to(contain("installed"))


with description("the installer of a checkout into a project's own IDE folder"):
    with before.each:
        # A folder outside the temporary folder, in one that exists, as a project's IDE folder is; making its installer
        # writes nothing into it.
        self.folder = Path.home() / ".claude-of-no-such-project"
        self.installer = Installer.create(ide="Claude", path=self.folder, repo=_REPO)

    with it("should keep the record of what it wrote in that folder, so each folder's install is known by itself"):
        expect(self.installer.record.path).to(equal(self.folder / InstallRecord.NAME))

    with it("should hold the one lock of that folder, so a second install into it waits"):
        expect(self.installer.lock.folder).to(equal(self.folder))


with description("the server channels of a process where no server installation registered"):
    with it("should refuse to list them, so an install never writes a project with no MCP entry and no hooks"):
        expect(lambda: ServerChannels().kinds).to(raise_error(ServersNotRegistered, contain("no server installation is registered")))


def _written_skill_in(folder: Path) -> Path:
    """One skill a last install wrote into folder."""
    skill = folder / "skills" / "old-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("the last install's skill", encoding="utf-8")
    return skill


def _folder_with_a_last_install(self) -> None:
    """An IDE folder holding one skill the last install wrote, listed in the folder's record."""
    self.folder = Path(SPEC_FOLDERS.made(prefix="installer-last-install-"))
    self.installer = Installer.create(ide="Claude", path=self.folder, repo=_REPO)
    self.skill = _written_skill_in(self.folder)
    self.installer.record.track(self.skill)


def _home_record_unreadable(self) -> RuntimeRecordUnreadable:
    return RuntimeRecordUnreadable(self.folder / "cdd-home" / "runtime.json", ValueError("Expecting property name"))


with description("an install in place of the last one, into a folder holding the last install's files"):
    with before.each:
        _folder_with_a_last_install(self)

    with description("that fails while it publishes"):
        with before.each:
            self.install = lambda: self.installer.install([ToolsetReference.parsed("no.such.module:Nope")])

        with it("should stop, named after the toolset that failed"):
            expect(self.install).to(raise_error(ToolsetInstallFailed, contain("no.such.module:Nope")))

        with it("should leave the last install's files in the folder, so a failed install never takes a working one away"):
            expect(self.install).to(raise_error(ToolsetInstallFailed))
            expect(self.skill.read_text(encoding="utf-8")).to(equal("the last install's skill"))

        with it("should keep them in the folder's record, so the next install still removes them"):
            expect(self.install).to(raise_error(ToolsetInstallFailed))
            expect(InstallRecord(self.installer.target).saved["installed_files"]).to(contain("skills/old-skill/SKILL.md"))

    with description("whose repository's toolsets cannot be read, because a file a person keeps cannot be read"):
        with before.each:
            unreadable = _home_record_unreadable(self)

            def classes() -> list[type]:
                self.installer.toolsets.unloadable = [ToolsetUnloadable(ToolsetReference.parsed("cdd_guidance.actions.diagnose.diagnose:Diagnose"), unreadable)]
                return []

            self.installer.toolsets.classes = classes
            self.install = lambda: self.installer.install()

        with it("should stop with that file's own error, naming the file and not a toolset"):
            expect(self.install).to(raise_error(RuntimeRecordUnreadable, contain("runtime.json")))

        with it("should leave the last install's files in the folder"):
            expect(self.install).to(raise_error(RuntimeRecordUnreadable))
            expect(self.skill.is_file()).to(equal(True))


with description("an install's publish of no toolsets of the repository's own"):
    with before.each:
        _folder_with_a_last_install(self)
        InstallRun(self.installer, [], replace=True).publish([])

    with it("should still write the agents, so every install gives the IDE the repository's agents"):
        expect(any((self.folder / "agents").glob("*.md"))).to(equal(True))


class _Cart:
    """A toolset of the repository that is no guideline."""


class _CddArchitecture:
    pattern = "cdd_architecture"


with description("the installer of a project whose config lists a guideline CDD renamed"):
    with before.each:
        project = Path(SPEC_FOLDERS.made(prefix="installer-old-guideline-"))
        (project / ".context").mkdir()
        (project / ".context" / "config.json").write_text('{"guidelines": ["cdd_web_domain_access"]}', encoding="utf-8")
        self.installer = Installer.create(ide="Claude", path=project / ".claude", repo=_REPO)
        self.installer.toolsets.classes = lambda: [_Cart, _CddArchitecture]

    with it("should find that guideline among those the project lists that CDD does not have, with its new name"):
        expect([each.notice for each in self.installer.guidelines_not_found()]).to(
            equal([f"{Path(self.installer.target.project) / '.context' / 'config.json'} lists the guideline cdd_web_domain_access, which CDD renamed cdd_architecture; write cdd_architecture in its place, or nothing of it is installed"])
        )


_EARLIER = "1" * 40
_LATER = "2" * 40


def _repository_at(self, commit: str) -> None:
    """A repository whose checkout has commit out, read from its .git files as git keeps them."""
    (self.repo / ".git").mkdir(parents=True, exist_ok=True)
    (self.repo / ".git" / "HEAD").write_text(f"{commit}\n", encoding="utf-8")


with description("an IDE folder's commands, skills and rules once the repository it was installed from moves on"):
    with before.each:
        self.sandbox = Path(SPEC_FOLDERS.made(prefix="installer-stale-"))
        self.repo = self.sandbox / "cdd"
        self.folder = self.repo / ".claude"
        self.folder.mkdir(parents=True)
        target = InstallTarget(IdeLayout("Claude"), self.folder)
        self.installer = Installer(target, RepositoryToolsets(self.repo), LastInstall(self.sandbox / InstallRecord.NAME))

    with after.each:
        shutil.rmtree(self.sandbox, ignore_errors=True)

    with description("never installed into"):
        with it("should say nothing, since no install wrote them"):
            _repository_at(self, _LATER)
            expect(self.installer.stale_guidance).to(equal(""))

    with description("installed in full from the commit the repository has out"):
        with before.each:
            _repository_at(self, _EARLIER)
            self.installer.record.commit = self.installer.commit
            self.installer.record.save()

        with it("should say nothing"):
            expect(self.installer.stale_guidance).to(equal(""))

        with description("after the repository moved on to a later commit, as a repin serves"):
            with before.each:
                _repository_at(self, _LATER)

            with it("should name the folder whose commands, skills and rules keep the old text"):
                expect(self.installer.stale_guidance).to(contain(str(self.folder), "commands, skills and rules"))

            with it("should name the commit they were written from and the one the repository has out"):
                expect(self.installer.stale_guidance).to(contain(_EARLIER[:9], _LATER[:9]))

            with it("should say a plain install writes them again"):
                expect(self.installer.stale_guidance).to(contain("python scripts/install.py"))

    with description("installed by a CDD that kept no commit in the record"):
        with it("should say they may keep old text, since nothing says which commit wrote them"):
            _repository_at(self, _LATER)
            self.installer.record.save()
            InstallRecord(self.installer.target)._file.write({"ide": "Claude", "path": str(self.folder), "installed_files": []})
            expect(self.installer.stale_guidance).to(contain("an earlier commit"))


with description("an install record that adds to the last install"):
    with it("should keep the commit the last full install was written from, so a refresh of two commands hides no stale text"):
        folder = Path(SPEC_FOLDERS.made(prefix="installer-keep-commit-"))
        record = InstallRecord(InstallTarget(IdeLayout("Claude"), folder))
        record.commit = _EARLIER
        record.save()
        adding = InstallRecord(InstallTarget(IdeLayout("Claude"), folder))
        adding.keep_existing()
        adding.save()
        expect(InstallRecord(InstallTarget(IdeLayout("Claude"), folder)).saved["commit"]).to(equal(_EARLIER))
        shutil.rmtree(folder, ignore_errors=True)

