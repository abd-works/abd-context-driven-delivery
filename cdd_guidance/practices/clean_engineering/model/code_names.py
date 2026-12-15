"""CodeNames. Where one code file's code names a class or a member of an object, so a rename writes the new name there and
nowhere else: never in a comment, in the words of a string, or on another class the file calls by the same name (cards
41d08e1e8288 and f0c75b025be9). This one reads a script or another brace language; Python's is *PythonNames*."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import Iterable, NamedTuple

from cdd_guidance.practices.source_code import ScriptImports

# What of a brace language is no code: a comment, or a string, whose `${...}` parts are code in a template string.
_PROSE = re.compile(r"""(?s)/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`""")
# A script's `import … from '…'` or `export … from '…'`: its keyword, its clause, and the module it names.
_FROM = re.compile(r"""\b(import|export)\s+((?:(?!\b(?:import|export)\b)[^;'"])*?)\s*\bfrom\s*['"]([^'"]+)['"]""")
_BRACKETS = re.compile(r"[()\[\]{}]")
_CLOSED_BY = {"(": ")", "[": "]", "{": "}"}
_BRACED = re.compile(r"\{([^}]*)\}")
_IMPORTED = re.compile(r"(?:\btype\s+)?([\w$]+)(?:\s+as\s+([\w$]+))?")
_DEFAULT = re.compile(r"(?:type\s+)?(?!type\b)([\w$]+)")
_KEYED = re.compile(r"\s*:")
_NAMESPACE = re.compile(r"\*\s*as\s+([\w$]+)")


class CodePlace(NamedTuple):
    """Where code writes a name: its line, counted from 1, and the character of the line it starts at, from 0."""

    line: int
    column: int


class ImportedName(NamedTuple):
    """One name an import statement brings in from one of the files asked about: the name that file gives it, the name
    this file gives it, and where the import writes the first."""

    name: str
    local: str
    place: CodePlace | None


class CopiedObject(NamedTuple):
    """A copy of an object made with another value of a field, `replace(line, price=3)`: the object, as the code writes
    it, and where the copy names the field."""

    object: str
    place: CodePlace


class CodeNames:
    """The names the code file at file, from the source root, writes in lines, each with its line ending."""

    def __init__(self, lines: list[str], file: str, root: Path) -> None:
        self._lines = list(lines)
        self._file = Path(root) / file
        self._root = Path(root)

    ## what a rename asks

    def members_named(self, name: str) -> set[CodePlace]:
        """Where the code reaches a member called name on an object, `.name`."""
        return self._found(rf"(?<=\.){re.escape(name)}(?![\w$])")

    def arguments_building(self, class_name: str, files: set[str], field: str, is_constructed: bool) -> set[CodePlace]:
        """Where the code gives field its value by name as it builds an object of class_name, the class one of files
        declares or passes on, `Line(price=3)`; of a class that is_constructed, which writes a constructor of its own,
        only where that one calls the constructor of the class it extends. None in a script, whose constructor takes
        its arguments in order."""
        return set()

    def copies_giving(self, field: str) -> set[CopiedObject]:
        """Each copy of an object the code makes with another value of field; none in a script, which has no such call."""
        return set()

    def passes_on(self, name: str, files: set[str]) -> bool:
        """Whether the file imports name from one of files under that name, so a file importing it from this one gets
        the same class."""
        return self._brings_in(name, self._imported_from(files))

    def class_renamed(self, old: str, new: str, files: set[str], on_lines: Iterable[int] = ()) -> list[str]:
        """The file's lines with the class one of files declares or passes on as old called new. An import of it is
        written with new, and so is each use when the import gives it no other name; each use reached through a module
        of files, `ledger.Ledger`; and every use in a file that is one of files itself and imports old from elsewhere
        by no import. A file no import of which says where it has old from, such as one in the same package, is written
        on on_lines alone, the lines the graph says name the class."""
        imported = self._imported_from(files)
        places = {each.place for each in imported if each.name == old and each.place is not None}
        places |= self.through_modules(old, files)
        if self._brings_in(old, imported) or (self._is_one_of(files) and not self._binds(old)):
            places |= self._uses(old)
        elif not self._binds(old):
            places |= {place for place in self._uses(old) if place.line in set(on_lines)}
        return self.written(places, old, new)

    def written(self, places: Iterable[CodePlace], old: str, new: str) -> list[str]:
        """The file's lines with new in place of old at each of places that writes old."""
        lines = list(self._lines)
        for line, column in sorted(set(places), reverse=True):
            if lines[line - 1].startswith(old, column):
                lines[line - 1] = f"{lines[line - 1][:column]}{new}{lines[line - 1][column + len(old):]}"
        return lines

    def _is_one_of(self, files: set[str]) -> bool:
        return self._file.relative_to(self._root).as_posix() in files

    @staticmethod
    def _brings_in(name: str, imported: list[ImportedName]) -> bool:
        return any(each.name in (name, "*") and each.local == each.name for each in imported)

    def _reads(self, statement: str, files: set[str]) -> bool:
        """Whether statement, an import of one name, reads it from one of files."""
        found = ScriptImports(statement).class_references(self._file, self._root)
        return any(files.intersection(reference.files()) for reference in found)

    ## how a brace language writes them

    def _imported_from(self, files: set[str]) -> list[ImportedName]:
        """Each name the file imports or re-exports from one of files; a star export as `*`."""
        return [each for statement in self._statements() if self._reads_from(statement, files) for each in self._names_of(statement)]

    def _binds(self, name: str) -> bool:
        """Whether an import of the file calls something name, from whatever file."""
        return any(each.local == name for statement in self._statements() for each in self._names_of(statement))

    def _uses(self, name: str) -> set[CodePlace]:
        """Where the code names the class name outside the imports that name its file, but for the key of an object."""
        stated = [range(each.start(), each.end()) for each in self._statements()]
        written = re.compile(rf"(?:(?<![\w$.])|(?<=\.\.\.)){re.escape(name)}(?![\w$])")
        return {
            self._place(found.start())
            for found in written.finditer(self._code)
            if not any(found.start() in each for each in stated) and not self._is_key(found)
        }

    def _is_key(self, found: re.Match) -> bool:
        """Whether the name found is an object's key, `{ Ledger: 1 }`, which names no class."""
        return _KEYED.match(self._code, found.end()) is not None and self._code[: found.start()].rstrip().endswith(("{", ","))

    def through_modules(self, name: str, files: set[str]) -> set[CodePlace]:
        """Where the code reaches the class name through a module of files it imports whole, `ns.Ledger`."""
        spaces = [_NAMESPACE.search(each.group(2)) for each in self._statements() if self._reads_from(each, files)]
        return {place for space in spaces if space for place in self._found(rf"(?<![\w$.]){re.escape(space.group(1))}\.(?P<at>{re.escape(name)})(?![\w$])", "at")}

    def _statements(self) -> list[re.Match]:
        """Each import or re-export that names a module."""
        return [each for each in _FROM.finditer(self._text) if not self._code[each.start()].isspace()]

    def _reads_from(self, statement: re.Match, files: set[str]) -> bool:
        return self._reads(f"import {{ Named }} from '{statement.group(3)}'", files)

    def _names_of(self, statement: re.Match) -> list[ImportedName]:
        clause, start = self._code[statement.start(2): statement.end(2)], statement.start(2)
        if clause.strip() == "*":
            return [ImportedName("*", "*", None)]
        named: list[ImportedName] = []
        default = _DEFAULT.match(clause)
        if default is not None and statement.group(1) == "import":
            named.append(ImportedName(default.group(1), default.group(1), self._place(start + default.start(1))))
        braced = _BRACED.search(clause)
        for each in _IMPORTED.finditer(clause, braced.start(1), braced.end(1)) if braced else ():
            named.append(ImportedName(each.group(1), each.group(2) or each.group(1), self._place(start + each.start(1))))
        return named

    @cached_property
    def _text(self) -> str:
        return "".join(self._lines)

    @cached_property
    def _code(self) -> str:
        """The text with each character of its comments and strings made a space, so every name keeps its place."""
        return _PROSE.sub(_blanked, self._text)

    def _found(self, written: str, part: str | int = 0) -> set[CodePlace]:
        return {self._place(found.start(part)) for found in re.finditer(written, self._code)}

    def _place(self, at: int) -> CodePlace:
        before = self._text[:at]
        return CodePlace(before.count("\n") + 1, at - (before.rfind("\n") + 1))


def placed_in(held: list[str], first: int, code: str, at: int) -> CodePlace:
    """The place in held, a file's lines, of at in code, the code read of its lines from first on, each line of which
    keeps its place but for the comments left out of it."""
    start = code.rfind("\n", 0, at) + 1
    end = code.find("\n", at)
    line = first + code.count("\n", 0, at)
    written = code[start: end if end >= 0 else len(code)]
    moved = held[line - 1].find(written.strip()) - (len(written) - len(written.lstrip()))
    return CodePlace(line, at - start + moved)


def unclosed_bracket(lines: list[str]) -> int:
    """The line, counted from 1, of the first bracket of a brace language's lines that none opens or none closes; 0 when
    there is none. A bracket in a comment or a string is none."""
    code = _PROSE.sub(_blanked, "\n".join(lines))
    opened: list[tuple[str, int]] = []
    for found in _BRACKETS.finditer(code):
        bracket, line = found.group(0), code.count("\n", 0, found.start()) + 1
        if bracket in _CLOSED_BY:
            opened.append((_CLOSED_BY[bracket], line))
        elif not opened or opened.pop()[0] != bracket:
            return line
    return opened[-1][1] if opened else 0


def _blanked(prose: re.Match) -> str:
    """A comment or a string made spaces, its line breaks kept, and so what each `${...}` of a template string holds."""
    text = prose.group(0)
    if not text.startswith("`"):
        return re.sub(r"[^\n]", " ", text)
    kept, depth = [], 0
    for at, character in enumerate(text):
        opens = character == "{" and (depth > 0 or text[at - 1: at] == "$")
        depth -= 1 if character == "}" and depth else 0
        kept.append(character if depth or character == "\n" else " ")
        depth += 1 if opens else 0
    return "".join(kept)
