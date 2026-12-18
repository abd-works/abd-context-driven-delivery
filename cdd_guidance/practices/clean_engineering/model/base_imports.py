"""The imports a class's bases need in the code that declares it, written beside its edit of its bases
(``OoadClass.set_bases``): a base the code neither declares nor imports is imported from the one file of the project the
knowledge graph reads a class of that name from (card 88e7d1e8f98d: ooad-class.set_bases to WaitedLock on
harness/graph/change_log.py wrote `class EditTurn(WaitedLock):` and no import, so the module did not load)."""

from __future__ import annotations

import typing
from collections import Counter
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
from harness.graph.location import Location

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences


class BaseNotImportable(LookupError):
    """A base, or a member of a type, was given that the class's code cannot import: the graph reads a class of its name
    from more than one file of the project, or the file that gives it loads the class's own; nothing is written. It names
    the base and each file, so the caller can name another base or move one of the classes."""

    def __init__(self, oclass: "OoadClass", base: str, files: list[str], why: str, given: str = "base") -> None:
        super().__init__(f"{oclass.name} cannot be given the {given} {base}: {why}")
        self.base = base
        self.files = files


class BaseImports:
    """The imports oclass's bases need in format's code, its declaration at place there, or the file it was read from
    when none."""

    def __init__(self, oclass: "OoadClass", format: str, place: Optional[Location]) -> None:
        self._class = oclass
        self._format = format
        self._place = place
        node = oclass._graph_node
        self._file = place.file if place is not None else node.source.file
        self._root = Path(node.practice.reading.in_graph.source_root)
        self._path = self._root / self._file
        self._written = oclass._written_by(format)

    def modules_of(self, bases: list[str]) -> dict[str, str]:
        """The module each of bases the code has not yet is imported from, by its name (``needs_import``): the one file
        of the project other than this code the graph reads a class of that name from, else the module the project's
        files import it from, else `typing` (``_module_imported_elsewhere``); none for a builtin, nor in a format whose
        code writes no import. Refused when a base is declared in several files,
        or in one that loads this code as it is imported, so neither would load (*BaseNotImportable*)."""
        held = self._held()
        modules: dict[str, str] = {}
        for name in [each for each in dict.fromkeys(_bare(base) for base in bases) if self._written.needs_import(held, each, self._file)]:
            files = self._files_declaring(name)
            if len(files) > 1:
                raise BaseNotImportable(self._class, name, files, f"the project declares a class of that name in each of {', '.join(files)}, so no one import names it")
            if files:
                self._loads_nothing_back(name, files[0])
                modules[name] = self._imported_as(files[0])
            elif module := self._module_imported_elsewhere(name):
                modules[name] = module
        return modules

    def _module_imported_elsewhere(self, name: str) -> str:
        """The module most of the project's files that import name import it from, as the read of the code keeps them;
        `typing` for a name it has when none does, and none for any other (card 3558b4728417: ooad-class.set_bases to
        TypedDict wrote no import, since no file of the project declares it)."""
        suffix = PurePosixPath(self._file).suffix
        sources = Counter(source for file, references in self._references.imports_called(name).items() if file.endswith(suffix) for source, imported in references if imported == name)
        if sources:
            return sources.most_common(1)[0][0].replace("/", ".")
        return typing_module_of(name)

    def _imported_as(self, file: str) -> str:
        """The module this code imports file, another of the project, as: `shop.ledger` for `src/shop/ledger.py` where
        the project reads its modules from `src/` (*ImportRoots*)."""
        return self._written.import_module_of(file, self._references.import_roots.own_root_of(file, self._file))

    def _loads_nothing_back(self, base: str, file: str) -> None:
        """Refuse base when file, which declares it, loads this code as it is imported (*BaseNotImportable*)."""
        loads = self._written.loads(self._root)
        way = loads.way(file, self._file) if loads is not None else []
        if way:
            raise BaseNotImportable(self._class, base, way, f"{file}, which declares it, loads {self._file} ({', '.join(way)}), so neither file would load once {self._file} imports it")

    def written(self, modules: dict[str, str]) -> bool:
        """Write the import of each name of modules the code does not have yet, after its imports, every other line as
        it was; whether it was written."""
        if modules:
            self._rewritten(self._written.imports_put_in(self._held(), modules, self._file))
        return True

    def _rewritten(self, lines: list[str]) -> None:
        """Write lines as the whole code, the graph's nodes of the file moved with it (*CodeLines* ``rewrite_file``);
        nothing when they are its lines already."""
        if lines != self._held():
            texts = self._class.persisted_on.file_texts
            ending = texts.new_line(self._path)
            CodeLines(self._class._graph_node, texts, Location(self._file, 1, 1), self._written).rewrite_file("".join(f"{line}{ending}" for line in lines))
            self._references.imports_written(self._file)

    def _held(self) -> list[str]:
        """The code's lines as the graph keeps its text, without their line endings."""
        return [line.rstrip("\r\n") for line in self._class.persisted_on.file_texts.of(self._path)]

    def _files_declaring(self, name: str) -> list[str]:
        """Each code file of this format, other than this code and the specs, that declares a class called name,
        whether or not the graph has read it (*ClassReferences* ``files_declaring``)."""
        suffix = PurePosixPath(self._file).suffix
        return [file for file in self._references.files_declaring(name) if file != self._file and file.endswith(suffix)]

    @cached_property
    def _references(self) -> ClassReferences:
        return self._class.references


def _bare(base: str) -> str:
    """The name a base is read by, without the types it is given, such as `Generic` of `Generic[T]`."""
    return base.split("[", 1)[0].strip()


def typing_module_of(name: str) -> str:
    """`typing` for a name typing declares for others to import, such as `TypedDict`; none for any other, such as `re`,
    `sys` or `ABCMeta`, which typing only imports for itself (card 09de17709a21)."""
    return "typing" if name in typing.__all__ else ""
