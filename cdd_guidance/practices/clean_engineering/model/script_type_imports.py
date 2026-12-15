"""The imports the types and decorators an edit of a class wrote need in the TypeScript file that declares it, and those
no file of the project gives, for a person to write: a type named with no import of it leaves the file not compiling
(card 73f62b9364a9)."""

from __future__ import annotations

import posixpath
import re
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.clean_engineering.model.base_imports import BaseImports
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_imports import TYPESCRIPT_SUFFIXES, ImportedFrom, TypeScriptImports, code_of, marks_on, types_named
from cdd_guidance.practices.source_code import imported_files

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from harness.graph.location import Location


class ScriptTypeImports(BaseImports):
    """*ScriptTypeImports* are the imports an edit of oclass needs in the TypeScript file that declares it. A type is
    imported for its annotations alone; a decorator runs, so it is imported whole, and only in a file that imports its
    others: one that imports none has them from everywhere."""

    def __init__(self, oclass: OoadClass, format: str, place: Optional[Location]) -> None:
        super().__init__(oclass, format, place)
        self._script = self._script_at(self._file)

    @classmethod
    def from_class(cls, oclass: OoadClass, format: str, place: Optional[Location]) -> Optional[ScriptTypeImports]:
        """Those of oclass, declared at place in format's code, or in the file it was read from when there is no place;
        none when that file is no TypeScript."""
        file = place.file if place is not None else oclass._graph_node.source.file
        return cls(oclass, format, place) if file.endswith(TYPESCRIPT_SUFFIXES) else None

    def needed_by(self, before: list[str], after: list[str]) -> list[str]:
        """The import of each type and decorator after, the class's lines as the edit leaves them, names and before, as
        they were, does not, where the file has none and the project says where it comes from."""
        return [statement for name in self.named_first_in(after, before) if not self._script.gives(name) and (statement := self._statement(name, name in marks_on(after)))]

    def named_first_in(self, after: list[str], before: list[str]) -> list[str]:
        """Each type and decorator after names and before does not."""
        marks = marks_on(after) if any(self._script.imported_from(each) for each in marks_on(self._held())) else []
        return [name for name in (*types_named(after), *marks) if name not in (*types_named(before), *marks_on(before))]

    def put_in(self, statements: list[str]) -> None:
        """Write statements among the file's imports."""
        self._rewritten(self._script_at(self._file).with_statements(statements))

    def lines_unimported(self, names: list[str], place: Location) -> list[str]:
        """Each of names the file cannot name, for a person to import: `ordering/order/order.ts line 12: nothing gives it
        Money; import it there`, the line the one of the class, declared at place, that names it, else the class's first.
        One that the project gives is imported as the code is written."""
        held = code_of(self._held()).split("\n")
        return [
            f"{self._file} line {_line_naming(held, name, place)}: nothing gives it {name}; import it there"
            for name in names
            if not self._script.gives(name) and not self._statement(name, False)
        ]

    def _statement(self, name: str, is_mark: bool) -> str:
        """The import the file needs to name name: from the one project file that declares and exports it, the one in the
        file's own folder when several do, else from the module another file of the project imports it from; empty when
        there is neither."""
        files = self._files_declaring(name)
        beside = [file for file in files if PurePosixPath(file).parent == PurePosixPath(self._file).parent]
        files = beside if len(beside) == 1 else files
        if not files:
            return next((statement for file in self._files_importing(name) if (statement := self._as_imported_in(file, name, is_mark))), "")
        exported = self._script_at(files[0]).exports(name) if len(files) == 1 else ""
        return self._script.statement(name, ImportedFrom(self._script.module_of(files[0]), exported == "default"), not is_mark) if exported else ""

    def _as_imported_in(self, file: str, name: str, is_mark: bool) -> str:
        """The import of name as file, another TypeScript file of the project, writes it, written for this one's folder."""
        imported = self._script_at(file).imported_from(name)
        if imported is None:
            return ""
        if imported.module.startswith("."):
            there = posixpath.normpath(posixpath.join(PurePosixPath(file).parent, imported.module))
            target = next((each for each in imported_files(there) if each != self._file and (self._root / each).is_file()), "")
            if not target:
                return ""
            imported = imported._replace(module=self._script.module_of(target))
        return self._script.statement(name, imported, not is_mark)

    def _script_at(self, file: str) -> TypeScriptImports:
        return TypeScriptImports([line.rstrip("\r\n") for line in self._class.persisted_on.file_texts.of(self._root / file)], file)

    def _files_importing(self, name: str) -> list[str]:
        """Each other TypeScript file of the project that imports name."""
        called = self._references.imports_called(name)
        return [file for file, references in sorted(called.items()) if file != self._file and file.endswith(TYPESCRIPT_SUFFIXES) and any(imported == name for _source, imported in references)]


def _line_naming(held: list[str], name: str, place: Location) -> int:
    """The line of held, the code of a file, at place that names name, counted from 1; the first at place when none does."""
    named = re.compile(rf"(?<![\w$.]){re.escape(name)}(?![\w$])")
    return next((at for at in range(place.line, min(place.end_line, len(held)) + 1) if named.search(held[at - 1])), place.line)
