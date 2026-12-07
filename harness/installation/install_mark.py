"""InstallMark - the line every file an install writes ends with; EarlierCatalogues - where earlier CDD catalogues put
the files this one publishes, for files written before installs were marked; RepositoryModuleFolders - the module
folders of the CDD repository, now and in its history, as an install names them. Together they let a later install or a
clean remove only files it can prove CDD wrote, and never a file a person wrote, wherever it sits."""
from __future__ import annotations

import subprocess
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import Iterable, Protocol

from harness.annotations.name import Name
from harness.installation.repository_toolsets import RepositoryToolsets


class InstallMark:  # id:cl-j6jv02
    """The installer's mark on the files it writes."""

    LINE = "<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->"

    @classmethod
    def on(cls, text: str) -> str:
        """text with the mark as its last line."""
        return f"{text.rstrip()}\n\n{cls.LINE}\n" if text.strip() else f"{cls.LINE}\n"

    @classmethod
    def is_on(cls, file: Path) -> bool:
        """Whether file ends with the mark, as every file an install writes does."""
        try:
            return file.read_text(encoding="utf-8").rstrip().endswith(cls.LINE)
        except (OSError, UnicodeDecodeError):
            return False


class ModuleFolders(Protocol):
    """The module folders of a repository as an install names them, such as ``harness/agent-tools``."""

    @property
    def nested(self) -> frozenset[str]: ...


class RepositoryModuleFolders:  # id:cl-h6cz6x
    """The folders of the CDD repository that hold or once held Python modules, kebab-cased as an install names the
    folder a toolset publishes from (``harness/agent_tools`` is ``harness/agent-tools``, and ``cdd_guidance/`` is left
    off). Its git history holds the folders a toolset moved out of, such as ``harness/installer``; a checkout without
    history answers the folders it holds now."""

    def __init__(self, repo: Path) -> None:
        self._repo = Path(repo)

    @cached_property
    def nested(self) -> frozenset[str]:
        files = self._git("ls-files", "*.py") + self._git(
            "log", "--no-renames", "--diff-filter=D", "--format=", "--name-only", "--", "*.py"
        )
        return frozenset(self._install_folder(PurePosixPath(file).parent) for file in files if "/" in file)

    def _git(self, *args: str) -> list[str]:
        try:
            done = subprocess.run(
                ["git", "-C", str(self._repo), *args], capture_output=True, text=True, encoding="utf-8", check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return []
        return [line for line in done.stdout.splitlines() if line.strip()]

    @staticmethod
    def _install_folder(folder: PurePosixPath) -> str:
        parts = folder.parts
        if parts[:1] == (RepositoryToolsets.GUIDANCE_FOLDER,):
            parts = parts[1:]
        return "/".join(Name(part).kebab for part in parts)


class EarlierCatalogues:  # id:cl-wa5b1v
    """Where earlier CDD catalogues put the files this catalogue publishes. A toolset that moved to another module
    publishes the same file under the new module's folder, so a file named as a file the install wrote, in the same
    channel, under the folder of a module the repository holds or held, is the one an earlier catalogue published
    there. The module folders are read only for a file named as one the install wrote, so a person's own files cost no
    read."""

    def __init__(self, modules: ModuleFolders) -> None:
        self._modules = modules

    @classmethod
    def of(cls, repo: Path) -> EarlierCatalogues:
        return cls(RepositoryModuleFolders(repo))

    def proves_written_by_cdd(self, file: Path, relative: str, listed: Iterable[str]) -> bool:
        """Whether file, at relative in the IDE folder, is one CDD wrote: it carries the mark, or an earlier catalogue
        published it where it sits, beside listed, the files the last install wrote."""
        if InstallMark.is_on(file):
            return True
        return self._published_earlier(PurePosixPath(relative), [PurePosixPath(each) for each in listed])

    def _published_earlier(self, path: PurePosixPath, listed: list[PurePosixPath]) -> bool:
        if len(path.parts) < 3:
            return False
        if path.parts[0] == "skills":
            return self._skill_published_earlier(path.parts[1], listed)
        named_alike = any(each.parts[0] == path.parts[0] and each.name == path.name and each != path for each in listed)
        return named_alike and "/".join(path.parts[1:-1]) in self._nested

    def _skill_published_earlier(self, folder: str, listed: list[PurePosixPath]) -> bool:
        """A skill's folder is its module's folder joined by dashes, then the skill's own name: the skill is an earlier
        catalogue's when a skill the install wrote ends with the same own name and the rest is a module's folder."""
        for each in listed:
            if each.parts[0] != "skills" or len(each.parts) < 3 or each.parts[1] == folder:
                continue
            words = each.parts[1].split("-")
            for start in range(1, len(words)):
                own_name = "-".join(words[start:])
                if folder.endswith(f"-{own_name}") and folder[: -len(own_name) - 1] in self._flat:
                    return True
        return False

    @cached_property
    def _nested(self) -> frozenset[str]:
        return self._modules.nested

    @cached_property
    def _flat(self) -> frozenset[str]:
        """The module folders as a skill folder joins them, ``harness-agent-tools`` for ``harness/agent-tools``."""
        return frozenset(folder.replace("/", "-") for folder in self._nested)
