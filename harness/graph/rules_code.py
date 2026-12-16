"""RulesCode. What the results of a graph's rules were made by: the version of each file of the rules' code, which is
what the commit that last changed it left, or new while it has changes not committed, and what the project chose for
them. A result another code made is no answer, so a check runs the rules again over a saved graph that keeps another
(*WholeCheck*), while the graph as it was read stands."""

from __future__ import annotations

import hashlib
import os
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Callable, Iterator

from harness.installation.project_guidelines import PROJECT_GUIDELINES

_REPOSITORY = Path(__file__).resolve().parents[2]
_CODE_SUFFIXES = (".py", ".yaml")
_TEST_SUFFIXES = ("_spec.py", ".test.py")
_FOLDERS_LEFT_OUT = frozenset({"fixtures", "templates", "_examples", "node_modules", "__pycache__"})
# The packages whose answers the measures keep.
_MEASURING_PACKAGES = ("lizard", "radon")
# The folders of a practice that hold what its rules check and measure.
_RULE_FOLDERS = frozenset({"rules", "measures"})
# The version of a file with changes not committed, or that no commit holds: the person, 2026-12-16, "if it's
# uncommitted, then its version is 'new' until it's committed".
NEW = "new"


class CommittedFiles:
    """What git says of the files under a folder: each file's id as the commit that last changed it left it, unless it
    has changes not committed since. The person, 2026-12-16: "the version of a rule should come from the commit that
    last edited the rule". The id git keeps for the file in ``HEAD`` changes exactly at the commits that change the file,
    and one listing of ``HEAD`` answers it for every file in 0.2 s, where asking the log of each file took 6.9 s for
    this repository's guidance (card c40dd5ee40a3). A folder in no checkout has no file committed."""

    def versions_in(self, folder: Path) -> dict[str, str]:
        """Each committed file under folder, by its path from folder in posix form, with its id in ``HEAD``; a file
        changed, added or removed since, and not committed, is left out, so its version is ``NEW``."""
        prefix = self._git(folder, "rev-parse", "--show-prefix")
        if prefix is None:
            return {}
        listed = self._git(folder, "ls-tree", "-r", "HEAD") or ""
        versions = {line.split("\t", 1)[1]: line.split()[2] for line in listed.splitlines() if "\t" in line}
        changed = self._git(folder, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", ".") or ""
        for entry in filter(None, changed.split("\0")):
            versions.pop(entry[3:].removeprefix(prefix.strip()), None)
        return versions

    def _git(self, folder: Path, *arguments: str) -> str | None:
        """What git answers arguments in folder; none outside a checkout."""
        answer = subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, text=True, encoding="utf-8")
        return answer.stdout if answer.returncode == 0 else None


class RulesCode:
    """The code of the rules in folders, each file of it that holds says, by the version of each file (*CommittedFiles*).
    The helpers, measures and schemas a rule reads are in it, since a rule's result changes with each of them; specs are
    not."""

    def __init__(self, folders: tuple[Path, ...], holds: Callable[[Path], bool] = lambda _file: True, committed: CommittedFiles | None = None) -> None:
        self._folders = folders
        self._holds = holds
        self._committed = CommittedFiles() if committed is None else committed
        # The digest of each folder's code, worked out once: a process runs the code it loaded, whatever the disk says later.
        self._digests: dict[Path, str] = {}

    def with_choices_of(self, project: Path) -> str:
        """What the rules run over project are made by: this code and that of the project's own guidelines, the measuring
        packages' versions, and the limits, tools and guidelines its ``.context/config.json`` chooses, as it reads now."""
        guidelines = PROJECT_GUIDELINES.of(project)
        own = guidelines.folder
        made_by = hashlib.blake2b(guidelines.config.path.read_bytes() if guidelines.config.exists() else b"", digest_size=16)
        for package in _MEASURING_PACKAGES:
            made_by.update(f"{package} {self._version_of(package)}\n".encode())
        for folder in self._folders:
            made_by.update(self._digest_once(folder, self._holds).encode())
        if own is not None:
            made_by.update(self._digest_once(own.folder, lambda _file: True).encode())
        return made_by.hexdigest()

    def _digest_once(self, folder: Path, holds: Callable[[Path], bool]) -> str:
        if folder not in self._digests:
            self._digests[folder] = self._digest_of(folder, holds)
        return self._digests[folder]

    def _digest_of(self, folder: Path, holds: Callable[[Path], bool]) -> str:
        """The digest of the code in folder: each file's path from folder with its version."""
        versions = self._committed.versions_in(folder)
        digest = hashlib.blake2b(digest_size=16)
        for file in self._files_in(folder, holds):
            name = file.relative_to(folder).as_posix()
            digest.update(f"{name} {versions.get(name, NEW)}\n".encode())
        return digest.hexdigest()

    def _version_of(self, package: str) -> str:
        try:
            return version(package)
        except PackageNotFoundError:
            return "not installed"

    def _files_in(self, top: Path, holds: Callable[[Path], bool]) -> Iterator[Path]:
        for folder, inner, files in os.walk(top):
            inner[:] = sorted(name for name in inner if name not in _FOLDERS_LEFT_OUT and not name.startswith("."))
            yield from (Path(folder, name) for name in sorted(files) if name.endswith(_CODE_SUFFIXES) and not name.endswith(_TEST_SUFFIXES) and holds(Path(folder, name)))


class RulesOfPractices:
    """What each practice's own rules are made by, apart from the framework they read through: the code in its rules and
    measures folders and its schema and rules files, with those of each pattern and supplement that adds to it, so a
    commit to the framework, or to another practice's rules, runs none of its rules again, and a restart with the same
    rules runs none (card c40dd5ee40a3: every restart ran every rule, about 34 s, while one digest of the whole framework
    stood for them all). A fix in a reader or a helper outside those folders is not seen: what a check found before it
    is shown until the next check of the file, or a change of the file."""

    def __init__(self, folder: Path, committed: CommittedFiles | None = None) -> None:
        self._folder = folder
        self._committed = _CommittedOnce(CommittedFiles() if committed is None else committed)
        self._codes: dict[tuple[str, frozenset[str]], RulesCode] = {}

    def with_choices_of(self, project: Path, practice: str, practices: frozenset[str]) -> str:
        """What the rules of practice, one of practices by its key, run over project are made by (``RulesCode.with_choices_of``)."""
        key = (practice, practices)
        if key not in self._codes:
            others = practices - {practice}
            self._codes[key] = RulesCode((self._folder,), lambda file: self._is_rule(file) and self._practice_of(file) not in others, self._committed)
        return self._codes[key].with_choices_of(project)

    def _is_rule(self, file: Path) -> bool:
        return file.suffix == ".yaml" or not _RULE_FOLDERS.isdisjoint(file.relative_to(self._folder).parts)

    def _practice_of(self, file: Path) -> str:
        """The practice whose folder holds file, the nearest above it: a pattern's rules for Stories are in its own
        ``practices/stories``."""
        parts = file.relative_to(self._folder).parts
        at = max((index for index, part in enumerate(parts) if part == "practices"), default=len(parts))
        return parts[at + 1] if at + 1 < len(parts) else ""


class _CommittedOnce(CommittedFiles):
    """What git says of each folder, asked once for every practice's rules: a process runs the code it loaded."""

    def __init__(self, committed: CommittedFiles) -> None:
        self._committed = committed
        self._versions: dict[Path, dict[str, str]] = {}

    def versions_in(self, folder: Path) -> dict[str, str]:
        if folder not in self._versions:
            self._versions[folder] = self._committed.versions_in(folder)
        return self._versions[folder]


RULES_OF_PRACTICES = RulesOfPractices(_REPOSITORY / "cdd_guidance")
