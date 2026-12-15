"""The imports of one TypeScript file, and the one a type it newly names needs: an edit of a class's members wrote a type
in TypeScript code with no import of it, so the file no longer compiled (card 73f62b9364a9)."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import NamedTuple

from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames

# The endings of the files that hold TypeScript's types.
TYPESCRIPT_SUFFIXES = (".ts", ".tsx", ".mts", ".cts")
# The types TypeScript gives every file.
_GIVEN_TO_EVERY_FILE = frozenset({
    "Array", "ArrayBuffer", "AsyncGenerator", "AsyncIterable", "AsyncIterator", "Awaited", "BigInt", "Boolean", "DataView", "Date", "Error",
    "Exclude", "Extract", "Function", "Generator", "InstanceType", "Iterable", "Iterator", "JSON", "Map", "Math", "NonNullable", "Number",
    "Object", "Omit", "Parameters", "Partial", "Pick", "Promise", "Readonly", "ReadonlyArray", "ReadonlyMap", "ReadonlySet", "Record",
    "RegExp", "Required", "ReturnType", "Set", "String", "Symbol", "Uint8Array", "WeakMap", "WeakSet", "URL",
})  # fmt: skip
_STATEMENT = re.compile(r"""\bimport\s+(?P<clause>(?:(?!\b(?:import|export)\b)[^;'"])*?)\s*\bfrom\s*(?P<quote>['"])(?P<module>[^'"]+)['"][ \t]*(?P<end>;?)""")
_BARE_IMPORT = re.compile(r"""^[ \t]*import\s*(?P<quote>['"])[^'"]+['"][ \t]*(?P<end>;?)""", re.M)
_TYPE_NAME = re.compile(r"(?<![\w$.@])[A-Z][\w$]*(?![\w$])")
_MARK = re.compile(r"@([A-Za-z_$][\w$]*)")
_DECLARATION = r"(?:abstract\s+)?(?:class|interface|type|enum|const|let|var|function|namespace)\s+"
_EXPORT_LIST = re.compile(r"\bexport\s+(?:type\s+)?\{([^}]*)\}")
# What TypeScript reads only above every statement: the line that runs the file, a directive and a `///` reference.
_ABOVE_EVERY_IMPORT = re.compile(r"""^(?:#!|///|//\s*@ts-|['"]use [a-z]+['"])""")


class ImportedFrom(NamedTuple):
    """How a file imports a name: the module, as the import spells it, and whether the name is the module's default."""

    module: str
    is_default: bool


class TypeScriptImports:
    """*TypeScriptImports* are the imports of file, a TypeScript file by its path from the project, whose lines are
    lines. A type is imported for its annotations alone, `import type { Basket } from '../basket/basket';`, which
    TypeScript erases, so two files that name each other's classes both load."""

    def __init__(self, lines: list[str], file: str) -> None:
        self._lines = lines
        self._file = file
        self._text = "\n".join(lines)
        self._code = code_of(lines)

    def gives(self, name: str) -> bool:
        """Whether a line of the file may name name: the file declares it, imports it, or every file has it."""
        return name in _GIVEN_TO_EVERY_FILE or re.search(rf"\b{_DECLARATION}{re.escape(name)}\b", self._code) is not None or self.imported_from(name) is not None

    def imported_from(self, name: str) -> ImportedFrom | None:
        """The import that gives the file name; none when no import does."""
        for found in _STATEMENT.finditer(self._text):
            clause = found.group("clause").strip()
            clause = re.sub(r"^type\s+(?=[\w${*])", "", clause)
            default = re.match(r"[\w$]+", clause)
            listed = [re.split(r"\s+as\s+", each.strip().removeprefix("type "))[-1].strip() for each in clause.partition("{")[2].partition("}")[0].split(",")]
            if default is not None and default.group(0) == name:
                return ImportedFrom(found.group("module"), True)
            if name in listed or re.search(rf"\*\s*as\s+{re.escape(name)}\b", clause):
                return ImportedFrom(found.group("module"), False)
        return None

    def exports(self, name: str) -> str:
        """How the file exports name: `named`, `default`, or empty when it does not."""
        declared = re.search(rf"\bexport\s+(default\s+)?(?:declare\s+)?{_DECLARATION}{re.escape(name)}\b", self._code)
        if declared is not None:
            return "default" if declared.group(1) else "named"
        if re.search(rf"\bexport\s+default\s+{re.escape(name)}\b", self._code):
            return "default"
        listed = [re.split(r"\s+as\s+", each.strip().removeprefix("type "))[-1].strip() for found in _EXPORT_LIST.finditer(self._code) for each in found.group(1).split(",")]
        return "named" if name in listed else ""

    def module_of(self, file: str) -> str:
        """The module file, another of the project, is imported as from this one: its path from this one's folder, ended
        as this file's other relative imports are."""
        path = posixpath.relpath(str(PurePosixPath(file).with_suffix("")), str(PurePosixPath(self._file).parent))
        written = [found.group("module") for found in _STATEMENT.finditer(self._text) if found.group("module").startswith(".")]
        ending = next((ending for ending in (".js", ".ts", ".mjs", ".cjs") if written and written[-1].endswith(ending)), "")
        return f"{path if path.startswith('.') else f'./{path}'}{ending}"

    def statement(self, name: str, imported: ImportedFrom, is_type: bool = True) -> str:
        """The import of name, its quotes and its end as the file's last import writes them."""
        last = self._last_import()
        quote, end = (last.group("quote"), last.group("end")) if last is not None else ("'", ";")
        return f"import {'type ' if is_type else ''}{name if imported.is_default else f'{{ {name} }}'} from {quote}{imported.module}{quote}{end}"

    def with_statements(self, statements: list[str]) -> list[str]:
        """The file's lines with statements after its last import, else above its first statement, a blank line under
        them."""
        if not statements:
            return list(self._lines)
        last = self._last_import()
        if last is not None:
            at = self._text.count("\n", 0, last.end()) + 1
            return [*self._lines[:at], *statements, *self._lines[at:]]
        at = self._after_preamble()
        under = [""] if at < len(self._lines) and self._lines[at].strip() else []
        return [*self._lines[:at], *statements, *under, *self._lines[at:]]

    def _last_import(self) -> re.Match | None:
        found = [*_STATEMENT.finditer(self._text), *_BARE_IMPORT.finditer(self._text)]
        # A string or a comment that reads as an import is none: its keyword is no code.
        written = [each for each in found if self._code[each.start():each.end()].lstrip().startswith("import")]
        return max(written, key=lambda each: each.end(), default=None)

    def _after_preamble(self) -> int:
        """The place under the lines TypeScript reads only above every statement, and under a comment at the top of the
        file that a blank line parts from what comes next, such as a licence."""
        at = 0
        while at < len(self._lines) and (_ABOVE_EVERY_IMPORT.match(self._lines[at]) or (at and not self._lines[at].strip())):
            at += 1
        comment = re.match(r"(?s)/\*.*?\*/[ \t]*\n[ \t]*(?:\n|$)", "\n".join(self._lines[at:]))
        return at + comment.group(0).count("\n") if comment is not None else at


def code_of(lines: list[str]) -> str:
    """lines with what their comments and strings say blanked."""
    return CodeNames([f"{line}\n" for line in lines], "", Path()).code


def types_named(lines: list[str]) -> list[str]:
    """Each type lines, code of a TypeScript class, name, once and in order, without the classes they declare."""
    code = code_of(lines)
    declared = set(re.findall(rf"\b{_DECLARATION}([\w$]+)", code))
    return [name for name in dict.fromkeys(_TYPE_NAME.findall(code)) if name not in declared]


def marks_on(lines: list[str]) -> list[str]:
    """Each decorator lines write, once and in order."""
    return list(dict.fromkeys(_MARK.findall(code_of(lines))))
