"""The imports of one Python file, read from its syntax tree, and the file's lines with imports put in, moved or read.

A base given to a class through its tools, such as ``ooad-class.set_bases``, needs its import, or the module no longer
loads; *PythonImports* says which names the file already has, and where an import goes: after the file's last import at
its top level, parted by a blank line from a group of another top-level package, else after its doc comment and its
``from __future__`` import, else at the top (card 88e7d1e8f98d). A class moved to another file (``ooad-class.move_to``)
takes the imports its lines read with it, and each file that imported it from its old module imports it from its new
one (card fd950eebb615)."""

from __future__ import annotations

import ast
import builtins
import io
import sys
import tokenize
from collections.abc import Iterable, Iterator
from pathlib import PurePosixPath
from typing import NamedTuple

from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource
from cdd_guidance.practices.clean_engineering.model.python.doc_lines import LINE_WIDTH, doc_comment_lines
from cdd_guidance.practices.clean_engineering.model.python.package_imports import with_what_stood_beside

_FUTURE = "__future__"


class ReadImports(NamedTuple):
    """The imports lines of a file read, one statement for one name: those the file runs as it loads, and those it
    writes under ``if TYPE_CHECKING:``, for its type annotations alone."""

    lines: list[str]
    type_lines: list[str]


class PythonImports:
    """The imports of file, a Python file by its path from the project, by which its relative imports are read, whose
    lines are lines, each without its line ending; a file that is not valid Python is refused (*UnreadableSource*).
    read_from is the folder its package is imported from, such as `src/`, when that is not the project's own."""

    def __init__(self, lines: list[str], file: str, read_from: str = "") -> None:
        self._lines = list(lines)
        self._file = file
        self._read_from = read_from
        try:
            self._tree = ast.parse("\n".join(lines))
        except SyntaxError as error:
            raise UnreadableSource(f"{file} is not valid Python at line {error.lineno}: {error.msg}") from error

    def has(self, name: str) -> bool:
        """Whether name can be read in the file without an import: a builtin, or a name the file imports, declares or
        assigns at its top level."""
        return self.is_builtin(name) or name in self._names()

    @staticmethod
    def is_builtin(name: str) -> bool:
        return hasattr(builtins, name)

    @property
    def names_for_types(self) -> set[str]:
        """The names the file imports under ``if TYPE_CHECKING:``, for its type annotations alone."""
        checked = [each for statement in self._tree.body if _is_checking_types(statement) for each in ast.walk(statement)]
        return {_bound(alias) for each in checked if isinstance(each, (ast.Import, ast.ImportFrom)) for alias in each.names}

    def names_above(self, declared: str) -> set[str]:
        """The names the file gives at its top level above the class declared, which are there as the class is read;
        every one for a class that is not at its top level."""
        names: set[str] = set()
        for statement in self._tree.body:
            if isinstance(statement, ast.ClassDef) and statement.name == declared:
                return names
            names |= self._given_by(statement)
        return names

    def with_import(self, module: str, name: str) -> list[str]:
        """The file's lines with `from module import name` put in where its imports end; as they are when the file has
        name already."""
        return self.with_lines([f"from {module} import {name}"])

    def with_lines(self, imports: list[str]) -> list[str]:
        """The file's lines with each of imports, one import statement of one name, put in where its imports end, in
        their order; one whose name the file has already is left out, and so is a `from __future__` import, which goes
        first of all. As they are when every name is there."""
        lines = list(self._lines)
        for line in imports:
            lines = PythonImports(lines, self._file, self._read_from)._with_line(line)
        return lines

    def with_type_lines(self, imports: list[str]) -> list[str]:
        """The file's lines with each of imports put in under its ``if TYPE_CHECKING:``, which is written after its
        imports when it has none; one whose name the file has already is left out."""
        lines = list(self._lines)
        for line in imports:
            lines = PythonImports(lines, self._file, self._read_from)._with_type_line(line)
        return lines

    def _with_type_line(self, line: str) -> list[str]:
        statement = ast.parse(line).body[0]
        checked = [each for each in self._tree.body if _is_checking_types(each)]
        named = self._names() | self.names_for_types
        if all(_bound(alias) in named for alias in statement.names):
            return list(self._lines)
        joined = self._joined(statement, checked[0].body) if checked else None
        if joined is not None:
            return joined
        if checked:
            last = [each for each in checked[0].body if isinstance(each, (ast.Import, ast.ImportFrom))][-1:] or checked[0].body[:1]
            return [*self._lines[: last[0].end_lineno], f"{' ' * last[0].col_offset}{line}", *self._lines[last[0].end_lineno:]]
        imported = PythonImports(self.with_lines(["from typing import TYPE_CHECKING"]), self._file, self._read_from)
        at = imported._last_import().end_lineno
        return [*imported._lines[:at], "", "if TYPE_CHECKING:", f"    {line}", *imported._lines[at:]]

    def _with_line(self, line: str) -> list[str]:
        statement = ast.parse(line).body[0]
        if isinstance(statement, ast.ImportFrom) and statement.module == _FUTURE:
            return self._with_future(line)
        if all(self.has(_bound(alias)) for alias in statement.names):
            return list(self._lines)
        joined = self._joined(statement, [each for each in self._tree.body if not _is_checking_types(each)])
        if joined is not None:
            return joined
        last = self._last_import()
        if last is None:
            at = self._after_preamble()
            return [*self._lines[:at], line, "", *self._lines[at:]] if at else [line, "", *self._lines]
        among = self._among_its_group(statement, line)
        if among is not None:
            return among
        apart = [""] if _group(last) != _group(statement) else []
        return [*self._lines[:last.end_lineno], *apart, line, *self._lines[last.end_lineno:]]

    def _among_its_group(self, statement: ast.stmt, line: str) -> list[str] | None:
        """The file's lines with line, statement's import of the standard library, put among the file's opening imports
        of the standard library, after the last whose module comes before its own in the order of the alphabet, else
        before the first, or before the first other import with a blank line between, as isort groups them; none when
        no import of another group follows them, so line goes last (card dea1ebf31dac: `from typing import
        TYPE_CHECKING` was written after the project's own imports)."""
        opening = self._opening_imports()
        if _group(statement) != _STANDARD or not any(_group(each) != _STANDARD for each in opening):
            return None
        standard = [each for each in opening if _group(each) == _STANDARD]
        before = [each for each in standard if _module_named(each) <= _module_named(statement)]
        if before:
            return [*self._lines[: before[-1].end_lineno], line, *self._lines[before[-1].end_lineno:]]
        first = standard[0] if standard else opening[0]
        return [*self._lines[: first.lineno - 1], line, *([] if standard else [""]), *self._lines[first.lineno - 1:]]

    def _opening_imports(self) -> list[ast.Import | ast.ImportFrom]:
        """The file's opening imports, those before its first other statement, but for `from __future__`."""
        last = self._last_import()
        if last is None:
            return []
        return [each for each in self._tree.body if each.lineno <= last.lineno and _imports_names(each)]

    def _joined(self, statement: ast.stmt, among: list[ast.stmt]) -> list[str] | None:
        """The file's lines with the names statement imports put in the first `from` import of the same module among,
        statements of the file, as one written by hand imports them, in the order isort gives them when that import has
        them in it, else after its own; none when statement is no `from` import or among has no such import (card
        3558b4728417: a second `from harness.graph.node_batch import BatchEdit` was written under the first)."""
        if not isinstance(statement, ast.ImportFrom):
            return None
        module = self._absolute(statement)
        held = next((each for each in among if _takes_names(each) and self._absolute(each) == module), None)
        if held is None:
            return None
        bound = set(names_bound(held))
        names = [_spelled(alias) for alias in held.names]
        added = [_spelled(alias) for alias in statement.names if _bound(alias) not in bound]
        names = sorted([*names, *added], key=_import_order) if names == sorted(names, key=_import_order) else [*names, *added]
        indent = self._lines[held.lineno - 1][: held.col_offset]
        head = f"{indent}from {_dotted(held)} import "
        beside, lines = self._name_comments(held)
        one = f"{head}{', '.join(names)}"
        if held.lineno == held.end_lineno and len(one) <= LINE_WIDTH:
            written = [one]
        else:
            written = [f"{head}(", *(f"{indent}    {name},{f'  {beside[name]}' if name in beside else ''}" for name in names), f"{indent})"]
        return [*self._lines[: held.lineno - 1], *with_what_stood_beside(written, lines, held, indent), *self._lines[held.end_lineno:]]

    def _name_comments(self, held: ast.ImportFrom) -> tuple[dict[str, str], list[str]]:
        """The comment beside each name of held, an import over several lines, by the name as written, and the file's lines
        with those comments taken off, so the import written anew keeps each beside its name, and any other comment
        where it stood (card 09de17709a21: each was moved onto the closing line)."""
        if held.lineno == held.end_lineno:
            return {}, list(self._lines)
        statement = "\n".join(self._lines[held.lineno - 1: held.end_lineno])
        comments = {held.lineno + token.start[0] - 1: (token.start[1], token.string) for token in tokenize.generate_tokens(io.StringIO(statement).readline) if token.type == tokenize.COMMENT}
        named = {alias.lineno: _spelled(alias) for alias in held.names if alias.lineno != held.lineno}
        lines = list(self._lines)
        beside: dict[str, str] = {}
        for row, (column, comment) in comments.items():
            if row in named:
                beside[named[row]] = comment
                lines[row - 1] = lines[row - 1][:column].rstrip()
        return beside, lines

    def _with_future(self, line: str) -> list[str]:
        """The file's lines with the `from __future__` import line put in after its doc comment; as they are when it has
        one."""
        if any(isinstance(each, ast.ImportFrom) and each.module == _FUTURE for each in self._tree.body):
            return list(self._lines)
        doc = self._tree.body[0] if self._tree.body and _is_doc(self._tree.body[0]) else None
        at = doc.end_lineno if doc is not None else 0
        return [*self._lines[:at], *([""] if at else []), line, "", *self._lines[at:]]

    def modules_loaded(self) -> Iterator[str]:
        """Each module, in dots, an import of the file names that runs as the file is imported: one in no function, and
        not under ``if TYPE_CHECKING:``. A `from` import names its module and, as each name may be one, each name of it."""
        pending: list[ast.AST] = list(reversed(self._tree.body))
        while pending:
            statement = pending.pop()
            if isinstance(statement, ast.Import):
                yield from (alias.name for alias in statement.names)
            elif isinstance(statement, ast.ImportFrom):
                module = self._absolute(statement)
                yield from (each for each in (module, *(f"{module}.{alias.name}" for alias in statement.names)) if each.strip("."))
            elif isinstance(statement, ast.If) and _is_type_checking(statement.test):
                pending.extend(reversed(statement.orelse))
            elif not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                pending.extend(reversed(list(ast.iter_child_nodes(statement))))

    ## a class moved

    def lines_read_by(self, block: list[str], declared_in: str, apart_from: str) -> ReadImports:
        """The import, one statement for one name, each name the file binds at its top level needs where it is read by
        block, lines of this file declaring the class apart_from, once block is in another file: a name the file
        imports, as its import names it, relative ones from the module they name, and a name the file declares or
        assigns itself, from declared_in, the module of this file; `from __future__ import annotations` first, when the
        file has it; and those it imports under ``if TYPE_CHECKING:`` apart. A builtin and apart_from itself need none."""
        read = names_read(ast.parse("\n".join(block))) - {apart_from}
        found = [f"from {_FUTURE} import annotations"] if self.has_future_annotations else []
        typed: list[str] = []
        for statement in self._tree.body:
            if _is_checking_types(statement):
                typed.extend(line for each in statement.body for line in self._imports_of(each, read, declared_in))
            else:
                found.extend(self._imports_of(statement, read, declared_in))
        return ReadImports(list(dict.fromkeys(found)), list(dict.fromkeys(typed)))

    def _imports_of(self, statement: ast.stmt, read: set[str], declared_in: str) -> Iterator[str]:
        if isinstance(statement, ast.Import):
            yield from (f"import {_spelled(alias)}" for alias in statement.names if _bound(alias) in read)
        elif isinstance(statement, ast.ImportFrom) and statement.module != _FUTURE:
            module = self._absolute(statement)
            yield from (f"from {module} import {_spelled(alias)}" for alias in statement.names if _bound(alias) in read and alias.name != "*")
        else:
            yield from (f"from {declared_in} import {name}" for name in sorted(_declared(statement) & read))

    def with_name_moved(self, name: str, old: str, new: str) -> list[str]:
        """The file's lines with name, which a `from` import of it read from the module old, imported from the module new
        instead, just after that import, which keeps the other names it imports or goes when it imported name alone;
        every such import, under ``if TYPE_CHECKING:`` and in a function too, and by none where new is empty, as in
        the file name is now declared in. A star import of old, which gives the file name no more, has an import of it
        put after it when the file reads name or is a package's own, which passes it on. As they are when no import of
        it reads old. What stands beside such an import, as a comment does, stays (``with_what_stood_beside``). A
        relative import is read against the file's own module."""
        lines = list(self._lines)
        statements = [each for each in ast.walk(self._tree) if isinstance(each, ast.ImportFrom) and self._absolute(each) == old]
        for statement in sorted(statements, key=lambda each: each.lineno, reverse=True):
            taken = [alias for alias in statement.names if alias.name == name]
            starred = any(alias.name == "*" for alias in statement.names) and (self.reads(name) or PurePosixPath(self._file).stem == "__init__")
            if not taken and not starred:
                continue
            kept = [alias for alias in statement.names if alias.name != name]
            indent = lines[statement.lineno - 1][: statement.col_offset]
            written = [f"{indent}from {_dotted(statement)} import {', '.join(_spelled(alias) for alias in kept)}"] if kept else []
            moved = [f"{indent}from {new} import {_spelled(alias)}" for alias in taken] or [f"{indent}from {new} import {name}"]
            if not new:
                # A block left with nothing in it, such as a function's only line, keeps a statement.
                moved = [f"{indent}pass"] if indent.strip() == "" and indent and not kept else []
            lines[statement.lineno - 1: statement.end_lineno] = with_what_stood_beside([*written, *moved], lines, statement, indent)
        return lines

    def reads(self, name: str) -> bool:
        """Whether a statement of the file other than its imports reads name."""
        return any(name in names_read(statement) for statement in self._tree.body if not isinstance(statement, (ast.Import, ast.ImportFrom)))

    def needs_as_it_loads(self, name: str) -> bool:
        """Whether the file reads name while it is imported, as a class's base, a decorator, a default value or a
        module variable does: outside every function's body, and outside its type annotations when it has `from
        __future__ import annotations`, which leaves them unread."""
        return name in _names_loaded(self._tree, self.has_future_annotations)

    @property
    def declares_nothing(self) -> bool:
        """Whether the file holds nothing but its doc comment and its imports."""
        return all(_is_doc(each) or _is_checking_types(each) or isinstance(each, (ast.Import, ast.ImportFrom)) for each in self._tree.body)

    def _absolute(self, statement: ast.ImportFrom) -> str:
        """The module a `from` import reads, a relative one read against the file's own module."""
        if not statement.level:
            return statement.module or ""
        package = list(PurePosixPath(self._file.removeprefix(self._read_from)).parent.parts)
        package = package[: len(package) - statement.level + 1]
        return ".".join([*package, *([statement.module] if statement.module else [])])

    @property
    def has_future_annotations(self) -> bool:
        """Whether the file has `from __future__ import annotations`, so no type annotation is read as it loads."""
        return any(isinstance(each, ast.ImportFrom) and each.module == _FUTURE and any(alias.name == "annotations" for alias in each.names) for each in self._tree.body)

    def _names(self) -> set[str]:
        names: set[str] = set()
        for statement in self._tree.body:
            names |= self._given_by(statement)
        return names

    @staticmethod
    def _given_by(statement: ast.stmt) -> set[str]:
        """The names a top-level statement gives the file."""
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            return {_bound(alias) for alias in statement.names}
        return _declared(statement)

    def _last_import(self) -> ast.Import | ast.ImportFrom | None:
        """The last import of the file's opening imports, those before its first other statement, but for
        `from __future__`, which every other import follows anyway."""
        last = None
        for statement in self._tree.body:
            if _is_doc(statement) and last is None:
                continue
            if not isinstance(statement, (ast.Import, ast.ImportFrom)):
                break
            if not (isinstance(statement, ast.ImportFrom) and statement.module == _FUTURE):
                last = statement
        return last

    def _after_preamble(self) -> int:
        """The count of lines the file's doc comment and `from __future__` import take, with the blank line after them."""
        end = 0
        for statement in self._tree.body:
            is_future = isinstance(statement, ast.ImportFrom) and statement.module == _FUTURE
            if not (_is_doc(statement) or is_future):
                break
            end = statement.end_lineno or end
        if end and end < len(self._lines) and not self._lines[end].strip():
            end += 1
        return end

    def without_unread(self, imports: list[str]) -> list[str]:
        """The file's lines without each name of imports, import statements of one name each, that the file imports and
        no statement of it reads any more, the other names of that import kept and what stood beside it kept; an ``if
        TYPE_CHECKING:`` left importing nothing goes, and so does the import of TYPE_CHECKING once nothing reads it.
        As they are when every such name is still read (card dea1ebf31dac: a class moved out of a file left the
        imports only it read there)."""
        named = {_bound(alias) for line in imports for alias in ast.parse(line).body[0].names}
        unread = {name for name in named if not self.reads(name)}
        lines = list(self._lines)
        emptied = False
        for statement in reversed(self._tree.body):
            inner = statement.body if _is_checking_types(statement) else [statement]
            kept = {id(each): [alias for alias in each.names if _bound(alias) not in unread] for each in inner if _imports_names(each)}
            if not kept or all(len(names) == len(each.names) for each in inner if id(each) in kept for names in [kept[id(each)]]):
                continue
            if _is_checking_types(statement) and len(kept) == len(inner) and not any(kept.values()):
                lines = _taken_out(lines, statement.lineno, statement.end_lineno)
                emptied = True
                continue
            for each in reversed(inner):
                if id(each) in kept and len(kept[id(each)]) != len(each.names):
                    lines = _written_with(lines, each, kept[id(each)])
        if emptied:
            return PythonImports(lines, self._file, self._read_from).without_unread(["from typing import TYPE_CHECKING"])
        return lines

    def opening_doc_for(self, block: list[str]) -> list[str]:
        """The doc comment a new file that block, lines declaring one class, is moved into opens with, as this file opens
        with one: the class's name, then the first sentence of its own doc comment; none when this file has no doc
        comment, so a file moved out of one written without them is written without one too (card dea1ebf31dac)."""
        if not (self._tree.body and _is_doc(self._tree.body[0])):
            return []
        declared = next((each for each in ast.parse("\n".join(block)).body if isinstance(each, ast.ClassDef)), None)
        if declared is None:
            return []
        said = " ".join((ast.get_docstring(declared) or "").split())
        first = said.split(". ")[0].rstrip(".")
        return doc_comment_lines(f"{declared.name}. {first}." if first else f"{declared.name}.", "")


def _is_type_checking(test: ast.expr) -> bool:
    """Whether test is `TYPE_CHECKING` or `typing.TYPE_CHECKING`, which is true for a type checker alone."""
    return (test.id if isinstance(test, ast.Name) else getattr(test, "attr", "")) == "TYPE_CHECKING"


def names_bound(statement: ast.Import | ast.ImportFrom) -> list[str]:
    """Each name an import statement gives the file it is in."""
    return [_bound(alias) for alias in statement.names]


def _imports_names(statement: ast.stmt) -> bool:
    """Whether statement imports names a file reads: any import but `from __future__`."""
    return isinstance(statement, ast.Import) or (isinstance(statement, ast.ImportFrom) and statement.module != _FUTURE)


def _written_with(lines: list[str], statement: ast.Import | ast.ImportFrom, kept: list[ast.alias]) -> list[str]:
    """lines with statement, an import, written importing kept alone, what stood beside it kept; taken out with the
    blank line it leaves doubled when it keeps none."""
    indent = lines[statement.lineno - 1][: statement.col_offset]
    names = ", ".join(_spelled(alias) for alias in kept)
    written = [f"{indent}from {_dotted(statement)} import {names}" if isinstance(statement, ast.ImportFrom) else f"{indent}import {names}"] if kept else []
    beside = with_what_stood_beside(written, lines, statement, indent)
    if beside:
        return [*lines[: statement.lineno - 1], *beside, *lines[statement.end_lineno:]]
    return _taken_out(lines, statement.lineno, statement.end_lineno)


def _taken_out(lines: list[str], first: int, last: int) -> list[str]:
    """lines without lines first to last, counted from 1, and without as many of the blank lines that then meet as the
    shorter of the two runs held, so imports keep one blank line between groups and a class keeps two above it."""
    left = [*lines[: first - 1], *lines[last:]]
    above = len(left[: first - 1]) - len(_without_blank_end(left[: first - 1]))
    below = next((at for at, line in enumerate(left[first - 1:]) if line.strip()), len(left) - first + 1)
    return [*left[: first - 1], *left[first - 1 + min(above, below):]] if first > 1 else left[below:]


def _without_blank_end(lines: list[str]) -> list[str]:
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def _is_checking_types(statement: ast.stmt) -> bool:
    return isinstance(statement, ast.If) and _is_type_checking(statement.test) and not statement.orelse


def _names_loaded(tree: ast.AST, annotations_unread: bool) -> set[str]:
    """Each name tree reads as it is run once, no function it declares called."""
    unread = {id(each) for each in annotations_of(tree)} if annotations_unread else set()
    names, pending = set(), [tree]
    while pending:
        node = pending.pop()
        if id(node) in unread or (isinstance(node, ast.If) and _is_type_checking(node.test)):
            continue
        if isinstance(node, ast.Name):
            names.add(node.id)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            pending.extend([node.args, *getattr(node, "decorator_list", []), *([node.returns] if getattr(node, "returns", None) else [])])
        else:
            pending.extend(ast.iter_child_nodes(node))
    return names


def _is_doc(statement: ast.stmt) -> bool:
    return isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str)


def _bound(alias: ast.alias) -> str:
    """The name an import binds in the file: its alias, else the first part of what it imports."""
    return (alias.asname or alias.name).split(".")[0]


def _takes_names(statement: ast.stmt) -> bool:
    """Whether statement is a `from` import a name can be put in: not of `__future__`, and naming no star."""
    return isinstance(statement, ast.ImportFrom) and statement.module != _FUTURE and all(alias.name != "*" for alias in statement.names)


def _import_order(spelled: str) -> tuple[int, str]:
    """Where isort puts a name among those a `from` import names: its constants, then its classes, then the rest, each
    in the order of the alphabet."""
    name = spelled.split(" as ")[0]
    kind = 0 if name.isupper() and len(name) > 1 else 1 if name[:1].isupper() else 2
    return kind, name.lower()


def _spelled(alias: ast.alias) -> str:
    return f"{alias.name} as {alias.asname}" if alias.asname else alias.name


def _dotted(statement: ast.ImportFrom) -> str:
    """The module a `from` import names, as it is written, its leading dots and all."""
    return "." * statement.level + (statement.module or "")


def _declared(statement: ast.stmt) -> set[str]:
    """The names a top-level statement other than an import declares or assigns."""
    if isinstance(statement, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return {statement.name}
    if isinstance(statement, ast.Assign):
        return {target.id for target in statement.targets if isinstance(target, ast.Name)}
    if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
        return {statement.target.id}
    return set()


def names_read(tree: ast.AST) -> set[str]:
    """Each name tree reads: the names of its expressions, and those its type annotations write (*names_annotating*)."""
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} | names_annotating(tree)


def names_annotating(tree: ast.AST) -> set[str]:
    """Each name tree's type annotations write, as names or as text, such as `"Ledger"` or `list["Line"]`, which Python
    reads only once the annotation is."""
    read: set[str] = set()
    for annotation in annotations_of(tree):
        read |= {node.id for node in ast.walk(annotation) if isinstance(node, ast.Name)}
        for text in (node.value for node in ast.walk(annotation) if isinstance(node, ast.Constant) and isinstance(node.value, str)):
            try:
                read |= {node.id for node in ast.walk(ast.parse(text, mode="eval")) if isinstance(node, ast.Name)}
            except SyntaxError:
                continue
    return read


def annotations_of(tree: ast.AST) -> Iterator[ast.expr]:
    """Each type annotation tree writes: of a parameter, an answer, or a variable."""
    return annotations_among(ast.walk(tree))


def annotations_among(nodes: Iterable[ast.AST]) -> Iterator[ast.expr]:
    """Each type annotation of nodes, the nodes of a syntax tree a walk of it gave already."""
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None:
            yield node.returns
        if isinstance(node, ast.arg) and node.annotation is not None:
            yield node.annotation
        if isinstance(node, ast.AnnAssign):
            yield node.annotation


_STANDARD = "standard library"


def _group(statement: ast.stmt) -> str:
    """The group isort puts an import in: the standard library's, else the top-level package it reads from, empty for a
    relative import."""
    top = _top_package(statement)
    return _STANDARD if top in sys.stdlib_module_names else top


def _module_named(statement: ast.stmt) -> str:
    """The module an import names, by which isort orders the imports of one group."""
    if isinstance(statement, ast.Import):
        return statement.names[0].name
    return getattr(statement, "module", None) or ""


def _top_package(statement: ast.stmt) -> str:
    """The top-level package an import reads from; empty for a relative import."""
    if isinstance(statement, ast.Import):
        return statement.names[0].name.split(".")[0]
    if isinstance(statement, ast.ImportFrom):
        return (statement.module or "").split(".")[0] if not statement.level else ""
    return ""


def module_of(file: str) -> str:
    """The dotted module a Python file of the project, by its path from the project, is imported as."""
    parts = list(PurePosixPath(file).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)
