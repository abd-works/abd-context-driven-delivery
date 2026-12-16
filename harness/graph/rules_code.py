"""RulesCode. What the results of a graph's rules were made by: the code the rules run and what the project chose for
them. A result another code made is no answer, so a whole check runs the rules again over a saved graph that keeps another
(*WholeCheck*), while the graph as it was read stands."""

from __future__ import annotations

import hashlib
import os
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Callable, Iterator

from harness.installation.project_guidelines import PROJECT_GUIDELINES
from harness.process.file_calls import bytes_read, hashed_into, stated

_REPOSITORY = Path(__file__).resolve().parents[2]
# Every rule reads helpers and measures across the whole framework: what one practice's rules import is nine tenths of it.
_CODE_FOLDERS = tuple(_REPOSITORY / name for name in ("harness", "cdd_guidance", "space"))
# A schema says which rules run on which nodes, so it is code here too.
_CODE_SUFFIXES = (".py", ".yaml")
_TEST_SUFFIXES = ("_spec.py", ".test.py")
_FOLDERS_LEFT_OUT = frozenset({"fixtures", "templates", "_examples", "node_modules", "__pycache__"})
# The packages whose answers the measures keep.
_MEASURING_PACKAGES = ("lizard", "radon")
# The folders of a practice that hold what its rules check and measure.
_RULE_FOLDERS = frozenset({"rules", "measures"})
# A file written this shortly before the code was loaded may have been loaded as it was before.
_LOADING_NS = 10_000_000_000


class RulesCode:
    """The code of the rules as this process loaded it, at loaded_ns, from folders. The helpers, measures and schemas a rule
    reads are in it, since a rule's result changes with each of them; specs are not."""

    def __init__(self, folders: tuple[Path, ...], loaded_ns: int, holds: Callable[[Path], bool] = lambda _file: True) -> None:
        self._folders = folders
        self._holds = holds
        self._loaded_ns = loaded_ns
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
        for folder in (*self._folders, *([] if own is None else [own.folder])):
            if folder not in self._digests:
                self._digests[folder] = self._digest_of(folder)
            made_by.update(self._digests[folder].encode())
        return made_by.hexdigest()

    def _digest_of(self, folder: Path) -> str:
        """The digest of the code in folder. Code changed on disk since this process loaded it is not what the process
        runs, and what it runs is nowhere to read any more, so its digest is one no other process gives: the next one
        runs the rules again."""
        digest = hashlib.blake2b(digest_size=16)
        for file in self._files_in(folder):
            if (stated(file) or file.stat()).st_mtime_ns > self._loaded_ns - _LOADING_NS:
                return f"loaded at {self._loaded_ns}"
            digest.update(file.as_posix().encode())
            held = bytes_read(file)
            hashed_into(digest, file.read_bytes() if held is None else held)
        return digest.hexdigest()

    def _version_of(self, package: str) -> str:
        try:
            return version(package)
        except PackageNotFoundError:
            return "not installed"

    def _files_in(self, top: Path) -> Iterator[Path]:
        for folder, inner, files in os.walk(top):
            inner[:] = sorted(name for name in inner if name not in _FOLDERS_LEFT_OUT and not name.startswith("."))
            yield from (Path(folder, name) for name in sorted(files) if name.endswith(_CODE_SUFFIXES) and not name.endswith(_TEST_SUFFIXES) and self._holds(Path(folder, name)))


RULES_CODE = RulesCode(_CODE_FOLDERS, time.time_ns())


class RulesOfPractices:
    """What each practice's own rules are made by, apart from the framework they read through: the code in its rules and
    measures folders and its schema and rules files, with those of each pattern and supplement that adds to it. *RulesCode*
    changes with any commit to the framework, so nothing a check found would be shown after a restart on this repository;
    this changes only with the practice's rules. A fix in a reader or a helper outside those folders is not seen: what a
    check found before it is shown until the next check of the file, or a change of the file."""

    def __init__(self, folder: Path, loaded_ns: int) -> None:
        self._folder = folder
        self._loaded_ns = loaded_ns
        self._codes: dict[str, RulesCode] = {}

    def with_choices_of(self, project: Path, practice: str, practices: frozenset[str]) -> str:
        """What the rules of practice, one of practices by its key, run over project are made by (``RulesCode.with_choices_of``)."""
        if practice not in self._codes:
            others = practices - {practice}
            self._codes[practice] = RulesCode((self._folder,), self._loaded_ns, lambda file: self._is_rule(file) and self._practice_of(file) not in others)
        return self._codes[practice].with_choices_of(project)

    def _is_rule(self, file: Path) -> bool:
        return file.suffix == ".yaml" or not _RULE_FOLDERS.isdisjoint(file.parts)

    def _practice_of(self, file: Path) -> str:
        """The practice whose folder holds file, the nearest above it: a pattern's rules for Stories are in its own
        ``practices/stories``."""
        parts = file.parts
        at = max((index for index, part in enumerate(parts) if part == "practices"), default=len(parts))
        return parts[at + 1] if at + 1 < len(parts) else ""


RULES_OF_PRACTICES = RulesOfPractices(_REPOSITORY / "cdd_guidance", time.time_ns())
