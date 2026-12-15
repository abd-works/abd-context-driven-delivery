"""The install record of a folder installed in full, after a switch of the served code writes the language adapters
into it from the whole repository: heavy, since it reads every toolset of the repository."""
import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

import harness.hooks  # noqa: F401 - registers the hook installation with the Installer, as the script does
import harness.mcp.mcp_server  # noqa: F401 - registers the MCP server's installation with the Installer
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_record import InstallRecord, LastInstall
from harness.installation.install_target import InstallTarget
from harness.installation.installer import Installer
from harness.installation.repository_toolsets import RepositoryToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO = Path(__file__).resolve().parents[2]
_EARLIER = "1" * 40


def _repository_at(self, commit: str) -> None:
    """A repository whose checkout has commit out, read from its .git files as git keeps them."""
    (self.repo / ".git").mkdir(parents=True, exist_ok=True)
    (self.repo / ".git" / "HEAD").write_text(f"{commit}\n", encoding="utf-8")


def _written_skill_in(folder: Path) -> Path:
    """One skill a last install wrote into folder."""
    skill = folder / "skills" / "old-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("the last install's skill", encoding="utf-8")
    return skill


with description("the language adapters a switch of the served code writes into a folder installed in full"):
    with before.each:
        self.sandbox = Path(SPEC_FOLDERS.made(prefix="installer-adapters-"))
        self.repo = self.sandbox / "cdd"
        self.folder = self.repo / ".claude"
        self.folder.mkdir(parents=True)
        _repository_at(self, _EARLIER)
        self.installer = Installer(InstallTarget(IdeLayout("Claude"), self.folder), RepositoryToolsets(self.repo), LastInstall(self.sandbox / InstallRecord.NAME))
        self.skill = _written_skill_in(self.folder)
        self.installer.record.track(self.skill)
        self.installer.record.commit = _EARLIER
        self.installer.record.save()
        switched = Installer(InstallTarget(IdeLayout("Claude"), self.folder), RepositoryToolsets(_REPO), LastInstall(self.sandbox / InstallRecord.NAME))
        switched.write_language_adapters()

    with after.each:
        shutil.rmtree(self.sandbox, ignore_errors=True)

    with it("should keep the files the full install wrote in the folder's record, so the next clean removes them"):
        expect(InstallRecord(self.installer.target).saved["installed_files"]).to(contain("skills/old-skill/SKILL.md"))

    with it("should keep the commit the full install wrote from, so the switch can say the folder is stale"):
        expect(InstallRecord(self.installer.target).saved["commit"]).to(equal(_EARLIER))
