"""DeclaredForBlock. What a block of a story test, such as a scenario, uses of the file around it: each import and each
helper, constant or variable declared at the top of the file, which the block needs in another file it moves to."""

from __future__ import annotations

import ast
import re
import textwrap
from dataclasses import dataclass

from cdd_guidance.practices.stories.model.story_calls import code_alone
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

_NAME = re.compile(r"(?<![\w$.])[A-Za-z_$][\w$]*")
_BRACE_IMPORT = re.compile(r"^import\s+(?P<type>type\s+)?(?P<clause>[^'\";]*?)\s*from\s*(?P<module>['\"][^'\"\n]+['\"])[^\n]*$", re.M)
_BRACE_DECLARED = re.compile(r"^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:async\s+)?(?:(?:const|let|var)\s+(?:(?P<name>[\w$]+)|[{\[](?P<names>[^}\]=]*)[}\]])|(?:function\s*\*?|class|abstract\s+class|type|interface|enum)\s+(?P<other>[\w$]+))", re.M)
_LISTED = re.compile(r"(?P<name>[\w$*]+)(?:(?:\s+as\s+|\s*:\s*)(?P<alias>[\w$]+))?")
_PYTHON_LISTED = r"^from[^\S\n]+{module}[^\S\n]+import[^\S\n]*(?P<names>\([^)]*\)|[^#\n(]+)"
# The step library, whose names each story test imports from its own path to it.
_LIBRARY = re.compile(r"(?:^|[./])story[_-]test(?:\.\w+)?['\"]?$")


@dataclass(frozen=True)
class Declared:
    """*Declared* is one name a file declares: the lines it is declared on, counted from 1, and, for an import, the
    module and what it names there."""

    name: str
    first: int
    last: int
    text: str
    module: str = ""
    listed: str = ""

    @property
    def is_import(self) -> bool:
        return bool(self.module)

    def is_the_same(self, other: Declared) -> bool:
        """Whether other declares the same thing, so a block that uses one can use the other."""
        if self.is_import or other.is_import:
            return (self.module.strip("'\""), self.listed) == (other.module.strip("'\""), other.listed) or bool(_LIBRARY.search(self.module) and _LIBRARY.search(other.module))
        return self.text.strip() == other.text.strip()


class DeclaredForBlock:
    """*DeclaredForBlock* is text, a story test in Python or a brace language, whose top-level names a block uses."""

    def __init__(self, text: str, is_python: bool) -> None:
        self._text, self._is_python = text, is_python
        self._lines = text.splitlines(keepends=True)
        self.names = self._of_python() if is_python else self._of_braces()

    def used_by(self, block: str) -> list[Declared]:
        """What the file declares at its top and block uses, or what block uses uses in turn, in the file's order."""
        found: dict[str, Declared] = {}
        pending = [block]
        while pending:
            for name in self._names_in(pending.pop()):
                declared = self.names.get(name)
                if declared is not None and name not in found:
                    found[name] = declared
                    if not declared.is_import:
                        pending.append(declared.text)
        return sorted(found.values(), key=lambda each: each.first)

    def set_around(self, block: str, around: str) -> str:
        """The first name block uses that around, the lines of the story the block stands in, sets outside its
        scenarios; empty when it uses none."""
        return next((name for name in sorted(self._names_in(block)) if name in self._set_in(around)), "")

    def head_given(self, declared: list[Declared], head: int, file: str) -> str:
        """The first head lines of the file, those above its first story, with each of declared the file does not declare:
        an import among the imports, anything else at the end. Refused (*StoryTestLeft*) when the file declares one of
        them otherwise, telling it of file."""
        lacking = []
        for each in declared:
            held = self.names.get(each.name)
            if held is not None and not held.is_the_same(each):
                raise StoryTestLeft(f"declares {each.name} otherwise than the file the scenario leaves, whose code uses it: give one of them another name, then call graph.synch", held.first, held.text.splitlines()[0].strip(), file)
            if held is None:
                lacking.append(each)
        text = "".join(self._lines[:head])
        parted = "\n\n\n" if self._is_python else "\n\n"
        for helper in dict.fromkeys(each.text.strip("\r\n") for each in lacking if not each.is_import):
            text = f"{text.rstrip()}{parted}{helper}{parted}"
        for each in (each for each in lacking if each.is_import):
            text = _imported(text, each, self._is_python)
        return text

    def _names_in(self, code: str) -> set[str]:
        if self._is_python:
            try:
                tree = ast.parse(textwrap.dedent(code))
            except SyntaxError:
                return set(_NAME.findall(code))
            return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} - _set_by(tree)
        alone = code_alone(code) + " ".join(re.findall(r"\$\{([^}]*)\}", code))
        own = {name for found in re.finditer(r"\b(?:const|let|var|function|class)\s+([\w$]+)", alone) for name in found.groups()}
        taken = {each.group("alias") or each.group("name") for found in re.finditer(r"\(\s*\{([^}]*)\}[^()]*\)\s*=>", alone) for each in _LISTED.finditer(found.group(1))}
        return set(_NAME.findall(alone)) - own - taken

    def _set_in(self, around: str) -> set[str]:
        if self._is_python:
            try:
                return _set_by(ast.parse(textwrap.dedent(around)))
            except SyntaxError:
                return set()
        return {name for found in re.finditer(r"\b(?:const|let|var|function|class)\s+([\w$]+)", code_alone(around)) for name in found.groups()}

    def _of_python(self) -> dict[str, Declared]:
        found: dict[str, Declared] = {}
        for node in ast.parse(self._text).body:
            first = min([node.lineno, *(each.lineno for each in getattr(node, "decorator_list", []))])
            while first > 1 and self._lines[first - 2].startswith("#"):
                first -= 1
            text = "".join(self._lines[first - 1:node.end_lineno])
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    listed = f"{alias.name} as {alias.asname}" if alias.asname else alias.name
                    module = f"{'.' * node.level}{node.module or ''}" if isinstance(node, ast.ImportFrom) else "import"
                    found[alias.asname or alias.name.partition(".")[0]] = Declared(alias.asname or alias.name.partition(".")[0], node.lineno, node.end_lineno, text, module, listed)
            elif not isinstance(node, ast.With):
                found.update({name: Declared(name, first, node.end_lineno, text) for name in _set_by(ast.Module([node], []))})
        found.pop("annotations", None)
        return found

    def _of_braces(self) -> dict[str, Declared]:
        found: dict[str, Declared] = {}
        alone = code_alone(self._text)
        for each in _BRACE_IMPORT.finditer(self._text):
            first, last = (self._text.count("\n", 0, at) + 1 for at in each.span())
            clause = each.group("clause")
            listed = re.search(r"\{([^}]*)\}", clause)
            inside = [(one.group("alias") or one.group("name"), one.group(0)) for one in _LISTED.finditer(re.sub(r"\btype\s+(?=[\w$])", "", listed.group(1)))] if listed else []
            outside = [(name, f"={part.strip()}") for part in re.sub(r"\{[^}]*\}", "", clause).split(",") if (name := part.split()[-1] if part.split() else "")]
            for name, said in (*inside, *outside):
                found[name] = Declared(name, first, last, each.group(0), each.group("module"), said)
        for each in _BRACE_DECLARED.finditer(alone):
            first = self._text.count("\n", 0, each.start()) + 1
            last = first
            while last < len(self._lines) and not _ends_at_top(alone.splitlines(), last):
                last += 1
            while first > 1 and self._lines[first - 2].strip() and self._lines[first - 2].lstrip().startswith(("//", "*", "/*")):
                first -= 1
            names = [each.group("name") or each.group("other")] if each.group("names") is None else [one.group("alias") or one.group("name") for one in _LISTED.finditer(each.group("names"))]
            found.update({name: Declared(name, first, last, "".join(self._lines[first - 1:last])) for name in names})
        return found


def _ends_at_top(lines: list[str], line: int) -> bool:
    """Whether the declaration that line, counted from 1, is in ends there: every bracket opened above it at the top of
    the file is closed, and the next line begins another."""
    start = line
    while start > 1 and (not lines[start - 1][:1].strip() or lines[start - 1][:1] in ")}]"):
        start -= 1
    held = "".join(lines[start - 1:line])
    opened = sum(held.count(mark) for mark in "([{") - sum(held.count(mark) for mark in ")]}")
    following = lines[line] if line < len(lines) else ""
    return opened <= 0 and (held.rstrip().endswith((";", "}")) or not following.strip() or not following[:1].isspace())


def _set_by(tree: ast.AST) -> set[str]:
    """Each name tree gives a value, defines or imports, in no function of its own."""
    found: set[str] = set()
    pending = list(ast.iter_child_nodes(tree))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(node.name)
            continue
        if isinstance(node, ast.Lambda):
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.add(node.id)
        if isinstance(node, ast.alias):
            found.add(node.asname or node.name.partition(".")[0])
        pending.extend(ast.iter_child_nodes(node))
    return found


def _imported(text: str, each: Declared, is_python: bool) -> str:
    """text with each, an import, named in the import of its module it has, else on a line of its own after its imports."""
    if is_python:
        held = re.search(_PYTHON_LISTED.format(module=re.escape(each.module)), text, re.M) if each.module != "import" else None
        line = f"import {each.listed}\n" if each.module == "import" else f"from {each.module} import {each.listed}\n"
        imports = list(re.finditer(r"^(?:import\b|from\s+\S+\s+import\b)(?:[^\n(]*\([^)]*\)|[^\n]*)", text, re.M))
    else:
        default = each.listed.startswith("=")
        held = None if default else re.search(rf"^import\s*(?P<names>\{{[^}}]*\}})\s*from\s*['\"]{re.escape(each.module.strip(chr(39) + chr(34)))}['\"]", text, re.M)
        line = f"import {each.listed[1:] if default else f'{{ {each.listed} }}'} from {each.module};\n"
        imports = list(_BRACE_IMPORT.finditer(text))
    if held is not None:
        names = list(re.finditer(r"[\w$]+(?:\s+as\s+[\w$]+)?", held.group("names")))
        if names:
            at = held.start("names") + names[-1].end()
            return f"{text[:at]}, {each.listed}{text[at:]}"
    if imports:
        at = text.find("\n", imports[-1].end() - 1) + 1 or len(text)
        return f"{text[:at]}{line}{text[at:]}"
    return f"{line}\n{text}"
