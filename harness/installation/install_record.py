"""InstallRecord - the file an IDE folder keeps of what the install into it wrote, so the next install or a clean can
remove it; SetAside, the last install's files an install in place of it holds until it succeeds; and LastInstall, the
folder a checkout last installed into."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from harness.installation.ide_layout import IdeLayout
from harness.installation.install_diagnostics import InstallDiagnostics
from harness.installation.install_target import InstallTarget, is_temporary
from harness.installation.json_file import JsonFile, JsonFileUnreadable

# The folders a skill, rule, command, prompt, or agent file sits under; cleaning stops emptying parents at them.
_CHANNEL_FOLDERS = ("skills", "rules", "commands", "prompts", "agents")
# Files an install updates in place and keeps across a clean: the MCP config and the diagnostics history.
_KEPT_FILES = frozenset({IdeLayout.MCP_CONFIG_NAME, InstallDiagnostics.NAME})
_INSTALLED_FILES = "installed_files"
_COMMIT = "commit"


def _namespace_of(relative: str) -> tuple[str, str] | None:
    """The channel folder and namespace a file an install writes sits in, such as ``("commands", "harness")`` for
    ``commands/harness/release/release.md`` or ``("skills", "harness")`` for ``skills/harness-diagnostics-release/SKILL.md``:
    the first part of the folder below the channel folder, up to its first dash. A file straight in a channel folder,
    such as a standing rule, or outside every channel folder, has none."""
    parts = PurePosixPath(relative).parts
    if len(parts) < 3 or parts[0] not in _CHANNEL_FOLDERS:
        return None
    return parts[0], parts[1].split("-")[0]


class InstallRecordUnreadable(JsonFileUnreadable):
    """The install record is not the JSON it should be. Without it a clean cannot tell which files the last install
    wrote, so the install stops rather than overwrite the record and leave those files behind."""

    def message(self, path: Path, cause: Exception) -> str:
        return (
            f"{path} is not a readable install record ({cause}); remove the files it lists by hand, or delete it and "
            "install again"
        )


class InstallRecord:
    """``.install-state.json`` in the IDE folder an install writes into: the IDE, the folder's whole path, and every
    file the install wrote, relative to the folder. Each folder keeps its own, so an install into another folder leaves
    this one's files known. It is saved as each file is written, so an install stopped halfway still lists what it
    wrote; a clean removes those files and the folders they leave empty."""

    NAME = ".install-state.json"

    def __init__(self, target: InstallTarget) -> None:
        self.folder = target.path
        self.ide = target.layout.ide
        self.path = self.folder / self.NAME
        self._file = JsonFile(self.path, InstallRecordUnreadable)
        self.installed_files: list[str] = []
        self.commit = ""
        """The commit of the repository the last full install into the folder wrote its files from; empty before one."""

    @property
    def saved(self) -> dict[str, Any]:
        """What the file holds; empty before the first install into the folder."""
        return self._file.read()

    def written_from_another_commit_than(self, commit: str) -> str | None:
        """The commit the folder's files were written from, empty when the record keeps none, if it is not commit;
        none when it is, or when nothing was installed into the folder."""
        saved = self.saved
        if not saved:
            return None
        written_from = saved.get(_COMMIT, "")
        return None if written_from == commit else written_from

    def track(self, written: Path) -> None:
        """Add written, a file the install wrote under the folder, and save, so the file is known from now on."""
        try:
            relative = written.resolve().relative_to(self.folder.resolve()).as_posix()
        except ValueError:
            return
        if relative not in self.installed_files:
            self.installed_files.append(relative)
            self.save()

    def forget(self, relative: str) -> None:
        """Drop relative, a file the install removed again, and save."""
        if relative in self.installed_files:
            self.installed_files.remove(relative)
            self.save()

    def keep_existing(self) -> None:
        """Start from the files the saved record lists that are still in the folder, for an install that adds to it."""
        saved = self.saved
        self.installed_files = [relative for relative in saved.get(_INSTALLED_FILES, []) if (self.folder / relative).is_file()]
        self.commit = saved.get(_COMMIT, "")

    def adopt(self, installed_files: list[str]) -> None:
        """Take installed_files as what the last install into the folder wrote, and save: the list an earlier CDD kept
        for this folder outside it."""
        self.installed_files = list(installed_files)
        self.save()

    def save(self) -> None:
        self._file.write({"ide": self.ide, "path": str(self.folder), _COMMIT: self.commit, _INSTALLED_FILES: self.installed_files})

    def remove_installed(self) -> list[str]:
        """Remove every file the saved record lists, and the folders that leaves empty; answer what was removed. A
        folder nothing was installed into has no record, and nothing is removed or written."""
        set_aside = self.set_aside()
        set_aside.discard()
        return set_aside.files

    def remove_strays(self) -> list[str]:
        """Remove every file under a namespace the saved record's files are in that the record does not list, and the
        folders that leaves empty; answer what was removed. An install before the record kept every file, or one that
        renamed a command, left such files behind, and the IDE still offers them beside the ones that replaced them. A
        project's own files in a namespace no install writes, and files straight in a channel folder, are kept."""
        listed = set(self.saved.get(_INSTALLED_FILES, []))
        namespaces = {namespace for namespace in map(_namespace_of, listed) if namespace is not None}
        removed = []
        for channel in sorted({channel for channel, _ in namespaces}):
            for file in sorted((self.folder / channel).rglob("*")):
                relative = file.relative_to(self.folder).as_posix()
                if file.is_file() and relative not in listed and _namespace_of(relative) in namespaces:
                    file.unlink()
                    self.prune_empty_parents(file)
                    removed.append(relative)
        return removed

    def set_aside(self) -> SetAside:
        """Move every file the saved record lists out of the folder, into a holding folder of its own, and empty the
        record; answer what was set aside, so an install in place of the last one can put it back when it fails and let
        it go once it succeeded. A folder nothing was installed into has no record, and nothing is moved or written."""
        saved = self.saved
        set_aside = SetAside(self)
        for relative in saved.get(_INSTALLED_FILES, []):
            target = self.folder / relative
            if Path(relative).name in _KEPT_FILES or not target.is_file():
                continue
            set_aside.take(relative)
            self.prune_empty_parents(target)
        self.installed_files = []
        if saved:
            self.save()
        return set_aside

    def prune_empty_parents(self, removed: Path) -> None:
        """Remove the folders above removed that it left empty, up to its channel folder."""
        stop_at = {self.folder / name for name in _CHANNEL_FOLDERS}
        parent = removed.parent
        while parent not in stop_at and parent != self.folder:
            if not parent.is_dir() or any(parent.iterdir()):
                return
            try:
                parent.rmdir()
            except OSError:
                return
            parent = parent.parent

    def prune_empty_skill_folders(self) -> None:
        skills = self.folder / "skills"
        if not skills.is_dir():
            return
        for dirpath, _dirnames, _filenames in os.walk(skills, topdown=False):
            candidate = Path(dirpath)
            if candidate != skills and not any(candidate.iterdir()):
                self._remove_empty_folder(candidate)

    def _remove_empty_folder(self, folder: Path) -> None:
        """A running Claude Code watches its skills folders, so Windows refuses to remove one it holds open; the empty
        folder stays until the next install."""
        try:
            folder.rmdir()
        except PermissionError:
            return


class SetAside:
    """The files of the last install that an install in place of it moved out of the IDE folder before writing its own:
    put back when that install fails, so a failure never takes a working install away, and let go once it succeeded."""

    def __init__(self, record: InstallRecord) -> None:
        self._record = record
        self._holding: Path | None = None
        self.files: list[str] = []
        """Each file set aside, relative to the folder, in the order the record listed it."""

    def take(self, relative: str) -> None:
        """Move relative, a file the record lists, out of the folder into the holding folder."""
        if self._holding is None:
            self._holding = Path(tempfile.mkdtemp(prefix="cdd-install-set-aside-"))
        held = self._holding / relative
        held.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self._record.folder / relative), str(held))
        self.files.append(relative)

    def put_back(self) -> None:
        """Put every file set aside back where it was, over any the failed install wrote there, and list them in the
        record again beside what that install recorded, so the next install still removes them."""
        record = self._record
        for relative in self.files:
            target = record.folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.unlink(missing_ok=True)
            shutil.move(str(self._held(relative)), str(target))
        record.installed_files = [*self.files, *(relative for relative in record.installed_files if relative not in self.files)]
        record.save()
        self._let_go_of_holding()

    def discard(self) -> None:
        """Delete the files set aside, for good."""
        self._let_go_of_holding()

    def _held(self, relative: str) -> Path:
        assert self._holding is not None
        return self._holding / relative

    def _let_go_of_holding(self) -> None:
        if self._holding is not None:
            shutil.rmtree(self._holding, ignore_errors=True)
            self._holding = None


class LastInstall:
    """The IDE and folder a checkout last installed into, kept in one file beside the installer: an install or a clean
    that names neither goes there. It lists no files; each folder's *InstallRecord* does. An install into a temporary
    folder is not remembered, so a spec's install never replaces the person's."""

    def __init__(self, path: Path) -> None:
        self._file = JsonFile(path, InstallRecordUnreadable)

    @property
    def saved(self) -> dict[str, Any]:
        """The ``ide`` and ``path`` of the last install; empty before the first."""
        return self._file.read()

    @property
    def ide(self) -> str | None:
        """The IDE of the last install; none before the first."""
        return self.saved.get("ide")

    @property
    def folder(self) -> str | None:
        """The folder the last install wrote into, as it was saved; none before the first."""
        return self.saved.get("path")

    def target_in(self, repo: Path, dev_lane: bool = False) -> InstallTarget:
        """Where a plain install of repo goes: the folder last installed into, while it is there, not a temporary one,
        and in repo's own project; else repo's own IDE folder that keeps an install record, the one installed into
        last; else repo's folder for the default IDE. A chat in another project installs into that project's folder for
        that project's IDE, and neither says anything about the checkout's own."""
        folder = Path(self.folder) if self.folder else None
        if folder is not None and folder.exists() and not is_temporary(folder) and folder.resolve().parent == repo.resolve():
            return InstallTarget(IdeLayout(self.ide or IdeLayout.DEFAULT_IDE), folder, dev_lane)
        recorded = [layout for layout in IdeLayout.every() if (repo / layout.folder_name / InstallRecord.NAME).is_file()]
        layout = max(recorded, key=lambda each: (repo / each.folder_name / InstallRecord.NAME).stat().st_mtime, default=None)
        layout = layout or IdeLayout(IdeLayout.DEFAULT_IDE)
        return InstallTarget(layout, repo / layout.folder_name, dev_lane)

    def remember(self, target: InstallTarget) -> None:
        """Keep target as the folder last installed into, unless it is a temporary one."""
        if not target.is_temporary:
            self._file.write({"ide": target.layout.ide, "path": str(target.path)})

    def hand_over_to(self, record: InstallRecord) -> None:
        """Give record the files this file lists for its folder, while that folder keeps no record of its own. A CDD
        before each folder kept its own record listed the last install's files here; without them the first clean by
        this CDD would leave that install's renamed or deleted files in the folder for good."""
        saved = self.saved
        if _INSTALLED_FILES not in saved or record.path.exists() or not record.folder.is_dir():
            return
        if Path(str(saved.get("path", ""))).resolve() == record.folder.resolve():
            record.adopt(saved[_INSTALLED_FILES])
