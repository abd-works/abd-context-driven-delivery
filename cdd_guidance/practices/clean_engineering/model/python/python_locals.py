"""PythonLocals. Which values a local of a Python file may have where the code uses it, so a call on a local given
objects of two classes is read as each class's where it is that class's (card e8ba6f4fecb3). The practice's reading
takes a local to be what its first assignment says, wherever it is used; here the file is written again with each value
a local is given under a name of its own, one way for each value a use may have, and that reading reads each of them."""

from __future__ import annotations

import ast
import copy
from collections.abc import Callable, Iterable, Iterator
from itertools import product
from typing import NamedTuple

from cdd_guidance.practices.clean_engineering.model.code_names import CodePlace
from cdd_guidance.practices.clean_engineering.model.python.handed_objects import HandedObjects

# The most ways of writing a file a use is read in; a use with more is one the code does not tell.
_MOST_WAYS = 16
# The names of the object itself, which are no local's.
_OWN_OBJECT = frozenset({"self", "cls"})
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)
# Where a part of the syntax tree starts and ends, each as its line and its offset in bytes.
_Span = tuple[int, int, int, int]
# A change to one line: the line, where it starts and ends there, and what is written in its place.
_Edit = tuple[int, int, int, str]


class LocalValue:
    """One value a local is given: the name it is written under, none for the local's own, the expression that gives
    it, and, for a local a check says is of one class, that class and the values it had before the check. is_each says
    it is one of what that expression holds, as a loop's local is."""

    def __init__(self, name: str | None, given_by: ast.expr | None = None, before: "frozenset[LocalValue]" = frozenset()) -> None:
        self.name = name
        self.is_each = False
        self.given_by = given_by
        self.before = before
        self.checked_as: ast.expr | None = None

    @property
    def is_nothing(self) -> bool:
        """Whether it is written as a constant, such as None, which has no member of the code."""
        return isinstance(self.given_by, ast.Constant)


# The value of a name nothing in its function gives it: a parameter, an import, a name of the module.
_OWN_NAME = LocalValue(None)
_Values = dict[str, "frozenset[LocalValue]"]


class _Scope:
    """One function, class or module: the locals its hints declare, the names it says are another scope's, and every
    value its code gives a local, in order."""

    def __init__(self, renames: bool, is_function: bool) -> None:
        self.renames = renames
        self.is_function = is_function
        self.declared: dict[str, LocalValue] = {}
        self.elsewhere: set[str] = set(_OWN_OBJECT)
        self.given: list[tuple[str, frozenset[LocalValue]]] = []
        # The functions declared in it, each with the values at its declaration and how many were given by then.
        self.functions: list[tuple[ast.AST, _Values, int]] = []
        self.breaks: list[list[_Values]] = []
        self.continues: list[list[_Values]] = []


class _Use:
    """One place the code uses a local, or a field of one: the values it may have there, and the one its type hint
    declares; of a field, the use of the local that holds it."""

    def __init__(self, scope: _Scope, key: str, holder: "_Use | None" = None) -> None:
        self._scope = scope
        self._key = key
        self.holder = holder
        self._reaching: set[LocalValue] = set()

    def reached_by(self, values: Iterable[LocalValue]) -> None:
        self._reaching.update(values)

    @property
    def values(self) -> list[LocalValue]:
        """Each value it may have, but for nothing when it may be something."""
        reaching = sorted(self._reaching, key=lambda value: value.name or "")
        return [value for value in reaching if not value.is_nothing] or reaching or [self.declared or _OWN_NAME]

    @property
    def declared(self) -> LocalValue | None:
        return self._scope.declared.get(self._key)


class Way:
    """One way of writing a file: the value each use of a local with several has in it. declared is the same way with
    the value the local's type hint declares, read when the value it has says no class."""

    def __init__(self, chosen: dict[_Use, LocalValue]) -> None:
        self.chosen = chosen
        self.declared: Way | None = None
        self.edits: list[_Edit] | None = None

    @property
    def key(self) -> frozenset:
        """What tells it from another way of writing the same file."""
        return frozenset((id(use), id(value)) for use, value in self.chosen.items())

    def value_of(self, use: _Use) -> LocalValue:
        return self.chosen.get(use) or use.values[0]


class _Given(NamedTuple):
    """What is written before a statement: value's name, with its type hint or the expression that gives it."""

    value: LocalValue
    hint: ast.expr | None
    given_by: ast.expr | None


class PythonLocals:
    """The locals of the file whose syntax tree is tree: at finds the place of an offset the tree counts in bytes;
    member is the one asked about, whose own reads are no local's; functions_read_apart says whether the reading reads
    each function of the file on its own, with the types of its parameters."""

    def __init__(self, tree: ast.Module, at: Callable[[int, int], CodePlace], member: str, functions_read_apart: bool) -> None:
        self._at = at
        self._member = member
        self._functions_read_apart = functions_read_apart
        self._uses: dict[_Span, _Use] = {}
        # Each value by the part of the code that gives it, so a loop read twice gives the same ones.
        self._values: dict[tuple, LocalValue] = {}
        # The name each assigned local is written under, and what is written before each statement.
        self._targets: dict[_Span, str] = {}
        self._before: dict[_Span, dict[str, _Given]] = {}
        self._statement: ast.stmt | None = None
        self._module_names = _given_several(tree)
        self._scope = _Scope(renames=True, is_function=False)
        self._read_scope(tree.body, {name: frozenset() for name in self._module_names})

    ## the ways a use is read

    def ways_of(self, written: ast.expr) -> list[Way] | None:
        """Each way of writing the file that gives the object written one value it may have where it is; none when there
        are too many."""
        head = self._head_of(written)
        if head is None:
            return [Way({})]
        several = [use for use in self._uses_behind(head) if len(use.values) > 1]
        total = 1
        for use in several:
            total *= len(use.values)
        if total > _MOST_WAYS:
            return None
        ways = [Way(dict(zip(several, chosen))) for chosen in product(*(use.values for use in several))]
        for way in ways:
            if head.declared is not None and way.value_of(head) is not head.declared:
                way.declared = Way({**way.chosen, head: head.declared})
        return ways

    def written(self, lines: list[str], way: Way) -> list[str]:
        """The file's lines written that way, each on its own line."""
        written = list(lines)
        for line, start, end, new in reversed(self._edits(way)):
            written[line - 1] = f"{written[line - 1][:start]}{new}{written[line - 1][end:]}"
        return written

    def moved(self, place: CodePlace, way: Way) -> CodePlace:
        """Where place is once the file is written that way."""
        shift = sum(len(new) - (end - start) for line, start, end, new in self._edits(way) if line == place.line and end <= place.column)
        return CodePlace(place.line, place.column + shift)

    def text_of(self, expression: ast.expr, way: Way) -> str:
        """The expression, on one line, as that way writes it."""
        return ast.unparse(_Renamed(self._names(way)).visit(copy.deepcopy(expression)))

    def names_behind(self, expression: ast.expr) -> frozenset[str]:
        """Each name the code reaches expression through: its own, and those of what gives its locals their values, or
        says what they are."""
        head = self._head_of(expression)
        values = [value for use in (self._uses_behind(head) if head is not None else ()) for value in use.values]
        given = [each for value in values for each in (value.given_by, value.checked_as) if each is not None]
        nodes = [node for each in (expression, *given) for node in ast.walk(each)]
        return frozenset(node.id if isinstance(node, ast.Name) else node.attr for node in nodes if isinstance(node, (ast.Name, ast.Attribute)))

    def handed(self, expression: ast.expr, way: Way) -> list[str | None]:
        """The objects that the one expression is may be one of, as that way writes them, when it is answered by a
        function that answers what it is handed, or is one of a list's (*HandedObjects*); none named is None."""
        return [self.text_of(each, way) if each is not None else None for each in self._handed(expression, way, [])]

    def _handed(self, expression: ast.expr, way: Way, seen: list[LocalValue]) -> list[ast.expr | None]:
        """The same as expressions, each local among them followed to what gives it its value; seen are those followed."""
        held = expression.value if isinstance(expression, ast.Subscript) else expression
        use = self._uses.get(_span(held)) if isinstance(held, (ast.Name, ast.Attribute)) else None
        value = way.value_of(use) if use is not None else None
        if value is None or value.given_by is None or value in seen:
            every = HandedObjects(expression, False).every
        else:
            every = HandedObjects(value.given_by, value.is_each or held is not expression).every
        return [last for each in every for last in (each is not None and self._handed(each, way, [*seen, *([value] if value else [])]) or [each])]

    def _head_of(self, written: ast.expr) -> _Use | None:
        """The use of the local, or of the field of one, the chain written starts with."""
        while True:
            use = self._uses.get(_span(written)) if isinstance(written, (ast.Name, ast.Attribute)) else None
            if use is not None and (use.holder is None or any(value is not _OWN_NAME for value in use.values)):
                return use
            if isinstance(written, (ast.Attribute, ast.Subscript)):
                written = written.value
            elif isinstance(written, ast.Call):
                written = written.func
            else:
                return None

    def _uses_behind(self, head: _Use) -> list[_Use]:
        """head, then each use the expressions that give its values make, at any depth."""
        found, waiting = [head], [head]
        while waiting:
            use = waiting.pop()
            given_by = [node for value in use.values if value.given_by is not None for node in ast.walk(value.given_by)]
            behind = [self._uses.get(_span(node)) for node in given_by if isinstance(node, (ast.Name, ast.Attribute))]
            for each in (use.holder, *behind):
                if each is not None and each not in found:
                    found.append(each)
                    waiting.append(each)
        return found

    def _names(self, way: Way) -> dict[_Span, str]:
        """The name that way writes each local under, wherever it is used or assigned, but for its own."""
        used = {span: way.value_of(use).name for span, use in self._uses.items()}
        return {span: name for span, name in {**used, **self._targets}.items() if name is not None}

    def _edits(self, way: Way) -> list[_Edit]:
        if way.edits is None:
            edits = []
            for span, name in self._names(way).items():
                if span[0] == span[2]:
                    start, end = self._at(span[0], span[1]), self._at(span[2], span[3])
                    edits.append((start.line, start.column, end.column, name))
            for span, given in self._before.items():
                start = self._at(span[0], span[1])
                edits.append((start.line, start.column, start.column, "".join(f"{self._statement_giving(each, way)}; " for each in given.values())))
            way.edits = _apart(edits)
        return way.edits

    def _statement_giving(self, given: _Given, way: Way) -> str:
        if given.hint is not None:
            return f"{given.value.name}: {ast.unparse(given.hint)} = None"
        return f"{given.value.name} = {self.text_of(given.given_by, way)}"

    ## the code read in the order it runs

    def _read_scope(self, body: list[ast.stmt], values: _Values) -> None:
        """Read body, then each function declared in it, which may run any time after: with the values its names had
        where it is declared, and each given after."""
        scope = self._scope
        self._block(body, values)
        for function, held, count in scope.functions:
            later = dict(held)
            for key, given in scope.given[count:]:
                later[key] = later.get(key, frozenset()) | given
            self._read_function(function, later, is_inside=scope.is_function)

    def _read_function(self, function: ast.AST, held: _Values, is_inside: bool) -> None:
        outer, self._scope = self._scope, _Scope(renames=True, is_function=True)
        statement, self._statement = self._statement, function
        values = {key: given for key, given in held.items() if "." not in key}
        values.update({node.id: frozenset() for node in _of_own_scope(function.body) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)})
        for argument in _arguments_of(function.args):
            if argument.arg in _OWN_OBJECT or self._functions_read_apart and not is_inside:
                values[argument.arg] = frozenset({_OWN_NAME})
                if argument.annotation is not None:
                    self._scope.declared[argument.arg] = _OWN_NAME
            else:
                self._give_argument(argument, values)
        self._read_scope(function.body, values)
        self._scope, self._statement = outer, statement

    def _give_argument(self, argument: ast.arg, values: _Values) -> None:
        """An argument of a function the reading reads no parameters of: a local its hint alone types."""
        value = self._value_of(argument, argument.arg)
        self._targets[_span(argument)] = value.name
        values[argument.arg] = frozenset({value})
        if argument.annotation is not None:
            self._scope.declared[argument.arg] = value
            self._write_before(_Given(value, argument.annotation, None))

    def _block(self, body: list[ast.stmt], values: _Values | None) -> _Values | None:
        """The values after body is run from values; none when it never gets to its end."""
        for statement in body:
            if values is None:
                return None
            held, self._statement = self._statement, statement
            values = self._run(statement, dict(values))
            self._statement = held
        return values

    def _run(self, node: ast.stmt, values: _Values) -> _Values | None:
        running = getattr(self, f"_run_{type(node).__name__.lower()}", None)
        return running(node, values) if running is not None else self._run_in_order(node, values)

    def _run_in_order(self, node: ast.stmt, values: _Values) -> _Values:
        for child in ast.iter_child_nodes(node):
            self._read(child, values)
        return values

    def _run_return(self, node: ast.Return | ast.Raise, values: _Values) -> None:
        self._run_in_order(node, values)

    _run_raise = _run_return

    def _run_break(self, node: ast.Break, values: _Values) -> None:
        self._scope.breaks[-1].append(values)

    def _run_continue(self, node: ast.Continue, values: _Values) -> None:
        self._scope.continues[-1].append(values)

    def _run_global(self, node: ast.Global | ast.Nonlocal, values: _Values) -> _Values:
        self._scope.elsewhere.update(node.names)
        return {**values, **{name: frozenset({_OWN_NAME}) for name in node.names}}

    _run_nonlocal = _run_global

    def _run_import(self, node: ast.Import | ast.ImportFrom, values: _Values) -> _Values:
        for alias in node.names:
            self._give(alias.asname or alias.name.split(".")[0], frozenset({_OWN_NAME}), values)
        return values

    _run_importfrom = _run_import

    def _run_assign(self, node: ast.Assign, values: _Values) -> _Values:
        self._read(node.value, values)
        for target in node.targets:
            self._assign(target, node.value, values, is_read=len(node.targets) == 1)
        return values

    def _run_annassign(self, node: ast.AnnAssign, values: _Values) -> _Values:
        if node.value is not None:
            self._read(node.value, values)
        key = self._key_of(node.target)
        if key is None or not self._is_named_apart(key):
            return values
        value = self._value_of(node.target, key)
        self._scope.declared[key] = value
        if node.value is None:
            self._write_before(_Given(value, node.annotation, None))
        else:
            self._targets[_span(node.target)] = value.name
            self._give(key, frozenset({value}), values)
        return values

    def _run_assert(self, node: ast.Assert, values: _Values) -> _Values:
        return self._branches(node.test, values)[0]

    def _run_if(self, node: ast.If, values: _Values) -> _Values | None:
        held, not_held = self._branches(node.test, values)
        return _joined([self._block(node.body, held), self._block(node.orelse, not_held)])

    def _run_while(self, node: ast.While, values: _Values) -> _Values | None:
        def once(start: _Values) -> tuple[_Values | None, _Values]:
            held, not_held = self._branches(node.test, start)
            return self._block(node.body, held), not_held

        return self._looped(values, once, node.orelse)

    def _run_for(self, node: ast.For | ast.AsyncFor, values: _Values) -> _Values | None:
        self._read(node.iter, values)

        def once(start: _Values) -> tuple[_Values | None, _Values]:
            taken = dict(start)
            self._assign(node.target, node.iter, taken, is_part=True)
            return self._block(node.body, taken), start

        return self._looped(values, once, node.orelse)

    _run_asyncfor = _run_for

    def _looped(self, values: _Values, once: Callable[[_Values], tuple[_Values | None, _Values]], orelse: list[ast.stmt]) -> _Values | None:
        """The values after a loop, its body read until a pass gives no local a value it did not have."""
        scope, start, before = self._scope, values, None
        scope.breaks.append([])
        scope.continues.append([])
        while start != before:
            ended, left = once(dict(start))
            before, start = start, _joined([start, ended, *scope.continues[-1]])
        scope.continues.pop()
        return _joined([self._block(orelse, left), *scope.breaks.pop()])

    def _run_with(self, node: ast.With | ast.AsyncWith, values: _Values) -> _Values | None:
        for item in node.items:
            self._read(item.context_expr, values)
            if item.optional_vars is not None:
                self._assign(item.optional_vars, item.context_expr, values, is_part=True)
        return self._block(node.body, values)

    _run_asyncwith = _run_with

    def _run_try(self, node: ast.Try, values: _Values) -> _Values | None:
        count = len(self._scope.given)
        ended = self._block(node.body, values)
        # An error may stop the body after any of the values it gives.
        stopped = dict(values)
        for key, given in self._scope.given[count:]:
            stopped[key] = stopped.get(key, frozenset({_OWN_NAME})) | given
        ends = [self._block(node.orelse, ended)]
        for handler in node.handlers:
            caught = dict(stopped)
            if handler.type is not None:
                self._read(handler.type, caught)
            if handler.name:
                self._give(handler.name, frozenset({self._value_of(handler, handler.name)}), caught)
            ends.append(self._block(handler.body, caught))
        after = _joined(ends)
        finished = self._block(node.finalbody, _joined([stopped, *ends]) if node.finalbody else after)
        return finished if after is not None else None

    _run_trystar = _run_try

    def _run_match(self, node: ast.Match, values: _Values) -> _Values | None:
        self._read(node.subject, values)
        ends: list[_Values | None] = [values]
        for case in node.cases:
            held = dict(values)
            for pattern in ast.walk(case.pattern):
                name = getattr(pattern, "name", None) or getattr(pattern, "rest", None)
                if name:
                    self._give(name, frozenset({self._value_of(pattern, name)}), held)
            if case.guard is not None:
                held = self._branches(case.guard, held)[0]
            ends.append(self._block(case.body, held))
        return _joined(ends)

    def _run_functiondef(self, node: ast.FunctionDef | ast.AsyncFunctionDef, values: _Values) -> _Values:
        for each in (*node.decorator_list, *node.args.defaults, *(default for default in node.args.kw_defaults if default)):
            self._read(each, values)
        self._give(node.name, frozenset({_OWN_NAME}), values)
        self._scope.functions.append((node, dict(values), len(self._scope.given)))
        return values

    _run_asyncfunctiondef = _run_functiondef

    def _run_classdef(self, node: ast.ClassDef, values: _Values) -> _Values:
        for each in (*node.decorator_list, *node.bases, *(keyword.value for keyword in node.keywords)):
            self._read(each, values)
        self._give(node.name, frozenset({_OWN_NAME}), values)
        # Its own names are its members', read as the class's, and its functions see only those around it.
        outer, self._scope = self._scope, _Scope(renames=False, is_function=False)
        self._block(node.body, values)
        declared, self._scope = self._scope.functions, outer
        outer.functions.extend((function, dict(values), len(outer.given)) for function, _held, _count in declared)
        return values

    ## a local given a value

    def _assign(self, target: ast.AST, given_by: ast.expr, values: _Values, is_part: bool = False, is_read: bool = True) -> None:
        """Give target, a local, a field of one, or several at once, what given_by is, or, when is_part, a part of it
        or what it opens. An expression that is one of several, `a if b else c`, gives as many values. The reading types
        a local from an assignment that gives one expression to one local (is_read); any other is written before the
        statement, one for each value, under its own name."""
        if isinstance(target, ast.Starred):
            target = target.value
        if isinstance(target, (ast.Tuple, ast.List)):
            for each, given in _given_one_by_one(target, given_by) if not is_part else [(each, None) for each in target.elts]:
                # The other functions of its class read what a field is given from the statement itself.
                is_told_apart = given is not None and not isinstance(each, ast.Attribute)
                self._assign(each, given if is_told_apart else given_by, values, is_part=not is_told_apart, is_read=False)
            return
        key = self._key_of(target)
        if key is None:
            self._run_in_order(target, values)
            return
        if not self._is_named_apart(key):
            self._give(key, frozenset({_OWN_NAME}), values)
            return
        several = _one_of(given_by)
        if len(several) == 1 and (is_read or is_part):
            value = self._value_of(target, key, given_by)
            value.is_each = is_part
            self._targets[_span(target)] = value.name
            self._give(key, frozenset({value}), values)
            return
        self._targets[_span(target)] = self._value_of(target, key).name
        given = [self._value_of(each, f"{key}.{_span(target)}", each, key) for each in several]
        for value in given if not is_part else ():
            self._write_before(_Given(value, None, value.given_by))
        self._give(key, frozenset(given), values)

    def _give(self, key: str, given: frozenset[LocalValue], values: _Values) -> None:
        values[key] = given
        for field in [each for each in values if each.startswith(f"{key}.")]:
            values[field] = frozenset({_OWN_NAME})
        self._scope.given.append((key, given))

    def _is_named_apart(self, key: str) -> bool:
        """Whether the values of key are written under names of their own: in a function each is; outside every function
        only a name given several, since a function reads the others by the name the module gives them."""
        if not self._scope.renames or key in self._scope.elsewhere:
            return False
        return self._scope.is_function or key in self._module_names

    def _key_of(self, node: ast.AST) -> str | None:
        """What a local, or a field of one in a function, is kept by: `line`, `self.line`."""
        if isinstance(node, ast.Name):
            return node.id
        if self._scope.is_function and isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.attr != self._member:
            return f"{node.value.id}.{node.attr}"
        return None

    def _value_of(self, node: ast.AST, kept_by: str, given_by: ast.expr | None = None, key: str = "", before: frozenset[LocalValue] = frozenset()) -> LocalValue:
        """The value node gives a local called key, else kept_by, made the first time it is asked for."""
        at = (id(node), kept_by, bool(before))
        if at not in self._values:
            self._values[at] = LocalValue(f"{(key or kept_by).replace('.', '_')}__{len(self._values)}", given_by, before)
        return self._values[at]

    def _write_before(self, given: _Given) -> None:
        self._before.setdefault(_span(self._statement), {})[given.value.name] = given

    ## a local used

    def _use(self, node: ast.expr, values: _Values) -> None:
        key = self._key_of(node)
        if key is not None and key in values:
            holder = self._uses.get(_span(node.value)) if isinstance(node, ast.Attribute) else None
            self._uses.setdefault(_span(node), _Use(self._scope, key, holder)).reached_by(values[key])

    def _read(self, node: ast.AST, values: _Values) -> None:
        """Read an expression in the order it runs, giving each local it names the values it has by then."""
        if isinstance(node, ast.NamedExpr):
            self._read(node.value, values)
            self._assign(node.target, node.value, values, is_read=False)
        elif isinstance(node, ast.BoolOp) or isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            self._branches(node, values)
        elif isinstance(node, ast.IfExp):
            held, not_held = self._branches(node.test, values)
            self._read(node.body, dict(held))
            self._read(node.orelse, dict(not_held))
        elif isinstance(node, ast.Lambda):
            own = dict(values)
            for argument in _arguments_of(node.args):
                self._give_argument(argument, own)
            self._read(node.body, own)
        elif isinstance(node, _COMPREHENSIONS):
            self._read_comprehension(node, dict(values))
        else:
            self._run_in_order(node, values)
            if isinstance(node, (ast.Name, ast.Attribute)):
                self._use(node, values)

    def _read_comprehension(self, node: ast.expr, values: _Values) -> None:
        for generator in node.generators:
            self._read(generator.iter, values)
            for target in (each for each in ast.walk(generator.target) if isinstance(each, ast.Name)):
                value = self._value_of(target, target.id, generator.iter)
                value.is_each = True
                self._targets[_span(target)] = value.name
                values[target.id] = frozenset({value})
            for test in generator.ifs:
                values = dict(self._branches(test, values)[0])
        for item in (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,):
            self._read(item, values)

    def _branches(self, test: ast.expr, values: _Values) -> tuple[_Values, _Values]:
        """The values once test holds, and once it does not: a check that a local is an object of one class says which
        it is while the check holds."""
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            held, not_held = self._branches(test.operand, values)
            return not_held, held
        if isinstance(test, ast.BoolOp):
            goes_on_when = 0 if isinstance(test.op, ast.And) else 1
            going_on, ended = values, []
            for each in test.values:
                branches = self._branches(each, going_on)
                going_on = branches[goes_on_when]
                ended.append(branches[1 - goes_on_when])
            return (going_on, _joined(ended)) if goes_on_when == 0 else (_joined(ended), going_on)
        self._read(test, values)
        checked = _checked(test)
        if checked is None or checked.id not in values:
            return values, values
        value = self._value_of(checked, checked.id, before=values[checked.id] or frozenset({_OWN_NAME}))
        value.checked_as = test.args[1]
        use = _Use(self._scope, "")
        use.reached_by([value])
        self._uses[_span(checked)] = use
        return {**values, checked.id: frozenset({value})}, values


class _Renamed(ast.NodeTransformer):
    """A copy of an expression with each local under the name of names written where it is."""

    def __init__(self, names: dict[_Span, str]) -> None:
        self._names = names

    def visit(self, node: ast.AST) -> ast.AST:
        name = self._names.get(_span(node)) if isinstance(node, (ast.Name, ast.Attribute, ast.arg)) else None
        if name is None:
            return super().generic_visit(node)
        return ast.arg(name) if isinstance(node, ast.arg) else ast.Name(name, node.ctx)


def _apart(edits: list[_Edit]) -> list[_Edit]:
    """The edits in order, but for one inside another, as a local's is inside that of its field."""
    kept: list[_Edit] = []
    for edit in sorted(edits, key=lambda each: (each[0], each[1], each[1] != each[2], -each[2])):
        if not kept or kept[-1][0] != edit[0] or edit[1] >= kept[-1][2]:
            kept.append(edit)
    return kept


def _joined(ends: "list[_Values | None]") -> _Values | None:
    """The values where several ways through the code meet. A value only a check in one of them says is, there, what it
    was before the check."""
    reached = [each for each in ends if each is not None]
    if not reached:
        return None
    joined: _Values = {}
    for key in dict.fromkeys(key for each in reached for key in each):
        held = [each.get(key, frozenset({_OWN_NAME})) for each in reached]
        everywhere = frozenset.intersection(*held)
        joined[key] = everywhere.union(value for values in held for each in values - everywhere for value in _unchecked(each))
    return joined


def _unchecked(value: LocalValue) -> Iterator[LocalValue]:
    if not value.before:
        yield value
    for each in value.before:
        yield from _unchecked(each)


def _checked(test: ast.expr) -> ast.Name | None:
    """The local a check says is an object of one class, `isinstance(found, Order)`."""
    if not (isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id == "isinstance" and len(test.args) == 2):
        return None
    found, kind = test.args
    return found if isinstance(found, ast.Name) and isinstance(kind, (ast.Name, ast.Attribute)) and found.id not in _OWN_OBJECT else None


def _one_of(expression: ast.expr) -> list[ast.expr]:
    """Each expression the value of expression is one of: the two of `a if b else c`, each of `a or b`, and the last of
    `a and b`, which is another only when that is nothing."""
    if isinstance(expression, ast.IfExp):
        return [*_one_of(expression.body), *_one_of(expression.orelse)]
    if isinstance(expression, ast.BoolOp):
        parts = expression.values if isinstance(expression.op, ast.Or) else expression.values[-1:]
        return [each for part in parts for each in _one_of(part)]
    return [expression]


def _given_one_by_one(target: ast.Tuple | ast.List, given_by: ast.expr) -> list[tuple[ast.expr, ast.expr | None]]:
    """Each of the several target names with the expression that gives it its value, as `a, b = one, other` writes one
    for each; with none where the statement does not tell them apart, as for a call that answers them together."""
    if not isinstance(given_by, (ast.Tuple, ast.List)) or any(isinstance(each, ast.Starred) for each in given_by.elts):
        return [(each, None) for each in target.elts]
    rest = next((at for at, each in enumerate(target.elts) if isinstance(each, ast.Starred)), len(target.elts))
    after = len(target.elts) - rest - 1
    return [(each, given_by.elts[at] if at < rest else None if at == rest else given_by.elts[at - rest - 1 - after]) for at, each in enumerate(target.elts)]


def _given_several(tree: ast.Module) -> set[str]:
    """Each name the module's own code gives several values, but for nothing."""
    given: dict[str, int] = {}
    for node in _of_own_scope(tree.body):
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            count = sum(not isinstance(each, ast.Constant) for each in _one_of(node.value)) if node.value is not None else 0
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            targets, count = [node.target], 1
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            targets, count = [node.optional_vars], 1
        else:
            continue
        for name in (each.id for target in targets for each in ast.walk(target) if isinstance(each, ast.Name) and isinstance(each.ctx, ast.Store)):
            given[name] = given.get(name, 0) + count
    return {name for name, count in given.items() if count > 1}


def _arguments_of(arguments: ast.arguments) -> list[ast.arg]:
    return [each for each in (*arguments.posonlyargs, *arguments.args, arguments.vararg, *arguments.kwonlyargs, arguments.kwarg) if each is not None]


def _of_own_scope(body: list[ast.stmt]) -> Iterator[ast.AST]:
    """Each node of body outside the functions and classes it declares, and outside its comprehensions."""
    waiting: list[ast.AST] = list(body)
    while waiting:
        node = waiting.pop()
        yield node
        if not isinstance(node, (*_FUNCTIONS, ast.ClassDef, ast.Lambda, *_COMPREHENSIONS)):
            waiting.extend(ast.iter_child_nodes(node))


def _span(node: ast.AST) -> _Span:
    """Where node is written: of an argument, its name, without its type hint."""
    if isinstance(node, ast.arg):
        return node.lineno, node.col_offset, node.lineno, node.col_offset + len(node.arg.encode("utf-8"))
    return node.lineno, node.col_offset, node.end_lineno, node.end_col_offset
