"""The record an IDE folder keeps of what the install into it wrote, read by the next install and by clean; and the
folder a checkout last installed into."""
import json
import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.ide_layout import IdeLayout
from harness.installation.install_record import InstallRecord, InstallRecordUnreadable, LastInstall
from harness.installation.install_target import InstallTarget

_SKILL = "skills/generate/SKILL.md"


def _written_skill(folder: Path) -> Path:
    written = folder / _SKILL
    written.parent.mkdir(parents=True)
    written.write_text("skill\n", encoding="utf-8")
    return written


def _file_in(folder: Path, relative: str) -> Path:
    """A file at relative in folder, written as an install or a person would."""
    written = folder / relative
    written.parent.mkdir(parents=True, exist_ok=True)
    written.write_text(relative, encoding="utf-8")
    return written


def _record_of(folder: Path, ide: str = "Cursor") -> InstallRecord:
    return InstallRecord(InstallTarget(IdeLayout(ide), folder))


with description("an install record") as self:
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="install-record-"))
        self.folder = self.project / ".cursor"
        self.written = _written_skill(self.folder)
        self.record = _record_of(self.folder)

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    with context("of an install that has written one file and not yet finished"):
        with before.each:
            self.record.track(self.written)
            self.saved = json.loads((self.folder / InstallRecord.NAME).read_text(encoding="utf-8"))

        with it("should already list the file in the folder's own record, so a stopped install's files stay known"):
            expect(self.saved["installed_files"]).to(equal([_SKILL]))

        with it("should name the folder by its whole path"):
            expect(self.saved["path"]).to(equal(str(self.folder.absolute())))

        with it("should name the IDE the install is for"):
            expect(self.saved["ide"]).to(equal("Cursor"))

    with context("that lists a file the last install wrote"):
        with before.each:
            self.record.track(self.written)
            self.removed = _record_of(self.folder).remove_installed()

        with it("should remove the file on clean"):
            expect(self.written.is_file()).to(equal(False))

        with it("should answer the file it removed"):
            expect(self.removed).to(equal([_SKILL]))

        with it("should remove the folder the file leaves empty"):
            expect(self.written.parent.is_dir()).to(equal(False))

        with it("should list nothing afterwards"):
            expect(_record_of(self.folder).saved["installed_files"]).to(equal([]))

    with context("whose folder holds a command an older install wrote and never listed, beside the commands it lists"):
        with before.each:
            self.folder = self.project / ".claude"
            self.listed = _file_in(self.folder, "commands/harness/release/release.md")
            self.stray = _file_in(self.folder, "commands/harness/diagnostics/release.md")
            self.stray_skill = _file_in(self.folder, "skills/harness-old-name/SKILL.md")
            self.own_command = _file_in(self.folder, "commands/mine/deploy.md")
            self.own_rule = _file_in(self.folder, "rules/team-rule.md")
            record = _record_of(self.folder, "Claude")
            for written in (self.listed, _file_in(self.folder, "skills/harness-diagnostics-release/SKILL.md")):
                record.track(written)
            self.removed = _record_of(self.folder, "Claude").remove_strays()

        with it("should remove the command under a namespace its listed files are in, though the record does not list it"):
            expect(self.stray.is_file()).to(equal(False))

        with it("should remove a skill under such a namespace too, so no renamed skill outlives its rename"):
            expect(self.stray_skill.is_file()).to(equal(False))

        with it("should answer what it removed"):
            expect(sorted(self.removed)).to(equal(["commands/harness/diagnostics/release.md", "skills/harness-old-name/SKILL.md"]))

        with it("should keep the files it lists, for the clean or the next install to handle"):
            expect(self.listed.is_file()).to(equal(True))

        with it("should keep the project's own command under a namespace no install writes"):
            expect(self.own_command.is_file()).to(equal(True))

        with it("should keep a rule written straight into the rules folder, which is in no namespace"):
            expect(self.own_rule.is_file()).to(equal(True))

    with context("with another folder installed into after it"):
        with before.each:
            self.record.track(self.written)
            self.other = self.project / ".claude"
            _record_of(self.other, "Claude").track(_written_skill(self.other))

        with it("should still remove its own file on clean"):
            expect(_record_of(self.folder).remove_installed()).to(equal([_SKILL]))

        with it("should leave the other folder's file"):
            _record_of(self.folder).remove_installed()
            expect((self.other / _SKILL).is_file()).to(equal(True))

    with context("of a folder nothing was installed into"):
        with it("should remove nothing"):
            expect(self.record.remove_installed()).to(equal([]))

        with it("should write no record into the folder"):
            self.record.remove_installed()
            expect((self.folder / InstallRecord.NAME).exists()).to(equal(False))

    with context("of an install that adds to the last one"):
        with before.each:
            self.record.track(self.written)
            self.added = _record_of(self.folder)
            self.added.keep_existing()

        with it("should start from the files the last install wrote that are still there"):
            expect(self.added.installed_files).to(equal([_SKILL]))

        with it("should drop a file it is told to forget"):
            self.added.forget(_SKILL)
            expect(_record_of(self.folder).saved["installed_files"]).to(equal([]))

    with context("that is not JSON"):
        with before.each:
            self.record.path.write_text('{"installed_files": ["skills/generate/SKILL.md"', encoding="utf-8")

        with it("should refuse to clean"):
            expect(lambda: self.record.remove_installed()).to(raise_error(InstallRecordUnreadable))

        with it("should keep the file it lists"):
            try:
                self.record.remove_installed()
            except InstallRecordUnreadable:
                pass
            expect(self.written.is_file()).to(equal(True))

        with it("should name the record in its failure"):
            try:
                self.record.remove_installed()
            except InstallRecordUnreadable as failure:
                expect(str(failure)).to(contain(InstallRecord.NAME))

        with it("should refuse to start an install that adds to it"):
            expect(lambda: self.record.keep_existing()).to(raise_error(InstallRecordUnreadable))


with description("the folder a checkout last installed into") as self:
    with before.each:
        self.kept = Path(tempfile.mkdtemp(prefix="last-install-"))
        self.last = LastInstall(self.kept / InstallRecord.NAME)
        # A project's own folder, outside the temporary folder; nothing is written into it.
        self.project_folder = Path.home() / ".claude-of-no-such-project"

    with after.each:
        shutil.rmtree(self.kept, ignore_errors=True)

    with context("before any install"):
        with it("should be none"):
            expect(self.last.saved).to(equal({}))

    with context("after an install into a project's own folder"):
        with before.each:
            self.last.remember(InstallTarget(IdeLayout("Claude"), self.project_folder))

        with it("should be that folder, for that IDE"):
            expect(self.last.saved).to(equal({"ide": "Claude", "path": str(self.project_folder)}))

    with context("after an install into a temporary folder, as a spec's is"):
        with before.each:
            self.last.remember(InstallTarget(IdeLayout("Claude"), self.kept / ".claude"))

        with it("should stay as it was, so a spec's install never replaces the person's"):
            expect(self.last.saved).to(equal({}))

    with context("written by a CDD that listed the last install's files here, not in the folder"):
        with before.each:
            self.folder = self.kept / ".cursor"
            _written_skill(self.folder)
            earlier = {"ide": "Cursor", "path": str(self.folder), "installed_files": [_SKILL]}
            (self.kept / InstallRecord.NAME).write_text(json.dumps(earlier), encoding="utf-8")

        with it("should hand that folder's record the files, so its next clean removes them"):
            record = _record_of(self.folder)
            self.last.hand_over_to(record)
            expect(record.remove_installed()).to(equal([_SKILL]))

        with it("should hand nothing to the record of another folder"):
            other = _record_of(self.kept / ".claude", "Claude")
            self.last.hand_over_to(other)
            expect(other.saved).to(equal({}))

        with it("should hand nothing to a folder that keeps a record of its own already"):
            record = _record_of(self.folder)
            record.save()
            self.last.hand_over_to(record)
            expect(record.saved["installed_files"]).to(equal([]))


with description("the folder a plain install goes to") as self:
    with before.each:
        self.kept = Path(tempfile.mkdtemp(prefix="last-install-"))
        self.last = LastInstall(self.kept / InstallRecord.NAME)
        # The checkout and another project, outside the temporary folder, as a person's are; created and removed here.
        self.sandbox = Path.home() / f".cdd-last-install-spec-{self.kept.name}"
        self.checkout = self.sandbox / "cdd"
        self.other_project = self.sandbox / "other-project"
        self.checkout.mkdir(parents=True)
        self.other_project.mkdir()

    with after.each:
        shutil.rmtree(self.kept, ignore_errors=True)
        shutil.rmtree(self.sandbox, ignore_errors=True)

    def _install_into(self, ide: str, folder: Path) -> None:
        """An install of the checkout into folder for ide: its record in the folder, and the folder remembered."""
        target = InstallTarget(IdeLayout(ide), folder)
        InstallRecord(target).save()
        self.last.remember(target)

    with context("before any install"):
        with it("should be the checkout's own folder for the default IDE"):
            expect(self.last.target_in(self.checkout).path).to(equal(self.checkout / IdeLayout(IdeLayout.DEFAULT_IDE).folder_name))

    with context("after an install into the checkout's own folder"):
        with before.each:
            self._install_into("Claude", self.checkout / ".claude")

        with it("should be that folder"):
            expect(self.last.target_in(self.checkout).path).to(equal(self.checkout / ".claude"))

        with it("should be for its IDE"):
            expect(self.last.target_in(self.checkout).layout.ide).to(equal("Claude"))

    with context("after the checkout's own install for Claude, then an install into another project for Cursor"):
        with before.each:
            self._install_into("Claude", self.checkout / ".claude")
            self._install_into("Cursor", self.other_project / ".cursor")

        with it("should be the checkout's own folder, not the other project's"):
            expect(self.last.target_in(self.checkout).path).to(equal(self.checkout / ".claude"))

        with it("should be for the IDE the checkout was installed for, not the other project's"):
            expect(self.last.target_in(self.checkout).layout.ide).to(equal("Claude"))

    with context("after only an install into another project for Claude"):
        with before.each:
            self._install_into("Claude", self.other_project / ".claude")

        with it("should be the checkout's own folder for the default IDE, since the other project's IDE says nothing about the checkout"):
            expect(self.last.target_in(self.checkout).path).to(equal(self.checkout / IdeLayout(IdeLayout.DEFAULT_IDE).folder_name))
