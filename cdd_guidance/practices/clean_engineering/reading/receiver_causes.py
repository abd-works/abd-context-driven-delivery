"""Why the read cannot tell the class of a receiver a call is made on, so the calls it cannot join are counted by cause:
the receiver is an object from outside the code read (a standard-library, third-party, or built-in object, or a literal
value), no type says what it is (an untyped parameter, `Any`, or a value nothing types), or anything else, such as a
type hint naming a class no file declares."""

from __future__ import annotations

import builtins
import re
import typing
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, NamedTuple

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex

from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptByFile
from cdd_guidance.practices.source_code.import_roots import ImportRoots
from cdd_guidance.practices.source_code.script_paths import aliased, path_aliases

# The causes of a call the read cannot join, each kept on the class as its own fact (``UNRESOLVED_CALLS_FACTS``).
ON_OUTSIDE_OBJECTS = "on_outside_objects"
ON_UNTYPED_VALUES = "on_untyped_values"
OTHERWISE = "otherwise"
# Two finer answers than *ON_OUTSIDE_OBJECTS*, counted with it: a value that never holds an object of the code, such as a
# string or a path, with all it gives; and what another outside object holds or answers, an item of a `list` or what
# `copy()` gives back, which may well be an object of the code (card e8ba6f4fecb3).
ON_PLAIN_VALUES = "on_plain_values"
ON_WHAT_OUTSIDE_OBJECTS_GIVE = "on_what_outside_objects_give"
OUTSIDE_CAUSES = frozenset({ON_OUTSIDE_OBJECTS, ON_PLAIN_VALUES, ON_WHAT_OUTSIDE_OBJECTS_GIVE})
# The calls a class's code makes that the read cannot join, kept on the class as how many of each cause by the name
# called, whatever the code declares (``UnjoinedCalls``).
UNJOINED_CALLS_FACT = "unjoined_calls"
UNRESOLVED_CALLS_FACTS = {cause: f"unresolved_calls_{cause}" for cause in (ON_OUTSIDE_OBJECTS, ON_UNTYPED_VALUES, OTHERWISE)}

# The hints that say a value may be anything.
_UNTYPED = frozenset({"Any", "any", "object", "Object", "unknown"})
# The hints that wrap the type that says what the value is.
_WRAPPERS = frozenset({"Optional", "Union", "Final", "ClassVar", "Annotated", "Readonly", "Promise", "Awaitable", "type", "Type"})
# The types a script has without importing them.
_SCRIPT_TYPES = frozenset({
    "string", "number", "boolean", "bigint", "symbol", "void", "never", "null", "undefined", "Array", "ReadonlyArray",
    "Record", "Map", "Set", "WeakMap", "WeakSet", "Promise", "Date", "RegExp", "Error", "JSON", "Math", "Object",
    "Function", "console", "document", "window", "process", "Buffer", "HTMLElement", "Element", "Event", "URL",
    "Response", "Request", "Headers", "Partial", "Pick", "Omit", "Required", "ReturnType", "Parameters",
})
_OUTSIDE_TYPES = frozenset(dir(builtins)) | frozenset(typing.__all__) | _SCRIPT_TYPES
# The types whose values never hold an object of the code, whatever their operations answer.
_PLAIN_TYPES = frozenset({
    "str", "int", "float", "complex", "bool", "bytes", "bytearray", "range", "Path", "PurePath", "PosixPath", "WindowsPath", "PurePosixPath",
    "PureWindowsPath", "date", "datetime", "time", "timedelta", "timezone", "Decimal", "Fraction", "Pattern", "Match",
    "UUID", "StringIO", "BytesIO", "TextIO", "string", "number", "boolean", "bigint", "symbol", "Date", "RegExp", "URL", "Buffer", "String", "Number", "Boolean",
})
# The types of a script that are part of the type they name.
_PARTS_OF_A_TYPE = frozenset({"Partial", "Required", "Pick", "Omit"})
# The built-in functions that answer such a value.
_PLAIN_ANSWERS = frozenset({"abs", "ascii", "bin", "chr", "dir", "format", "hash", "hex", "id", "input", "isinstance", "issubclass", "len", "oct", "open", "ord", "repr", "round"})
_FIRST_NAME = re.compile(r"[A-Za-z_$][\w$.]*")
_INSIDE_WRAPPER = re.compile(r"^[\w.]+\s*[\[<](.*)[\]>]\s*$")
# A Python import and the names it brings: `import json, re`, `import numpy as np`, `from pathlib import Path, PurePath`.
_PYTHON_IMPORT = re.compile(r"(?m)^[ \t]*import[ \t]+([\w.]+(?:[ \t]+as[ \t]+\w+)?(?:[ \t]*,[ \t]*[\w.]+(?:[ \t]+as[ \t]+\w+)?)*)")
_IMPORTED_MODULE = re.compile(r"([\w.]+)(?:[ \t]+as[ \t]+(\w+))?")
_PYTHON_FROM = re.compile(r"(?m)^[ \t]*from[ \t]+([\w.]+)[ \t]+import[ \t]+\(?([^)\n]+)")
# A script import and the module it names: `import { chromium } from 'playwright'`, `import fs from 'node:fs'`.
_SCRIPT_IMPORT = re.compile(r"""\bimport\s+(?:type\s+)?([^;'"]*?)\s+from\s+['"]([^'"]+)['"]""")
_SCRIPT_NAME = re.compile(r"(?:\bas\s+)?([A-Za-z_$][\w$]*)\s*(?:,|}|$)")
# Where a value written as a literal starts: a list, a mapping, a string, a number, or a constant.
_LITERAL = re.compile(r"""\s*(?:[\[{"'`]|f["']|-?\d|(?:True|False|None|null|undefined)\b)""")
_PLAIN_LITERAL = re.compile(r"""\s*(?:["'`]|[fbr]{1,2}["']|-?\d|(?:True|False|true|false)\b)""")
_NOTHING = re.compile(r"\s*(?:None|null|undefined)\b")
# A name a hint writes, which the types it wraps are told by.
_ONE_OF_TWO = re.compile(r"[\w.$]+\s*\|\s*(?!(?:None|null|undefined)\b)")
_HINTED_NAME = re.compile(r"[A-Za-z_$][\w$.]*")


class NamesUnread(str):
    """<<Value Object>> A cause, with the classes of the code (``unread``) the type that gives it names and no file read
    so far declares: once a read declares one of them, what the read could not tell may have a class."""

    unread: frozenset[str]

    def __new__(cls, cause: str, unread: frozenset[str]) -> "NamesUnread":
        named = super().__new__(cls, cause)
        named.unread = unread
        return named


def unread_by(cause: str) -> frozenset[str]:
    """The classes no file read so far declares that a receiver with no class for cause may be of."""
    return cause.unread if isinstance(cause, NamesUnread) else frozenset()


def _naming(cause: str, unread: frozenset[str]) -> str:
    return NamesUnread(cause, unread) if unread else cause


def given_by(cause: str) -> str:
    """Why what a value gives, an item or the answer of an operation, has no class, when the value has none for cause: of
    an outside object the code put there, so it may be one of the code's; of any other, for the same cause."""
    return _naming(ON_WHAT_OUTSIDE_OBJECTS_GIVE, unread_by(cause)) if cause == ON_OUTSIDE_OBJECTS else cause


class ReceiverCauses:
    """Why a receiver of one file's code has no class the read can tell, as that file's code says: what a type hint
    names, and what a name the code writes with no hint is. The file makes it once and keeps it
    (``CodeFile.receiver_causes``)."""

    def __init__(self, outside_names: frozenset[str]) -> None:
        # The names the file imports from modules outside the code read (*OutsideImports*).
        self.outside_names = outside_names

    def of_hint(self, hint: object) -> str:
        """Why a value a type hint types has no class of the code: no hint, or one that says it may be anything, is
        untyped; one naming a built-in, standard-library, or third-party type is outside the code; any other names a
        type the read cannot reach. It says too which classes of the code the hint names (*NamesUnread*)."""
        written = str(hint or "").strip().strip("\"'").strip()
        return _naming(self._of_written(written), self._named_in(written)) if written else ON_UNTYPED_VALUES

    def _named_in(self, written: str) -> frozenset[str]:
        """The classes of the code a hint names, by their names alone; one a file read so far declares gives its own
        members, so it is never waited for."""
        names = (name for name in _HINTED_NAME.findall(written) if not self.is_outside(name))
        return frozenset(last for last in (name.rsplit(".", 1)[-1] for name in names) if last.lstrip("_")[:1].isupper() and last not in _WRAPPERS)

    def _of_written(self, written: str) -> str:
        first = _FIRST_NAME.match(written)
        if first is None:
            return OTHERWISE
        name = first.group(0)
        inside = _INSIDE_WRAPPER.match(written)
        if name.rsplit(".", 1)[-1] in _WRAPPERS and inside is not None:
            return str(self.of_hint(inside.group(1).split(",")[0]))
        if name.rsplit(".", 1)[-1] in _UNTYPED:
            return ON_UNTYPED_VALUES
        if not self.is_outside(name):
            return OTHERWISE
        if self._is_plain(written):
            return ON_PLAIN_VALUES
        # `str | Ledger` may be either, and `Partial<Ledger>` is one with less of it.
        is_of_another = _ONE_OF_TWO.match(written) is not None or name in _PARTS_OF_A_TYPE
        return ON_WHAT_OUTSIDE_OBJECTS_GIVE if is_of_another else ON_OUTSIDE_OBJECTS

    @staticmethod
    def _is_plain(written: str) -> bool:
        """Whether a hint names plain types alone, `str` or `dict[str, int]`; a collection that does not say what it
        holds may hold an object of the code."""
        named = [each.rsplit(".", 1)[-1] for each in _HINTED_NAME.findall(written)]
        inside = named[1:] if len(named) > 1 else named
        return all(each in _PLAIN_TYPES or each in ("None", "null", "undefined") for each in inside)

    def of_outside_name(self, name: str, called: bool) -> str:
        """Why what name, from outside the code, opens has no class: the module or the class itself, and, called, an
        object of that class, or what a function of that name answers, which may be what it was handed."""
        last = name.rsplit(".", 1)[-1]
        if called and last in _PLAIN_TYPES | _PLAIN_ANSWERS:
            return ON_PLAIN_VALUES
        is_class = last[:1].isupper() or isinstance(getattr(builtins, last, None), type)
        return ON_OUTSIDE_OBJECTS if is_class or not called else ON_WHAT_OUTSIDE_OBJECTS_GIVE

    def is_outside(self, name: str) -> bool:
        """Whether a name the code writes is an object from outside the code read: a built-in, or a name the file
        imports from a module outside it."""
        head = name.split(".")[0]
        return head in self.outside_names or name in _OUTSIDE_TYPES or head in _OUTSIDE_TYPES

    @staticmethod
    def of_literal(code: str, start: int) -> str:
        """Why the expression at start, one that is no chain, has no class: a literal string or number is plain, a list
        or a mapping a built-in object, and nothing, `None`, stands for an object the code gives later."""
        if _PLAIN_LITERAL.match(code, start) is not None:
            return ON_PLAIN_VALUES
        if _NOTHING.match(code, start) is not None:
            return ON_WHAT_OUTSIDE_OBJECTS_GIVE
        return ON_OUTSIDE_OBJECTS if _LITERAL.match(code, start) is not None else OTHERWISE

class _Imported(NamedTuple):
    """The names one file imports from modules outside the code read, and the Python modules it names them from."""

    names: frozenset[str]
    modules: frozenset[str]


class OutsideImports:
    """The names each file of the code read imports from modules outside it, kept by the file's path from one read to
    the next while its text stays the same (*KeptByFile*). Working them out asks the file system whether each module a
    Python import names is under the source root, which every after-edit check did again for each test file it walked,
    whatever file changed (card e18e6bae477d). A file a read names, added or gone, may make a module an import names part
    of the code, or no longer, so each file importing a module that file may be or hold works its names out again
    (``forget_reaching``)."""

    def __init__(self, roots: Callable[[], ImportRoots]) -> None:
        # The folders imports are read from, asked when a file's names are worked out: an index is made before its graph
        # is read.
        self._roots = roots
        self._kept: KeptByFile[_Imported] = KeptByFile(self._imported)

    def names_of(self, relative: str, text: str, is_script: bool) -> frozenset[str]:
        """The names the file at relative, from the source root, whose text is text, imports from outside the code. A module
        a script imports by a path alias of its project's config is one of the code."""
        aliases = tuple(path_aliases(self._roots().root / relative, self._roots().root).items()) if is_script else ()
        return self._kept(relative, text, is_script, aliases).names

    def forget_reaching(self, paths: Iterable[Path] | None) -> None:
        """Forget the names of each file that imports, from outside the code, a Python module one of paths may be or
        hold; those of every file when paths is none, as a read of the whole working copy names none. What is kept is
        copied before it is walked, since a read on another thread may add to it meanwhile."""
        if paths is None:
            self._kept.forget_where(lambda imported: True)
            return
        root = self._roots().root
        # A file of `src/` is imported by its path from there, so each ending of its path may name it.
        modules = [module.split(".") for module in (_module_at(Path(path), root) for path in paths) if module]
        named = {".".join(parts[at:]) for parts in modules for at in range(len(parts))}
        if named:
            self._kept.forget_where(lambda imported: any(_reaches(module, each) for module in imported.modules for each in named))

    def _imported(self, text: str, relative: str, is_script: bool, aliases: tuple[tuple[str, str], ...]) -> _Imported:
        if is_script:
            names = frozenset(
                found.group(1)
                for imported in _SCRIPT_IMPORT.finditer(text) if not imported.group(2).startswith((".", "@cdd/")) and aliased(imported.group(2), dict(aliases)) is None
                for found in _SCRIPT_NAME.finditer(imported.group(1).replace("{", ",").replace("*", ","))
            )
            return _Imported(names, frozenset())
        modules: set[str] = set()
        names: set[str] = set()
        for imported in (each for found in _PYTHON_IMPORT.finditer(text) for each in _IMPORTED_MODULE.finditer(found.group(1))):
            if not self._is_in_the_code(imported.group(1), relative):
                modules.add(imported.group(1))
                names.add(imported.group(2) or imported.group(1).split(".")[0])
        for imported in _PYTHON_FROM.finditer(text):
            if not self._is_in_the_code(imported.group(1), relative):
                modules.add(imported.group(1))
                names.update(part.split(" as ")[-1].strip() for part in imported.group(2).split(",") if part.strip())
        return _Imported(frozenset(names), frozenset(modules))

    def _is_in_the_code(self, module: str, relative: str) -> bool:
        """Whether module, as the file at relative imports it, is one of the code read (*ImportRoots*), which looks at
        each folder of the project once, whichever files import it: the first after-edit check after a start asked the
        file system for each of about 20,000 imports of 2,800 files, though they name about 1,000 modules, and passed
        its limit (card 0d3dae796fa1)."""
        return module.startswith(".") or self._roots().is_of_project(module.replace(".", "/"), relative)


def _module_at(path: Path, root: Path) -> str:
    """The Python module a path under root is, or the package a folder or its `__init__.py` is, dotted from root;
    empty for a path outside root."""
    try:
        parts = list(path.resolve().relative_to(root.resolve()).with_suffix("").parts)
    except ValueError:
        return ""
    return ".".join(parts[:-1] if parts and parts[-1] == "__init__" else parts)


def _reaches(module: str, named: str) -> bool:
    """Whether an import of module is found under the source root or not by whether named, a module or package of a
    path a read names, is there: module is named, or a module inside it, or the package holding it."""
    return module == named or module.startswith(named + ".") or named.startswith(module + ".")


class UnjoinedCalls:
    """The calls one span of a file's code makes that the read cannot join, counted by why its receiver has no class
    the read can tell: what each name the span writes with no class is (a parameter whose hint names none, or a local
    assigned what the read cannot type), what a function answers, and what a member of a class of the code holds or
    answers. Each is kept by the name it calls, and counted on its class only while some class of the code declares an
    operation of that name (``CallLinks``), since only then could the read have missed an edge. The span makes one and
    keeps it."""

    def __init__(self, file: "CodeFile", index: "CodeIndex") -> None:
        self._file = file
        self._index = index
        self._causes = file.receiver_causes
        # Why each name the span writes has no class, by the name.
        self._unknown: dict[str, str] = {}

    def keep_parameter(self, name: str, hint: str) -> None:
        """A parameter whose hint names no class of the code, untyped when it has none."""
        self._unknown.setdefault(name, self._causes.of_hint(hint))

    def names_a_local(self, name: str) -> bool:
        """Whether name is a parameter or a local of the span whose class the read cannot tell."""
        return name in self._unknown

    def keep_local(self, name: str, cause: str) -> None:
        """A local assigned what the read cannot type, for the cause its expression gives."""
        self._unknown.setdefault(name, cause)

    def of_head(self, head: str, called: bool) -> str:
        """Why the first name of a chain has no class: what the span knows of it, else an object from outside the code,
        else, for a function the code declares, what its return type says, else, for a module variable, what its module
        assigns it, else a name the read cannot reach."""
        if head in self._unknown:
            return self._unknown[head]
        if self._causes.is_outside(head):
            return self._causes.of_outside_name(head, called)
        if called:
            function = self._file.function_named(head)
            if function is not None:
                return self._causes.of_hint(function.get_fact("return_type"))
            return _naming(ON_UNTYPED_VALUES, frozenset({head}) if head.lstrip("_")[:1].isupper() else frozenset())
        return self._file.module_cause(head) or OTHERWISE

    def of_member(self, holders: "list[Node]", name: str, member: "Node | None", called: bool) -> str:
        """Why what a member of holders[0] (or a class it extends, holders[1:]) answers has no class: what its return
        type, its type, or the hint its holder keeps for the field says, and for a field with no hint, what its
        constructor or initializer assigns it; a member no class of the code declares is inherited from outside the code
        when the class extends a class the read does not hold."""
        if member is not None and called and member.type == "Operation":
            return self._index.file(member.source.file).receiver_causes.of_hint(member.get_fact("return_type"))
        for holder in holders:
            fields = holder.get_fact("held_fields") or {}
            if name in fields:
                return self._field_cause(holder, name, fields[name])
        if member is not None:
            return self._index.file(member.source.file).receiver_causes.of_hint(member.get_fact("value_type"))
        held = {holder.name for holder in holders}
        written = (str(base).split("[")[0].split("<")[0].strip().rsplit(".", 1)[-1] for holder in holders for base in holder.get_fact("bases") or [])
        return ON_WHAT_OUTSIDE_OBJECTS_GIVE if any(base not in held for base in written) else OTHERWISE

    def _field_cause(self, holder: "Node", name: str, hint: str) -> str:
        """Why a field of holder has no class: what its hint says, or, with no hint, what is assigned to it."""
        if hint:
            return self._index.file(holder.source.file).receiver_causes.of_hint(hint)
        return self._index.answers.field_cause(holder, name) or ON_UNTYPED_VALUES

    def count(self, unjoined: dict[str, dict[str, int]], name: str, cause: str) -> None:
        """Count a call of name, on a receiver of no class the read can tell, under its cause."""
        counted = unjoined.setdefault(name, {})
        kept = ON_OUTSIDE_OBJECTS if cause in OUTSIDE_CAUSES else cause
        counted[kept] = counted.get(kept, 0) + 1
