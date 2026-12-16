"""CodeNames. Where one code file's code names a class or a member of an object, so a rename writes the new name there and
nowhere else: never in a comment, in the words of a string, or on another class the file calls by the same name (cards
41d08e1e8288 and f0c75b025be9). This one reads a script or another brace language; Python's is *PythonNames*."""

from __future__ import annotations

import re
from functools import cached_property
from itertools import accumulate
from pathlib import Path
from typing import Iterable, NamedTuple

from cdd_guidance.practices.source_code import ImportRoots, ScriptImports, ScriptProse

# A script's `import … from '…'` or `export … from '…'`: its keyword, its clause, and the module it names.
_FROM = re.compile(r"""\b(import|export)\s+((?:(?!\b(?:import|export)\b)[^;'"])*?)\s*\bfrom\s*['"]([^'"]+)['"]""")
_BRACKETS = re.compile(r"[()\[\]{}]")
_CLOSED_BY = {"(": ")", "[": "]", "{": "}"}
_BRACED = re.compile(r"\{([^}]*)\}")
_IMPORTED = re.compile(r"(?:\btype\s+)?([\w$]+)(?:\s+as\s+([\w$]+))?")
_DEFAULT = re.compile(r"(?:type\s+)?(?!type\b)([\w$]+)")
_KEYED = re.compile(r"\s*:")
_NAMESPACE = re.compile(r"\*\s*as\s+([\w$]+)")
WORD = re.compile(r"[A-Za-z_$][\w$]*")
# Where code says what a name is: `name: hint`, `name = what it is given`, `name(...) -> what it answers`.
TYPED = re.compile(r"\b(?P<name>[A-Za-z_$][\w$]*)(?=[?!]?\s*(?::(?!:)\s*(?P<hint>[^\n,)=]+(?:\[[^\]\n]*\])?)|=(?![=>])\s*(?P<given>[^\n]+)|\((?:[^()]|\([^()]*\))*\)\s*(?:->|:)\s*(?P<answered>[^\n{]+)))")
# The object a member is named on, just before its name, `order`, `this.job`, `jobs[0].start()`, and the name it
# starts with.
_CHAIN = re.compile(r"(?<![\w$.])(((?:this\.)?[\w$]+)(?:[?!]?\.\s*[\w$]+|\([^()]*\)|\[[^\[\]]*\]|!)*)\s*\??\.\s*$")
_LONGEST_CHAIN = 300
# A name a script imports under another, `Job as VJob`.
_RENAMED = re.compile(r"(?<![\w$.])(?P<name>[\w$]+)\s+as\s+(?P<alias>[\w$]+)")
_QUOTES = ("'", '"', "`")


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


class ValueRead(NamedTuple):
    """A use of an object in the file read with one value the object may have there: the file's lines, written so the
    code gives it that value alone, where the use is in them, the object as they write it, what tells these lines from
    the file's written another way (none as it stands), the same use with the value the object's type hint declares,
    read when the code does not say what this value is, and the objects it may be one of when a function outside the
    code answers what it is handed, `next(iter(jobs))`, as the lines write each, none for one they do not name; names
    are those the code reaches the object through."""

    lines: list[str]
    place: CodePlace
    expression: str
    key: object = None
    declared: "ValueRead | None" = None
    handed: tuple[str | None, ...] = ()
    names: frozenset[str] = frozenset()


class CodeNames:
    """The names the code file at file, from the source root, writes in lines, each with its line ending."""

    def __init__(self, lines: list[str], file: str, root: Path, roots: ImportRoots | None = None) -> None:
        self._lines = list(lines)
        # The folders the project's imports are read from, looked at once for all the files one edit asks.
        self._roots = roots or ImportRoots(Path(root))
        self._file = Path(root) / file
        self._root = Path(root)
        # The lines class_renamed answered, by what it was asked: a rename asks it once to check that the rename can be
        # made and again to write it.
        self._renamed_found: dict[tuple, list[str]] = {}

    @property
    def lines(self) -> list[str]:
        """The file's lines, each with its line ending."""
        return list(self._lines)

    @property
    def code(self) -> str:
        """The file's text with its comments, and what is written in its strings, left out."""
        return self._code

    def code_line(self, line: int) -> str:
        """The code of one line, without its comments."""
        return self._code_lines[line - 1]

    def names_as_code(self, name: str) -> bool:
        """Whether the code writes name as a word of its own outside its comments and what its strings say, where a
        read of the file may link it to a class of that name."""
        return name in self._code and re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", self._code) is not None

    ## what a rename asks

    def members_named(self, name: str) -> set[CodePlace]:
        """Where the code reaches a member called name on an object, `.name`."""
        return self._found(rf"(?<=\.){re.escape(name)}(?![\w$])")

    def names_typing(self, place: CodePlace, member: str) -> set[str]:
        """The names that may say of what class the object is that the code names member on at place: in a script, each
        name it reaches the object through."""
        everywhere = range(1, len(self._lines) + 1)
        names = {name for value in self.values_at(place, member, everywhere, False) or () for name in value.names}
        return names | {found["name"] for found in _RENAMED.finditer(self._code) if found["alias"] in names}

    def names_given(self, classes: set[str]) -> set[str]:
        """Each name another file may reach that this one says is of one of classes: in a script, each name whose type,
        value or answer names one."""
        classes = classes | {found["alias"] for found in _RENAMED.finditer(self._code) if found["name"] in classes}
        said = ((found["name"], found["hint"] or found["given"] or found["answered"] or "") for found in TYPED.finditer(self._code))
        return {name for name, words in said if classes & set(WORD.findall(words))}

    def arguments_building(self, class_name: str, files: set[str], field: str, is_constructed: bool) -> set[CodePlace]:
        """Where the code gives field its value by name as it builds an object of class_name, the class one of files
        declares or passes on, `Line(price=3)`; of a class that is_constructed, which writes a constructor of its own,
        only where that one calls the constructor of the class it extends. None in a script, whose constructor takes
        its arguments in order."""
        return set()

    def members_as_text(self, class_name: str, files: set[str], member: str) -> set[CodePlace]:
        """Where a string names member of the class one of files declares or passes on as class_name: beside the class in
        a call, `patch.object(Line, "total")`, or at the end of its path; none in a brace language."""
        return set()

    def given_in_class(self, lines: range, field: str) -> set[CodePlace]:
        """Where the class written on lines gives field a value with no type, `sides = 4`; none in a script, whose every
        field the reading keeps as a property."""
        return set()

    def copies_giving(self, field: str) -> set[CopiedObject]:
        """Each copy of an object the code makes with another value of field; none in a script, which has no such call."""
        return set()

    def values_at(self, place: CodePlace, member: str, scope: range, is_read_apart: bool) -> list[ValueRead] | None:
        """The use of an object at place, where the code names member on it, once for each value the object may have
        there: no value for a literal, which is of no class of the code, and none when they are too many to read. scope is the lines its locals are given their values in, and
        is_read_apart whether the reading reads those lines on their own, as a function's. In a script a local given
        several values in reach of the place is read with each alone."""
        start = self._offset(place)
        if self._text[:start].rstrip(". \n\t?")[-1:] in _QUOTES:
            return []
        chain = _CHAIN.search(self._code, max(0, start - _LONGEST_CHAIN), start)
        named = re.findall(r"[\w$]+", chain.group(1) + "".join(re.findall(rf"(?<![\w$.]){re.escape(chain.group(2))}\s*=(?![=>])(.*)", self._code))) if chain is not None else []
        as_it_stands = ValueRead(self._lines, place, chain.group(1) if chain is not None else "", names=frozenset(named))
        if chain is None or chain.group(2).startswith("this."):
            return [as_it_stands]
        given, reaching = self._given_to(chain.group(2), scope, chain.start())
        if len(given) < 2:
            return [as_it_stands]
        return [as_it_stands._replace(lines=self._without([each for each in given if each != kept], len(chain.group(2))), key=(chain.group(2), kept)) for kept in reaching or given]

    def values_of(self, copied: CopiedObject, member: str, is_read_apart: bool) -> list[ValueRead] | None:
        """The object copied, once for each value it may have where it is copied, as ``values_at`` reads a use."""
        return [ValueRead(self._lines, copied.place, copied.object)]

    def _given_to(self, name: str, scope: range, at: int) -> tuple[list[int], list[int]]:
        """Where the lines of scope give name, a local, a value, and where they give it one that reaches at: in no block
        that ended before at, and after the last declaration of it in reach."""
        first, last = self._offset(CodePlace(scope.start, 0)), self._offset(CodePlace(scope.stop, 0))
        given: list[int] = []
        reaching: list[int] = []
        for found in re.finditer(rf"(?<![\w$.])(?:(let|const|var)\s+)?({re.escape(name)})\s*(?::[^=;(){{}}]+)?=(?![=>])", self._code[first:last]):
            start = first + found.start(2)
            given.append(start)
            if found.group(1) in ("let", "const") and not self._is_in_block_of(start, at):
                continue
            reaching = [start] if found.group(1) in ("let", "const") and start < at else [*reaching, start]
        return given, reaching

    def _is_in_block_of(self, start: int, at: int) -> bool:
        """Whether at is in the block start is in, or one within it."""
        depth = least = 0
        for character in self._code[min(start, at):max(start, at)]:
            depth += (character == "{") - (character == "}")
            least = min(least, depth)
        return least == 0 if start < at else depth == least

    def _without(self, starts: list[int], length: int) -> list[str]:
        """The lines with the name at each of starts, of that length, written as one nothing reads."""
        text = self._text
        for start in starts:
            text = f"{text[:start]}{'$' * length}{text[start + length:]}"
        return text.splitlines(keepends=True)

    def passes_on(self, name: str, files: set[str]) -> bool:
        """Whether the file imports name from one of files under that name, so a file importing it from this one gets
        the same class."""
        return self._brings_in(name, self._imported_from(files))

    def taken_at(self, new: str, old: str, files: set[str], on_lines: Iterable[int], declaring: set[str]) -> CodePlace | None:
        """Where the file says something by new already, which the class one of files declares or passes on as old could
        not be called in it: another import, a declaration or a use of new, a star import of one of declaring, the files
        that declare a class of that name, or a module of new in the package it is the opening file of. None when there is
        none, and when the file names the class only through its module, or only to give it a name of its own."""
        imported = self._imported_from(files)
        if not self._brings_in(old, imported) and not self._is_one_of(files) and (self._binds(old) or not any(place.line in set(on_lines) for place in self._uses(old))):
            return None
        another = next((place for place in self._starred_from(declaring - files)), None)
        stands = min(self._bound(new) | self._uses(new), default=None)
        return stands or another or self._beside_module(new, old)

    def _bound(self, name: str) -> set[CodePlace]:
        """Where the file gives name to something: an import of it here, and a declaration wherever its language has one
        that is no use of the name."""
        return {self._place(statement.start()) for statement in self._statements() if statement.group(1) == "import" and any(each.local == name for each in self._names_of(statement))}

    def _starred_from(self, files: set[str]) -> list[CodePlace]:
        """Where the file takes every name one of files declares, `export * from './journal'`."""
        return [self._place(each.start()) for each in self._statements() if any(named.name == "*" for named in self._names_of(each)) and self._reads_from(each, files)] if files else []

    def _beside_module(self, new: str, old: str) -> CodePlace | None:
        """Where the opening file of a package names the class, when a module of the package is called new, which
        `import shop.ledger as ledger` would then read the class in place of; none in a script."""
        return None

    def class_renamed(self, old: str, new: str, files: set[str], on_lines: Iterable[int] = ()) -> list[str]:
        """The file's lines with the class one of files declares or passes on as old called new. An import of it is
        written with new, and so is each use when the import gives it no other name; each use reached through a module
        of files, `ledger.Ledger`; and every use in a file that is one of files itself and imports old from elsewhere
        by no import. A file no import of which says where it has old from, such as one in the same package, is written
        on on_lines alone, the lines the graph says name the class."""
        on_lines = tuple(on_lines)
        asked = (old, new, frozenset(files), frozenset(on_lines))
        if asked not in self._renamed_found:
            self._renamed_found[asked] = self._class_renamed(old, new, files, on_lines)
        return list(self._renamed_found[asked])

    def _class_renamed(self, old: str, new: str, files: set[str], on_lines: Iterable[int]) -> list[str]:
        imported = self._imported_from(files)
        places = {each.place for each in imported if each.name == old and each.place is not None}
        places |= self.through_modules(old, files) | self._as_text(old, files)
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
        importer = self._file.relative_to(self._root).as_posix()
        return any(files.intersection(self._roots.files_of(reference, importer)) for reference in found)

    ## how a brace language writes them

    def _imported_from(self, files: set[str]) -> list[ImportedName]:
        """Each name the file imports or re-exports from one of files; a star export as `*`."""
        return [each for statement in self._statements() if self._reads_from(statement, files) for each in self._names_of(statement)]

    def _binds(self, name: str) -> bool:
        """Whether an import of the file calls something name, from whatever file."""
        return any(each.local == name for statement in self._statements() for each in self._names_of(statement))

    def _as_text(self, name: str, files: set[str]) -> set[CodePlace]:
        """Where a string is the path of the class name through a module one of files is; none in a brace language."""
        return set()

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
        """The text with each character of its comments, strings, regular expressions and the words between its tags made a space, so every name
        keeps its place, the names in the code a template string holds among them."""
        return ScriptProse(self._text, self._file.suffix).blanked

    @cached_property
    def _code_lines(self) -> list[str]:
        return self._code.splitlines(keepends=True)

    @cached_property
    def _line_starts(self) -> list[int]:
        return [0, *accumulate(len(line) for line in self._lines)]

    def _offset(self, place: CodePlace) -> int:
        """How far into the text place is; its end for a line past the last."""
        return self._line_starts[min(place.line, len(self._line_starts)) - 1] + place.column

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
    there is none. A bracket in a comment, a string or a regular expression is none."""
    code = ScriptProse("\n".join(lines)).blanked
    opened: list[tuple[str, int]] = []
    line, read = 1, 0
    for found in _BRACKETS.finditer(code):
        bracket, line, read = found.group(0), line + code.count("\n", read, found.start()), found.start()
        if bracket in _CLOSED_BY:
            opened.append((_CLOSED_BY[bracket], line))
        elif not opened or opened.pop()[0] != bracket:
            return line
    return opened[-1][1] if opened else 0
