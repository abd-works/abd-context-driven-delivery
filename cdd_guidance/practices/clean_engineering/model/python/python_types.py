"""PythonTypes. The type annotations of a Python class an edit of its members wrote, told so the file still loads: Python
reads an annotation as it declares the function it is on, so a name nothing above the class gives, such as the class
itself or one declared below it, is an error there unless the annotation is written as text (card e8ba6f4fecb3)."""

from __future__ import annotations

import ast
import re

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, annotations_of, names_bound, names_read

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
        declares, in the order of the alphabet."""
        if self._was is None or self._tree is None:
            return []
        added = names_read(self._tree) - names_read(self._was)
        return sorted(name for name in added if not self._imports.has(name) and name not in self._imports.names_for_types)

    @property
    def names_run(self) -> set[str]:
        """Each name the edit has the class read besides in its type annotations, such as one a body or a default value
        names, which the file needs as it runs."""
        if self._was is None or self._tree is None:
            return set()
        return _run(self._tree) - _run(self._was)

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
    """The names tree reads outside its type annotations."""
    annotations = {id(node) for each in annotations_of(tree) for node in ast.walk(each)}
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and id(node) not in annotations}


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
