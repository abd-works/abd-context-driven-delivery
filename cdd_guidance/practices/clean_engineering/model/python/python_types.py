"""PythonTypes. The type annotations of a Python class an edit of its members wrote, told so the file still loads: Python
reads an annotation as it declares the function it is on, so a name nothing above the class gives, such as the class
itself or one declared below it, is an error there unless the annotation is written as text (card e8ba6f4fecb3)."""

from __future__ import annotations

import ast
import re

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, annotations_of, names_annotating, names_bound

# A name an annotation writes as text of its own, inside one written as text whole.
_QUOTED = re.compile(r"""(["'])([^"']*)\1""")


class PythonTypes:
    """The lines of a class of file before an edit and after it, file_lines being the lines the file holds, the class
    among them as it was."""

    def __init__(self, before: list[str], after: list[str], file_lines: list[str], file: str) -> None:
        self._after = after
        self._imports = PythonImports(file_lines, file)
        self._was, self._tree = _parsed(before), _parsed(after)

    @property
    def names_to_import(self) -> list[str]:
        """Each name the edit has the class read that the file neither imports, for its type checks or otherwise, nor
        declares, in the order of the alphabet. The name of a field the edit declares, and a parameter or a name of its
        own a function reads, are none of them: each was looked for in every file of the project, and imported from
        one that had it. Nor is a name the class's lines gave themselves before the edit, such as a parameter it took off
        that a body still reads: `before` was imported from mamba once (card 3558b4728417)."""
        if self._was is None or self._tree is None:
            return []
        added = (names_annotating(self._tree) | self.names_run) - (names_annotating(self._was) | _run(self._was))
        return sorted(name for name in added if not self._imports.has(name) and name not in self._imports.names_for_types)

    @property
    def names_run(self) -> set[str]:
        """Each name the edit has the class read besides in its type annotations, such as one a body or a default value
        names, which the file needs as it runs; none a parameter the edit took off held, as a body that still reads it
        reads no import. A name another operation sets as its own is still one: it gives this one nothing, so an import
        of it is needed (card 09de17709a21)."""
        if self._was is None or self._tree is None:
            return set()
        return _run(self._tree) - _run(self._was) - (_parameters(self._was) - _parameters(self._tree))

    @property
    def keeps_type_checks(self) -> bool:
        """Whether the file imports names for its type annotations alone, under `if TYPE_CHECKING:`, where a name the
        edit has the class read in its annotations alone is imported too (card 09de17709a21)."""
        return bool(self._imports.names_for_types)

    @staticmethod
    def bound_by(line: str) -> str:
        """The name line, an import of one name, gives the file it is in."""
        return names_bound(ast.parse(line).body[0])[0]

    def told(self, imported: set[str]) -> list[str]:
        """The class's lines with each annotation the edit wrote that names what the file does not give above the class,
        nor one of imported, the names about to be imported, written as text; as they are in a file with `from
        __future__ import annotations`, whose annotations are read by no one as it loads."""
        if self._was is None or self._tree is None or self._imports.has_future_annotations:
            return list(self._after)
        given = imported | self._imports.names_above(self._tree.body[0].name)
        added = {name for name in _bare(self._tree) - _bare(self._was) - given if not self._imports.is_builtin(name)}
        lines = list(self._after)
        late = [each for each in _read_as_declared(self._tree) if _named(each) & added]
        for annotation in sorted(late, key=lambda each: (each.lineno, each.col_offset), reverse=True):
            _quote(lines, annotation)
        return lines


def _parsed(lines: list[str]) -> ast.Module | None:
    """The syntax tree of a class's own lines; none for a class declared in another, whose lines alone are no Python."""
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return None
    return tree if tree.body and isinstance(tree.body[0], ast.ClassDef) else None


def _read_as_declared(tree: ast.Module) -> list[ast.expr]:
    """Each annotation Python reads as it declares the class: a field's, and those of its functions' parameters and
    answers, but none in a function's body."""
    found: list[ast.expr] = []
    pending: list[ast.AST] = list(tree.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            given = node.args
            every = [*given.posonlyargs, *given.args, *given.kwonlyargs, given.vararg, given.kwarg]
            found.extend(each.annotation for each in every if each is not None and each.annotation is not None)
            found.extend([node.returns] if node.returns is not None else [])
            continue
        if isinstance(node, ast.AnnAssign):
            found.append(node.annotation)
        pending.extend(ast.iter_child_nodes(node))
    return found


def _run(tree: ast.Module) -> set[str]:
    """The names tree reads outside its type annotations that it does not give itself: a function reads its parameters
    and the names it sets as its own, and a class's lines read the fields set among them, which its functions do not."""
    annotations = {id(each) for each in annotations_of(tree)}
    read: set[str] = set()
    pending: list[tuple[ast.AST, frozenset[str]]] = [(tree, frozenset())]
    while pending:
        node, given = pending.pop()
        if id(node) in annotations:
            continue
        if isinstance(node, ast.Name):
            read |= {node.id} - given if isinstance(node.ctx, ast.Load) else set()
        elif isinstance(node, ast.ClassDef):
            fields = given.union(*(_set_in(each) for each in node.body if not isinstance(each, _FUNCTIONS)))
            pending.extend((each, given if isinstance(each, _FUNCTIONS) or each not in node.body else fields) for each in ast.iter_child_nodes(node))
        elif isinstance(node, _FUNCTIONS):
            own = given | _set_in(node.args) | frozenset().union(*(_set_in(each) for each in _lines_of(node)))
            outside = [*node.args.defaults, *(each for each in node.args.kw_defaults if each is not None), *getattr(node, "decorator_list", ())]
            pending.extend([*((each, given) for each in outside), *((each, own) for each in _lines_of(node))])
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            own = given.union(*(_set_in(each.target) for each in node.generators))
            pending.extend((each, own) for each in ast.iter_child_nodes(node))
        else:
            pending.extend((each, given) for each in ast.iter_child_nodes(node))
    return read


_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def _lines_of(function: ast.AST) -> list[ast.AST]:
    return function.body if isinstance(function.body, list) else [function.body]


def _parameters(tree: ast.AST) -> set[str]:
    """The name of each parameter a function of tree takes."""
    return {node.arg for node in ast.walk(tree) if isinstance(node, ast.arg)}


def _set_in(tree: ast.AST) -> frozenset[str]:
    """Each name the code of tree sets: assigned, taken as a parameter, caught, matched, imported or declared there."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(names_bound(node))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            names.add(node.name)
    return frozenset(names)


def _named(annotation: ast.expr) -> set[str]:
    return {node.id for node in ast.walk(annotation) if isinstance(node, ast.Name)}


def _bare(tree: ast.Module) -> set[str]:
    """The names the class's annotations write, but for those in text."""
    return {name for annotation in _read_as_declared(tree) for name in _named(annotation)}


def _quote(lines: list[str], annotation: ast.expr) -> None:
    """Write annotation, where it is among lines, as text whole, one name in text inside it as the name alone."""
    first, last = annotation.lineno - 1, annotation.end_lineno - 1
    start = len(lines[first].encode("utf-8")[: annotation.col_offset].decode("utf-8"))
    end = len(lines[last].encode("utf-8")[: annotation.end_col_offset].decode("utf-8"))
    written = lines[first][start:end] if first == last else " ".join([lines[first][start:].strip(), *(each.strip() for each in lines[first + 1: last]), lines[last][:end].strip()])
    text = f"'{written}'" if "Literal[" in written else f'"{_QUOTED.sub(lambda found: found.group(2), written)}"'
    lines[first: last + 1] = [f"{lines[first][:start]}{text}{lines[last][end:]}"]
