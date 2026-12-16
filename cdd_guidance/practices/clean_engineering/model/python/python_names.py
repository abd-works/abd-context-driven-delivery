"""PythonNames. Where the code of one Python file names a class or a member of an object, read from its syntax tree: an
import, a use, a type annotation written as text, a name `__all__` lists, and the parts of an f-string."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from functools import cached_property
from pathlib import Path

from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource
from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace, CopiedObject, ImportedName, ValueRead
from cdd_guidance.practices.clean_engineering.model.python.python_imports import annotations_among
from cdd_guidance.practices.clean_engineering.model.python.python_locals import PythonLocals, Way
from cdd_guidance.practices.clean_engineering.model.python.typing_names import TypingNames
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeSpan
from cdd_guidance.practices.source_code import ImportRoots

_FUTURE = "__future__"
# The modules whose `replace` copies an object with other values of its fields.
_COPYING = ("dataclasses", "copy")
_DECLARING = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_LITERALS = (ast.Constant, ast.JoinedStr, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
# The calls that take a class and the name of one of its members, as text: `patch.object(Line, "total")`.
_NAMING_A_MEMBER = ("object", "getattr", "setattr", "hasattr", "delattr")
_COMMENT = re.compile(r"\s+#[^'\"]*$")


class PythonNames(CodeNames):
    """The names a Python file writes; a file that is not valid Python is refused (*UnreadableSource*)."""

    def __init__(self, lines: list[str], file: str, root: Path, roots: ImportRoots | None = None) -> None:
        super().__init__(lines, file, root, roots)
        # The object each copy found is made of, by where the copy names the field.
        self._copied_at: dict[CodePlace, ast.expr] = {}
        # What is worked out of the file's locals, once for each part of it, and its lines each way they are written.
        self._parts: dict[int, ast.Module] = {}
        self._members: dict[str, list[ast.Attribute]] = {}
        self._locals: dict[tuple, PythonLocals] = {}
        self._written_ways: dict[tuple, list[str]] = {}
        try:
            tree = ast.parse("".join(lines))
        except SyntaxError as error:
            raise UnreadableSource(f"{file} is not valid Python at line {error.lineno}, so the names it writes cannot be changed: {error.msg}") from error
        # The file's nodes in the order ``ast.walk`` gives them, and by their kind, each kind's in that order: a rename
        # asks the nodes of a few kinds a dozen times for each file, and looking through every node for them, with the
        # walk, took 0.2 s of the rename of the class with the most arrows (card 80a52d31028f).
        self._nodes, self._of_kind = _walked(tree)

    def _of(self, *kinds: type) -> list:
        """The file's nodes of kinds, those of each kind in the order the walk met them."""
        return self._of_kind.get(kinds[0], []) if len(kinds) == 1 else [node for kind in kinds for node in self._of_kind.get(kind, ())]

    def members_named(self, name: str) -> set[CodePlace]:
        return {self._end_named(node) for node in self._reads_of(name)}

    def names_typing(self, place: CodePlace, member: str) -> set[str]:
        return {name for node in self._reads_of(member) if self._end_named(node) == place for name in self._typing.of(node.value)}

    def _reads_of(self, member: str) -> list[ast.Attribute]:
        """Each use of a member called member on an object."""
        if member not in self._members:
            self._members[member] = [node for node in self._of(ast.Attribute) if node.attr == member]
        return self._members[member]

    def names_given(self, classes: set[str]) -> set[str]:
        return self._typing.naming(classes)

    @cached_property
    def _typing(self) -> TypingNames:
        return TypingNames(self._nodes[0])

    def _called(self, class_name: str, files: set[str]) -> tuple[set[str], set[CodePlace]]:
        """Each name the file calls the class one of files declares or passes on as class_name by, and where it reaches
        the class through a module."""
        imported = {each.local for each in self._imported_from(files) if each.name == class_name}
        starred = any(each.name == "*" for each in self._imported_from(files))
        called = imported | ({class_name} if starred or (self._is_one_of(files) and not self._binds(class_name)) else set())
        return called, self.through_modules(class_name, files)

    def members_as_text(self, class_name: str, files: set[str], member: str) -> set[CodePlace]:
        called, reached = self._called(class_name, files)
        found: set[CodePlace] = set()
        for node in self._nodes:
            if isinstance(node, ast.Call) and len(node.args) > 1 and _last_name(node.func) in _NAMING_A_MEMBER:
                owner, named = node.args[:2]
                is_class = (isinstance(owner, ast.Name) and owner.id in called) or (isinstance(owner, ast.Attribute) and self._end_named(owner) in reached)
                if is_class and isinstance(named, ast.Constant) and named.value == member:
                    found.update(self._in_text(named, re.compile(rf"(?<!\w){re.escape(member)}(?!\w)")))
        return found | self._at_paths(files, f"{class_name}.{member}", len(class_name) + 1)

    def _at_paths(self, files: set[str], named: str, at: int = 0) -> set[CodePlace]:
        """Where a string is the path of named, a class or a member of one, through a module one of files is, as a
        patch writes it (`"billing.line.Line.total"`): the place at characters into named."""
        importer = self._file.relative_to(self._root).as_posix()
        modules = {each.replace("/", ".") for file in files if file.endswith(".py") for each in self._roots.modules_of(file, importer)}
        written = re.compile(rf"(?<=\.){re.escape(named)}(?!\w)")
        texts = (node for node in self._of(ast.Constant) if isinstance(node.value, str) and named in node.value)
        meant = (node for node in texts if any(re.match(rf"{re.escape(module)}\.{re.escape(named)}(?:\.\w+)*$", node.value) for module in modules))
        return {CodePlace(place.line, place.column + at) for node in meant for place in self._in_text(node, written)}

    def arguments_building(self, class_name: str, files: set[str], field: str, is_constructed: bool) -> set[CodePlace]:
        called, reached = self._called(class_name, files)

        def is_class(named: ast.expr) -> bool:
            return (isinstance(named, ast.Name) and named.id in called) or (isinstance(named, ast.Attribute) and self._end_named(named) in reached)

        def is_partial(made: ast.expr) -> bool:
            return isinstance(made, ast.Call) and _is_called(made.func, "partial") and bool(made.args) and is_class(made.args[0])

        # A name the code gives the class, or the class with some values given already, builds it too.
        given = [node for node in self._nodes if isinstance(node, ast.Assign) and (is_class(node.value) or is_partial(node.value))]
        called |= {target.id for node in given for target in node.targets if isinstance(target, ast.Name)}
        own = [node for node in self._nodes if isinstance(node, ast.ClassDef) and node.name == class_name and class_name in called and self._is_one_of(files)]
        inside = {id(node) for each in own for node in ast.walk(each) if isinstance(node, ast.Call)}
        found: set[CodePlace] = set()
        for node in self._nodes:
            if isinstance(node, ast.Call):
                builds = not is_constructed and (is_class(node.func) or is_partial(node))
                if builds or (id(node) in inside and (_is_super_constructor(node.func) if is_constructed else _is_own_class(node.func))):
                    found |= self._given(node, field)
            elif isinstance(node, ast.MatchClass) and is_class(node.cls):
                found |= {place for name, pattern in zip(node.kwd_attrs, node.kwd_patterns) if name == field for place in self._before(pattern, field)}
        return found

    def given_in_class(self, lines: range, field: str) -> set[CodePlace]:
        declared = (node for node in self._nodes if isinstance(node, ast.ClassDef) and node.lineno in lines and node.end_lineno in lines)
        own = next((node for node in declared if _first_line(node) == lines.start or node.lineno == lines.start), None)
        given = [each for node in (own.body if own is not None else ()) if isinstance(node, ast.Assign) for target in node.targets for each in ast.walk(target)]
        return {self._at(target.lineno, target.col_offset) for target in given if isinstance(target, ast.Name) and target.id == field}

    def copies_giving(self, field: str) -> set[CopiedObject]:
        modules = dict(self._modules())
        copying = {name for name, module in modules.items() if module in [f"{each}.replace" for each in _COPYING]}
        copies: set[CopiedObject] = set()
        for node in (each for each in self._nodes if isinstance(each, ast.Call)):
            func, copied = node.func, node.args[0] if node.args else None
            if isinstance(func, ast.Attribute) and func.attr == "_replace":
                copied = func.value
            elif not (isinstance(func, ast.Name) and func.id in copying) and not (
                isinstance(func, ast.Attribute) and func.attr == "replace" and _reached(func.value, modules) in _COPYING
            ):
                continue
            if copied is not None:
                written = " ".join((ast.get_source_segment("".join(self._lines), copied) or "").split())
                places = self._given(node, field)
                self._copied_at.update(dict.fromkeys(places, copied))
                copies |= {CopiedObject(written, place) for place in places}
        return copies

    @property
    def code(self) -> str:
        return CodeSpan.code_of("".join(self._lines))

    def code_line(self, line: int) -> str:
        return _COMMENT.sub("", self._lines[line - 1])

    def values_at(self, place: CodePlace, member: str, scope: range, is_read_apart: bool) -> list[ValueRead] | None:
        named = next((node for node in self._reads_of(member) if self._end_named(node) == place), None)
        return self._values(named.value if named is not None else None, place, member, is_read_apart)

    def values_of(self, copied: CopiedObject, member: str, is_read_apart: bool) -> list[ValueRead] | None:
        return self._values(self._copied_at[copied.place], copied.place, member, is_read_apart)

    def _values(self, used: ast.expr | None, place: CodePlace, member: str, is_read_apart: bool) -> list[ValueRead] | None:
        """The use of the object used says, at place, once for each value its locals may have there (*PythonLocals*)."""
        if used is None:
            return [ValueRead(self._lines, place, "")]
        if isinstance(used, _LITERALS):
            return []
        part = self._part_around(place.line)
        key = (id(part), member, is_read_apart)
        if key not in self._locals:
            self._locals[key] = PythonLocals(part, self._at, member, is_read_apart)
        locals_of = self._locals[key]
        ways = locals_of.ways_of(used)
        return None if ways is None else [self._value_read(locals_of, used, place, way, key) for way in ways]

    def _value_read(self, locals_of: PythonLocals, used: ast.expr, place: CodePlace, way: Way, key: tuple) -> ValueRead:
        declared = self._value_read(locals_of, used, place, way.declared, key) if way.declared is not None else None
        kept = (*key, way.key)
        if kept not in self._written_ways:
            self._written_ways[kept] = locals_of.written(self._lines, way)
        return ValueRead(self._written_ways[kept], locals_of.moved(place, way), locals_of.text_of(used, way), kept, declared, tuple(locals_of.handed(used, way)), locals_of.names_behind(used))

    def _part_around(self, line: int) -> ast.Module:
        """The module with, of the functions and classes it declares, only what is around line: no other gives a local
        there a value."""
        path = []
        body = self._nodes[0].body
        while (held := next((each for each in body if isinstance(each, _DECLARING) and _first_line(each) <= line <= each.end_lineno), None)) is not None:
            path.append(held)
            body = held.body if isinstance(held, ast.ClassDef) else []
        innermost = id(path[-1]) if path else 0
        if innermost not in self._parts:
            kept: ast.stmt | None = None
            for declared in reversed(path):
                if isinstance(declared, ast.ClassDef):
                    within = _alone(declared.body, kept)
                    kept = ast.copy_location(ast.ClassDef(**{field: getattr(declared, field) for field in declared._fields if field != "body"}, body=within), declared)
                else:
                    kept = declared
            self._parts[innermost] = ast.Module(_alone(self._nodes[0].body, kept), [])
        return self._parts[innermost]

    def _given(self, call: ast.Call, field: str) -> set[CodePlace]:
        """Where call names field as an argument."""
        return {self._at(each.lineno, each.col_offset) for each in call.keywords if each.arg == field}

    def _before(self, pattern: ast.pattern, field: str) -> Iterator[CodePlace]:
        """Where field is named just before pattern, the one a `case` gives it, on the same line."""
        at = self._at(pattern.lineno, pattern.col_offset)
        named = re.search(rf"\b{re.escape(field)}\s*=\s*$", self._lines[at.line - 1][: at.column])
        if named is not None:
            yield CodePlace(at.line, named.start())

    def _imported_from(self, files: set[str]) -> list[ImportedName]:
        statements = [each for each in self._from_imports() if self._reads(f"from {_module(each)} import Named", files)]
        return [ImportedName(alias.name, alias.asname or alias.name, self._at(alias.lineno, alias.col_offset)) for each in statements for alias in each.names]

    def _bound(self, name: str) -> set[CodePlace]:
        """Where the file gives name to something: an import, a parameter, a function or a class, but for one of a class,
        whose name is reached on the class alone."""
        members = {id(each) for node in self._of(ast.ClassDef) for each in node.body}
        found = {self._at(node.lineno, node.col_offset) for node in self._of(*_DECLARING) if node.name == name and id(node) not in members}
        found |= {self._at(node.lineno, node.col_offset) for node in self._of(ast.arg) if node.arg == name}
        found |= {self._at(node.lineno, node.col_offset) for node in self._of(ast.ExceptHandler, ast.MatchAs, ast.MatchStar) if node.name == name}
        imports = self._of(ast.Import, ast.ImportFrom)
        return found | {self._at(node.lineno, node.col_offset) for node in imports for alias in node.names if (alias.asname or alias.name.split(".")[0]) == name}

    def _starred_from(self, files: set[str]) -> list[CodePlace]:
        starred = [each for each in self._from_imports() if any(alias.name == "*" for alias in each.names)] if files else []
        return [self._at(each.lineno, each.col_offset) for each in starred if self._reads(f"from {_module(each)} import Named", files)]

    def _beside_module(self, new: str, old: str) -> CodePlace | None:
        if self._file.stem != "__init__" or not (self._file.with_name(f"{new}.py").is_file() or (self._file.parent / new).is_dir()):
            return None
        return min((self._at(node.lineno, node.col_offset) for node in self._from_imports() if any(alias.name in (old, "*") for alias in node.names)), default=CodePlace(1, 0))

    def _binds(self, name: str) -> bool:
        return any((alias.asname or alias.name) == name for each in self._from_imports() for alias in each.names)

    def _as_text(self, name: str, files: set[str]) -> set[CodePlace]:
        return self._at_paths(files, name)

    def names_as_code(self, name: str) -> bool:
        # A name, a member reached through a module, or a type annotation or `__all__` written as text: a string
        # anywhere else, such as a toolset's name a spec serves, links the file to no class.
        return bool(self._reads_of(name)) or bool(self._uses(name))

    def _uses(self, name: str) -> set[CodePlace]:
        named = {self._at(node.lineno, node.col_offset) for node in self._of(ast.Name) if node.id == name}
        written = re.compile(rf"(?<![\w.]){re.escape(name)}(?!\w)")
        return named | {place for text in self._names_as_text for place in self._in_text(text, written)}

    def through_modules(self, name: str, files: set[str]) -> set[CodePlace]:
        modules = dict(self._modules())
        found = {}
        for node in self._of(ast.Attribute):
            if node.attr == name and (module := _reached(node.value, modules)):
                found.setdefault(module, set()).add(self._end_named(node))
        return {place for module, places in found.items() if self._reads(f"from {module} import Named", files) for place in places}

    def _from_imports(self) -> list[ast.ImportFrom]:
        return [node for node in self._of(ast.ImportFrom) if node.module != _FUTURE]

    def _modules(self) -> Iterator[tuple[str, str]]:
        """Each name the file gives a module it imports, with the module, in dots."""
        for node in self._of(ast.Import):
            for alias in node.names:
                named = alias.name if alias.asname else alias.name.split(".")[0]
                yield alias.asname or named, named
        for node in self._from_imports():
            module = _module(node)
            yield from ((alias.asname or alias.name, f"{module}{'' if module.endswith('.') else '.'}{alias.name}") for alias in node.names)

    @cached_property
    def _names_as_text(self) -> list[ast.Constant]:
        """Each string that names classes: in a type annotation, or among the names `__all__` lists; found once, since
        a rename asks it of every class name, once to check and again to write (card 70f94bcaf3b0)."""
        assigned = (node for node in self._nodes if isinstance(node, (ast.Assign, ast.AugAssign)))
        listed = [node.value for node in assigned if any(isinstance(each, ast.Name) and each.id == "__all__" for each in getattr(node, "targets", None) or [node.target])]
        return [node for holder in (*annotations_among(self._nodes), *listed) for node in ast.walk(holder) if isinstance(node, ast.Constant) and isinstance(node.value, str)]

    def _in_text(self, text: ast.Constant, written: re.Pattern) -> Iterator[CodePlace]:
        first, last = self._at(text.lineno, text.col_offset), self._at(text.end_lineno, text.end_col_offset)
        for line in range(first.line, last.line + 1):
            start = first.column if line == first.line else 0
            end = last.column if line == last.line else len(self._lines[line - 1])
            yield from (CodePlace(line, found.start()) for found in written.finditer(self._lines[line - 1], start, end))

    def _end_named(self, node: ast.Attribute) -> CodePlace:
        """Where the member node reaches is written, the last name of it."""
        end = self._at(node.end_lineno, node.end_col_offset)
        return CodePlace(end.line, end.column - len(node.attr))

    def _at(self, line: int, offset: int) -> CodePlace:
        """The place at offset, which a syntax tree counts in bytes."""
        return CodePlace(line, len(self._lines[line - 1].encode("utf-8")[:offset].decode("utf-8")))


def _first_line(declared: ast.stmt) -> int:
    """The line a function or a class starts on, its first decorator's when it has one."""
    return min([declared.lineno, *(each.lineno for each in declared.decorator_list)])


def _alone(body: list[ast.stmt], kept: ast.stmt | None) -> list[ast.stmt]:
    """body without the functions and classes it declares, but for kept, in place of the one it copies."""
    return [kept if kept is not None and each.lineno == kept.lineno else each for each in body if not isinstance(each, _DECLARING) or kept is not None and each.lineno == kept.lineno]


def _is_called(func: ast.expr, name: str) -> bool:
    return (func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")) == name


def _last_name(func: ast.expr) -> str:
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""


def _is_own_class(func: ast.expr) -> bool:
    """Whether func is the class the code is written in, as it names itself: `cls`, `type(self)`, `self.__class__`."""
    return ast.unparse(func) in ("cls", "type(self)", "self.__class__")


def _is_super_constructor(func: ast.expr) -> bool:
    return isinstance(func, ast.Attribute) and func.attr == "__init__" and isinstance(func.value, ast.Call) and _is_called(func.value.func, "super")


def _module(statement: ast.ImportFrom) -> str:
    """The module a `from` import names, as it is written, its leading dots and all."""
    return "." * statement.level + (statement.module or "")


def _reached(value: ast.expr, modules: dict[str, str]) -> str:
    """The module value is, in dots, when it is one the file imports or one under it, `shop.ledger`; none otherwise."""
    if isinstance(value, ast.Name):
        return modules.get(value.id, "")
    if isinstance(value, ast.Attribute) and (holder := _reached(value.value, modules)):
        return f"{holder}.{value.attr}"
    return ""


def _walked(tree: ast.AST) -> tuple[list[ast.AST], dict[type, list[ast.AST]]]:
    """Every node of tree, in the order ``ast.walk`` gives them, one breadth after another, and by their kind: the same
    walk made without its generators, which took two thirds of reading a file's names."""
    nodes: list[ast.AST] = [tree]
    of_kind: dict[type, list[ast.AST]] = {}
    for node in nodes:
        of_kind.setdefault(type(node), []).append(node)
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, ast.AST):
                nodes.append(value)
            elif isinstance(value, list):
                nodes.extend(each for each in value if isinstance(each, ast.AST))
    return nodes, of_kind
