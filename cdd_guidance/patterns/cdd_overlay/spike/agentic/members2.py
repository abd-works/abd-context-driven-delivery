"""Write the Clean Engineering calls of the second agentic rebuild (card 698ed55ecc93, decision 1): each class of a
Python helper module made by package.new_class, and each member of every class the overlay's templates or that call
wrote, declared by ooad-class.new_member, as the real cdd_tool declares them. Bodies are left to the hand, since no
node tool writes a body. One JSON file per graph.batch, numbered after rebuild2.py's.

    python members2.py <args folder> <first number>
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

_REAL = Path(__file__).resolve().parents[3] / "cdd_tool"
_PACKAGE = "cdd_guidance/patterns/cdd_tool"
_TEMPLATED = ("cdd_tool.py", "graph_overlay.py", "practices/clean_engineering/rules/tool_rules.py", "practices/stories/rules/__init__.py")
_HELPERS = ("app_typing.py", "generated_typing.py", "installer_typing.py", "story_typing.py", "tool_files.py")


def kebab(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name).lower()


def _parameter(argument: ast.arg, default: ast.expr | None, star: str = "") -> str:
    written = f"{star}{argument.arg}" + (f": {ast.unparse(argument.annotation)}" if argument.annotation else "")
    return written + (f" = {ast.unparse(default)}" if default is not None else "")


def declaration(function: ast.FunctionDef) -> str:
    decorators = {ast.unparse(decorator) for decorator in function.decorator_list}
    arguments = function.args
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)
    pairs = list(zip(positional, defaults))
    if "staticmethod" not in decorators and pairs and pairs[0][0].arg in ("self", "cls"):
        pairs = pairs[1:]
    written = [_parameter(argument, default) for argument, default in pairs]
    if arguments.vararg:
        written.append(_parameter(arguments.vararg, None, "*"))
    written += [_parameter(argument, default) for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults)]
    if arguments.kwarg:
        written.append(_parameter(arguments.kwarg, None, "**"))
    returned = f": {ast.unparse(function.returns)}" if function.returns else ""
    kind = next((f" {{{kind}}}" for decorator, kind in (("property", "property"), ("classmethod", "classmethod"), ("staticmethod", "static")) if decorator in decorators), "")
    return f"{function.name}({', '.join(written)}){returned}{kind}"


def members(node: ast.ClassDef) -> list[str]:
    found = []
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append(declaration(item))
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            found.append(f"{item.target.id}: {ast.unparse(item.annotation)}" + (f" = {ast.unparse(item.value)}" if item.value is not None else ""))
    return found


def _read_path(file: str, name: str) -> str:
    return f"cdd-tool/rules/{kebab(name)}" if "/rules/" in file else f"cdd-tool/{kebab(name)}"


def main(out: Path, first: int) -> None:
    calls: list[dict] = []
    classes = []
    for helper in _HELPERS:
        tree = ast.parse((_REAL / helper).read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                arguments = {"file": _PACKAGE, "read_path": "cdd-tool", "name": node.name, "code_file": helper}
                if ast.get_docstring(node):
                    arguments["description"] = ast.get_docstring(node)
                classes.append({"tool": "package.new_class", "arguments": arguments})
    calls.append({"edits": classes})
    for file in (*_TEMPLATED, *_HELPERS):
        tree = ast.parse((_REAL / file).read_text(encoding="utf-8"))
        edits = [{"tool": "ooad-class.new_member", "arguments": {"file": f"{_PACKAGE}/{file}", "read_path": _read_path(file, node.name), "declaration": member}}
                 for node in tree.body if isinstance(node, ast.ClassDef) for member in members(node)]
        if edits:
            calls.append({"edits": edits})
    for number, batch in enumerate(calls, start=first):
        (out / f"{number:02d}-graph.batch.json").write_text(json.dumps(batch, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(calls), "batches;", len(classes), "classes,", sum(len(batch["edits"]) for batch in calls[1:]), "members")


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
