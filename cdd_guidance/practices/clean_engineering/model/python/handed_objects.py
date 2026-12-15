"""HandedObjects. Which objects an expression of Python code may answer when it answers one it is handed: what `copy`,
`next` and `max` do, and a loop over a list written in place or through `sorted` and `enumerate`. The practice's reading
says only that the value comes from outside the code (card e8ba6f4fecb3)."""

from __future__ import annotations

import ast
from typing import Iterator

# The functions of Python's own that answer the object they are handed, or a copy of it.
_ANSWERING_IT = frozenset({"copy", "deepcopy"})
# Those that answer one of what they are handed holds.
_ANSWERING_ONE = frozenset({"next", "max", "min", "choice", "heappop", "reduce"})
# Those that answer what they are handed holds, in some order or with some left out.
_ANSWERING_EACH = frozenset({"sorted", "list", "tuple", "set", "frozenset", "reversed", "iter", "enumerate", "zip", "filter", "map", "chain", "deque", "from_iterable", "islice"})
# Every function whose answer is of the class of what it is handed, or of what that holds.
ANSWERING_HANDED = _ANSWERING_IT | _ANSWERING_ONE | _ANSWERING_EACH
_CONTAINERS = (ast.List, ast.Tuple, ast.Set)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)


class HandedObjects:
    """The objects given, an expression, may answer one of, each as an expression: none of those it is handed when it
    answers one of its own making. is_each says a loop or an unpacking takes one of what given holds. An object the
    expression does not name, such as what `getattr` answers, is None."""

    def __init__(self, given: ast.expr, is_each: bool) -> None:
        self._given = given
        self._is_each = is_each

    @property
    def every(self) -> list[ast.expr | None]:
        found = list(self._held_by(self._given) if self._is_each else self._answered_by(self._given))
        return [] if len(found) == 1 and self._is_given(found[0]) else found

    def _is_given(self, found: ast.expr | None) -> bool:
        """Whether found is only given again, or one of what it holds."""
        taken = self._given if self._is_each else getattr(self._given, "value", None)
        return found is self._given or isinstance(found, ast.Subscript) and found.value is taken

    def _answered_by(self, given: ast.expr) -> Iterator[ast.expr | None]:
        called = _called(given)
        if isinstance(given, ast.Subscript) and isinstance(given.value, (*_CONTAINERS, ast.Call)):
            yield from self._held_by(given.value)
        elif called in _ANSWERING_IT:
            yield from self._answered_by(given.args[0])
        elif called in _ANSWERING_ONE:
            for each in given.args:
                yield from self._held_by(each) if len(given.args) == 1 or called != "max" and called != "min" else self._answered_by(each)
        elif called == "getattr":
            yield None
        else:
            yield given

    def _held_by(self, holding: ast.expr) -> Iterator[ast.expr | None]:
        called = _called(holding)
        if isinstance(holding, _CONTAINERS):
            for each in holding.elts:
                yield from self._held_by(each.value) if isinstance(each, ast.Starred) else self._answered_by(each)
        elif isinstance(holding, ast.BinOp):
            yield from self._held_by(holding.left)
            yield from self._held_by(holding.right)
        elif isinstance(holding, _COMPREHENSIONS):
            # What it makes names locals of its own, which no code outside it does.
            yield None
        elif called in _ANSWERING_EACH:
            for each in holding.args:
                yield from self._held_by(each)
        elif called in ("values", "items") and isinstance(holding.func.value, ast.Dict):
            for each in holding.func.value.values:
                yield from self._answered_by(each)
        else:
            yield ast.Subscript(holding, ast.Constant(0), ast.Load())


def _called(given: ast.expr) -> str:
    """The last name of the function given calls with at least one object, or on one; empty for anything else."""
    if not isinstance(given, ast.Call) or not given.args and not isinstance(given.func, ast.Attribute):
        return ""
    name = given.func.attr if isinstance(given.func, ast.Attribute) else getattr(given.func, "id", "")
    return name if given.args or name in ("values", "items") else ""
