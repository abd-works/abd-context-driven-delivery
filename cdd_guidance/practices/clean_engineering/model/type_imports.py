"""The imports an edit of a class's members needs in the code that declares it: ooad-class.new_member wrote a member's type
and no import of it, so the file no longer loaded (card e8ba6f4fecb3, from 26ea1e78eabe)."""

from __future__ import annotations

import typing
from collections import Counter
from pathlib import PurePosixPath
from textwrap import dedent

from cdd_guidance.practices.clean_engineering.model.base_imports import BaseImports, BaseNotImportable
from cdd_guidance.practices.clean_engineering.model.python.python_imports import ReadImports
from cdd_guidance.practices.clean_engineering.model.script_type_imports import ScriptTypeImports


class TypeImports(BaseImports):
    """The imports an edit of a class's members needs in format's code, and the types it wrote told so the code loads
    whatever they name."""

    def read_by(self, block: list[str], target: "TypeImports") -> ReadImports:
        """What block, the lines of a member of this class, needs imported in the code of target, which it is moved to:
        each name this code gives it, its own imports' and its own declarations' (*PythonImports* ``lines_read_by``);
        nothing within one file, nor in a language whose code writes no import yet."""
        imports = self._written.file_imports(self._held(), self._file, self._references.import_roots.own_root_of(self._file)) if target._file != self._file else None
        if imports is None:
            return ReadImports([], [])
        read = imports.lines_read_by(dedent("\n".join(block)).split("\n"), target._imported_as(self._file), "")
        return ReadImports([line for line in read.lines if not line.startswith("from __future__")], read.type_lines)

    def told(self, before: list[str], after: list[str], logged: bool, given: ReadImports = ReadImports([], [])) -> tuple[list[str], ReadImports]:
        """after, the class's lines as the edit leaves them, before being those it has now, with each type told as the
        file can read it (*PythonTypes* ``told``), and the imports they need: given, those a member moved here brings,
        then, for any other name, of the one file that declares a class of it, the one in the code's own folder when
        several do, else of the module the project's other files import it from, else of `typing`. A name none of them
        gives is told and not imported. One from a file that loads this one is imported for type annotations alone.
        Refused before any line is written (*BaseNotImportable*): such a name the code runs, and a class several files
        declare, but for an edit the change log keeps (logged), which another file has written already."""
        types = self._written.types_of(before, after, self._held(), self._file)
        if types is None:
            return after, self._needed_by_script(before, after)
        statements = {types.bound_by(line): line for line in (*given.lines, *given.type_lines)}
        for name in types.names_to_import:
            if name not in statements and (module := self._module_of(name, logged)):
                statements[name] = f"from {module} import {name}"
        needed = ReadImports([], [])
        for name, line in statements.items():
            way = self._way_back(line)
            if way and name in types.names_run:
                raise BaseNotImportable(self._class, name, way, f"{way[0]}, which gives it, loads {self._file} ({', '.join(way)}), so neither file would load once {self._file} imports it", "name")
            (needed.type_lines if way or line in given.type_lines else needed.lines).append(line)
        return types.told({types.bound_by(line) for line in needed.lines}), needed

    def _needed_by_script(self, before: list[str], after: list[str]) -> ReadImports:
        """The imports after needs in TypeScript (*ScriptTypeImports*); none in a language whose types are not read."""
        script = ScriptTypeImports.from_class(self._class, self._format, self._place)
        return ReadImports([], script.needed_by(before, after) if script is not None else [])

    def put_in(self, needed: ReadImports) -> bool:
        """Write needed among the code's imports, those for its type annotations alone apart; whether it was written."""
        script = ScriptTypeImports.from_class(self._class, self._format, self._place)
        if script is not None:
            script.put_in(needed.type_lines)
        elif needed.lines or needed.type_lines:
            lines = self._written.file_imports(self._held(), self._file).with_lines(needed.lines)
            self._rewritten(self._written.file_imports(lines, self._file).with_type_lines(needed.type_lines))
        return True

    def _module_of(self, name: str, logged: bool) -> str:
        """The module the code imports name from; empty when the project has none to import it from."""
        files = self._files_declaring(name)
        beside = [file for file in files if PurePosixPath(file).parent == PurePosixPath(self._file).parent]
        files = beside if len(beside) == 1 else files
        if len(files) > 1 and not logged:
            raise BaseNotImportable(self._class, name, files, f"the project declares a class of that name in each of {', '.join(files)}, so no one import names it; import the one it means first", "type")
        if len(files) > 1:
            return ""
        return self._imported_as(files[0]) if files else self._module_imported_elsewhere(name)

    def _way_back(self, line: str) -> list[str]:
        """The files of the project loaded on the way from the one the import line names back to this one; none when it
        does not load this one."""
        module = line.split()[1].replace(".", "/")
        file = f"{self._references.import_roots.root_of(module, self._file)}{module}.py"
        return self._written.loads(self._root).way(file, self._file) if (self._root / file).is_file() else []

    def _module_imported_elsewhere(self, name: str) -> str:
        """The module most of the project's files that import name import it from, as the read of the code keeps them;
        `typing` for a name it has when none does, and none for any other."""
        suffix = PurePosixPath(self._file).suffix
        sources = Counter(source for file, references in self._references.imports_called(name).items() if file.endswith(suffix) for source, imported in references if imported == name)
        if sources:
            return sources.most_common(1)[0][0].replace("/", ".")
        return "typing" if hasattr(typing, name) else ""
