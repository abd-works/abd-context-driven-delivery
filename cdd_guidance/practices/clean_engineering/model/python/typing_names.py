"""TypingNames. The names that say of what class an object is in the code of one Python file: what the last name of
`render.format` was declared to be types it, not `render`. A rename of a member asks them of each file that names the
member, before any is read, so one that reaches no object of the class is not read for it (card e8ba6f4fecb3)."""

from __future__ import annotations

import ast
from collections.abc import Iterable, Iterator

from cdd_guidance.practices.clean_engineering.model.python.handed_objects import ANSWERING_HANDED

# The operations of a list, a dictionary or an iterator that answer what it holds.
_ANSWERING_HELD = frozenset({"get", "pop", "popleft", "popitem", "values", "items", "setdefault", "copy", "cast"})
# What an object calls itself in its class's code.
ITSELF = frozenset({"self", "cls", "this"})
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.GeneratorExp)
# The kinds of node that bring a name in, give one its value or say its class, few of all a file has.
_SAYING = frozenset({ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.NamedExpr, ast.For, ast.AsyncFor, ast.comprehension, ast.withitem, ast.arg, *_FUNCTIONS, ast.Call, ast.Match, ast.Global})
# The expressions each part of which may be the object.
_ONE_OF_ITS_PARTS = (ast.BoolOp, ast.IfExp, ast.BinOp, ast.List, ast.Tuple, ast.Set, ast.Dict, ast.Starred, ast.Await, ast.NamedExpr)


class TypingNames:
    """The names that type an object in the file tree is the syntax tree of. A local is followed to each value its
    function gives it, wherever in it, and a field or a function to each the file does."""

    def __init__(self, tree: ast.Module) -> None:
        # What each function, by its node's identity, and the module itself give each name, or say it is.
        self._given: dict[tuple[int, str], list[ast.AST]] = {}
        # The same of the names another file may reach: each function's, each field's, and each the module or a class of
        # it gives, whichever of them does.
        self._reached: dict[str, list[ast.AST]] = {}
        self._called: dict[str, set[str]] = {}
        # The function each name is read in, by the node that reads it, and the one each function is written in.
        self._read_in: dict[int, int] = {}
        self._around: dict[int, int] = {}
        self._of_the_module: list[tuple[int, str]] = []
        self._module = id(tree)
        waiting: list[tuple[ast.AST, int, bool]] = [(each, self._module, True) for each in tree.body]
        while waiting:
            node, function, is_outermost = waiting.pop()
            if isinstance(node, ast.Name):
                self._read_in[id(node)] = function
                continue
            if type(node) in _SAYING:
                self._read(node, function, is_outermost)
            inside = function
            if isinstance(node, (*_FUNCTIONS, ast.Lambda)):
                inside = id(node)
                self._around[inside] = function
            waiting += [(each, inside, is_outermost and isinstance(node, ast.ClassDef)) for each in ast.iter_child_nodes(node)]
        # What a function gives a name it says is the module's, the module gives.
        for function, name in self._of_the_module:
            given = self._given.pop((function, name), [])
            self._given.setdefault((self._module, name), []).extend(given)
            self._reached.setdefault(name, []).extend(given)

    def _read(self, node: ast.AST, function: int, is_outermost: bool) -> None:
        """Keep what node says, written in function."""
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                self._called.setdefault(alias.asname or alias.name, set()).add(alias.name)
        elif isinstance(node, ast.Global):
            self._of_the_module += [(function, name) for name in node.names]
        for name, value, is_field in _given_by(node):
            if not is_field:
                self._given.setdefault((function, name), []).append(value)
            if is_field or is_outermost or isinstance(node, _FUNCTIONS):
                self._reached.setdefault(name, []).append(value)

    def of(self, written: ast.AST) -> set[str]:
        """The names that type the object written says."""
        found: set[str] = set()
        waiting, followed = [written], set()
        while waiting:
            each = waiting.pop()
            if isinstance(each, ast.Name):
                if each.id in ITSELF:
                    found.add(each.id)
                named, given = (self._function_giving(each), each.id), self._given
            elif isinstance(each, ast.Attribute):
                named, given = each.attr, self._reached
            else:
                waiting += _typed_by(each)
                continue
            if named in followed:
                continue
            followed.add(named)
            # A local is what its function gives it, and any other name what its declaration says, wherever that is.
            if isinstance(each, ast.Attribute):
                found.add(each.attr)
            elif named not in given:
                found |= {each.id, *self._called.get(each.id, ())}
            waiting += given.get(named, [])
        return found

    def _function_giving(self, name: ast.Name) -> int:
        """The function that gives name its value where it is read, the nearest around it that gives it one; the module
        when none does."""
        function = self._read_in.get(id(name), self._module)
        while function != self._module and (function, name.id) not in self._given:
            function = self._around[function]
        return function

    def naming(self, classes: set[str]) -> set[str]:
        """Each name another file may reach that this one gives an object of one of classes, or says to be one."""
        return {name for name, values in self._reached.items() if any(classes & self.of(value) for value in values)}


def _given_by(node: ast.AST) -> Iterator[tuple[str, ast.AST, bool]]:
    """Each name node gives a value or says the class of, with the expression that says it and whether the name is a
    field's, written on an object."""
    if isinstance(node, ast.Assign):
        yield from ((name, node.value, is_field) for target in node.targets for name, is_field in _names_in(target))
    elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
        yield from ((name, said, is_field) for name, is_field in _names_in(node.target) for said in (node.value, getattr(node, "annotation", None)) if said is not None)
    elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
        yield from ((name, node.iter, is_field) for name, is_field in _names_in(node.target))
    elif isinstance(node, ast.withitem) and node.optional_vars is not None:
        yield from ((name, node.context_expr, is_field) for name, is_field in _names_in(node.optional_vars))
    elif isinstance(node, ast.arg):
        yield node.arg, node.annotation or ast.Constant(None), False
    elif isinstance(node, _FUNCTIONS):
        yield from ((node.name, said, False) for said in (node.returns, *(each.value for each in ast.walk(node) if isinstance(each, ast.Return))) if said is not None)
    elif isinstance(node, ast.Call) and getattr(node.func, "id", "") == "isinstance" and len(node.args) == 2:
        yield from ((name, node.args[1], is_field) for name, is_field in _names_in(node.args[0]))
    elif isinstance(node, ast.Match):
        classes = [each.cls for case in node.cases for each in ast.walk(case.pattern) if isinstance(each, ast.MatchClass)]
        kept = [(each.name, False) for case in node.cases for each in ast.walk(case.pattern) if isinstance(each, (ast.MatchAs, ast.MatchStar)) and each.name]
        yield from ((name, each, is_field) for name, is_field in (*_names_in(node.subject), *kept) for each in (node.subject, *classes))


def _names_in(target: ast.AST) -> Iterator[tuple[str, bool]]:
    """The name target writes, and whether it is a field's, on an object, or each of several."""
    if isinstance(target, ast.Name):
        yield target.id, False
    elif isinstance(target, ast.Attribute):
        yield target.attr, True
    elif isinstance(target, (ast.Tuple, ast.List)):
        for each in target.elts:
            yield from _names_in(each)
    elif isinstance(target, (ast.Starred, ast.Subscript)):
        yield from _names_in(target.value)


def _last_of(written: ast.AST) -> str:
    return written.attr if isinstance(written, ast.Attribute) else getattr(written, "id", "")


def _typed_by(written: ast.AST) -> Iterable[ast.AST]:
    """The expressions that say of what class the object of written is, or of what class those it holds are."""
    if isinstance(written, ast.Call):
        called = written.func.attr if isinstance(written.func, ast.Attribute) else getattr(written.func, "id", "")
        held = [written.func.value] if called in _ANSWERING_HELD and isinstance(written.func, ast.Attribute) else []
        handed = written.args if called in ANSWERING_HANDED or called in _ANSWERING_HELD else ()
        # A class itself is handed to what makes objects of it, or ones that pass for them: `Mock(spec=Order)`.
        made = [each for each in (*written.args, *(named.value for named in written.keywords)) if _last_of(each)[:1].isupper() and not _last_of(each).isupper()]
        return [written.func, *held, *handed, *made]
    if isinstance(written, ast.Subscript):
        # What is in the brackets of a type hint, `list[Job]`, says what it holds.
        return [written.value, written.slice]
    if isinstance(written, ast.Constant) and isinstance(written.value, str):
        try:
            return [ast.parse(written.value, mode="eval").body]
        except (SyntaxError, ValueError):
            return []
    if isinstance(written, _COMPREHENSIONS):
        return [written.elt]
    if isinstance(written, ast.DictComp):
        return [written.key, written.value]
    return [each for each in ast.iter_child_nodes(written) if isinstance(each, ast.expr)] if isinstance(written, _ONE_OF_ITS_PARTS) else []
