"""One fidelity a validate call checks: the format it checks, the files of that format and of the others, and the
report it saves."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.declared_outputs import DeclaredFile
from harness.guidance.guidance import FidelityGuidance
from space.session.area_files import AreaFiles

if TYPE_CHECKING:
    from space.session.session import Session
    from space.session.validation.validation_report import ValidationReport


class CheckedFidelity:
    """One fidelity a validate call checks, at the format it checks: read once, so another call changing the
    fidelity's format mid-way never changes which files this call checks. Validate checks one format of each fidelity,
    so the declared files of its other formats are left out of the report: the formats mirror each other, and judging
    both reports every finding twice. What the fidelity has written follows the session's areas, unless the call names
    files or asks for the whole (in_areas). Graph node files are named from the session's root, so every path is kept that way here too."""

    def __init__(self, session: Session, fidelity: FidelityGuidance, in_areas: bool = True) -> None:
        self._session = session
        self._fidelity = fidelity
        self._format = fidelity.format
        self._in_areas = in_areas

    @property
    def fidelity(self) -> FidelityGuidance:
        return self._fidelity

    @property
    def format(self) -> str:
        return self._format

    @cached_property
    def _areas(self) -> AreaFiles:
        """The files the session's areas hold, read once a call checks what the fidelity has written; every file when it
        checks them outside the areas too, or while no area holds anything."""
        return self._session.filter.area_files if self._in_areas else AreaFiles.whole()

    @property
    def follows_areas(self) -> bool:
        """Whether what the call checks of the fidelity's written files is narrowed to the session's areas."""
        return self._in_areas and bool(self._session.filter.shown_areas)

    @cached_property
    def report(self) -> ValidationReport:
        """The report this call saves for the fidelity, claimed in the session on first read: the call claims it once it
        has refused any path that is not there, and before it builds the graph, so the graph can be built beside it."""
        return self._fidelity.session_output.validation_reports.new()

    @cached_property
    def checked_files(self) -> set[str]:
        """The declared files of the format the call checks."""
        return self._declared_files(in_checked_format=True)

    @cached_property
    def other_format_files(self) -> set[str]:
        """The declared files of every format the call does not check."""
        return self._declared_files(in_checked_format=False)

    @property
    def written_folders(self) -> list[str]:
        """The folders holding the files the fidelity has written: each file the session's knowledge graph placed at the
        fidelity from the nodes it read there, whatever format, and each its declared pattern in the checked format
        finds that the graph placed nowhere (``WrittenFiles.every_file``). The folder, not the file, because a story
        map's stories keep their scenarios in files beside it; a folder inside another listed one is left out, as
        checking the outer one reads it. Before the graph has read anything of the fidelity and while no pattern finds
        a file, as for code declared as a folder per module, the folders its declared paths name are checked, so the
        graph a validate builds reads what the fidelity wrote. Once the session has areas, each folder is narrowed to what
        of it they hold that is still there."""
        repo = self._session.repo
        held = {repo.root / path for folder in self._outermost_folders() for path in self._areas.within(repo.path_from_top(folder))}
        return sorted(str(path) for path in held if path.exists())

    def _outermost_folders(self) -> list[Path]:
        """Each folder under the session's roots holding what the fidelity has written, that no other of them holds."""
        written = self._fidelity.session_output.written
        files = [*written.placed(), *written.every_file(self._format)]
        folders = {file.parent for file in files} or self._declared_folders()
        kept = [folder for folder in folders if folder.exists() and self._session.session_files.in_root(folder)]
        return [folder for folder in kept if not any(other in folder.parents for other in kept)]

    def _declared_folders(self) -> set[Path]:
        """The folders holding what the fidelity declares in its checked format, waiting on the graph to read it."""
        declared = self._output_paths.get(self._format, [])
        return {path.parent if path.is_file() else path for named in declared for path in self._written_at(named) if path.exists()}

    def is_named_only_in_other_formats(self, named: list[str]) -> bool:
        """Whether the paths a call names (named, from the session's root) hold declared files of the fidelity's other
        formats and none of the format it checks: the call then checks what the fidelity has written, as it does when
        it lists the fidelity alone."""
        return any(path in self.other_format_files for path in named) and not any(path in self.checked_files for path in named)

    def judged_files(self, edited: list[str]) -> str:
        """The checked format and its files: the files the call names (edited) when it names any, else those of the
        session's areas it has written, else, with no areas, the ones the fidelity writes in that format."""
        return f"{self._format}: {', '.join(edited or self._written_in_format())}"

    def _written_in_format(self) -> list[str]:
        if not self.follows_areas:
            return self._output_paths.get(self._format, [])
        return [self._session.repo.path_from_top(path) for path in self.written_folders]

    @property
    def _output_paths(self) -> dict[str, list[str]]:
        return self._fidelity.session_output.written.output_paths()

    def _declared_files(self, in_checked_format: bool) -> set[str]:
        """The declared files of the format validate checks (in_checked_format), or of every format it does not check,
        as graph node files record them. A declared path that names no one file is left out."""
        session = self._session
        declared = [
            session.paths.path_named(path)
            for format, paths in self._output_paths.items()
            if (format == self._format) == in_checked_format
            for path in paths
            if DeclaredFile(path).names_one_path
        ]
        return {session.session_files.from_root(path) for path in declared if path.exists() and session.session_files.in_root(path)}

    def _written_at(self, declared: str) -> list[Path]:
        """Where a declared path is written: the path itself, or, for one with a named part, such as ``src/{module}/``,
        each folder that part can name, which are the folders in the folder above it. A folder whose name opens with a
        dot holds no written output, such as ``.git`` or ``.sessions``."""
        above, named_part, _ = declared.partition("{")
        if not named_part:
            return [self._session.paths.path_named(declared)]
        path = self._session.paths.path_named(above)
        if not above.endswith("/"):
            # The named part is in a file's name, so the files are in the folder itself.
            return [path.parent]
        if not path.is_dir():
            return []
        return [folder for folder in sorted(path.iterdir()) if folder.is_dir() and not folder.name.startswith(".")]
