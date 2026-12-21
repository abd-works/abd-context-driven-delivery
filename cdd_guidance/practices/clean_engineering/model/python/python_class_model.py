"""Python code channel for the CleanEngineering model - module-first.

The model is read from Python's own syntax tree, so a file that does not parse raises UnreadableSource rather than
reading as a partial or empty model. Each Python class, property, and operation spells its own lines, and an operation
reads its own function from the tree.
"""
from __future__ import annotations

import ast
import warnings
import io
import re
import tokenize
import textwrap
from pathlib import Path
from typing import Iterator, List, Optional

from cdd_guidance.practices.clean_engineering.model.concepts import carried, concept_above, concept_in, gather_concepts
from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    MODULE_FUNCTION_HOLDER,
    UnreadableSource,
    companion_interface_name,
    is_interface_name,
)
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import (
    ClassHead,
    DocComment,
    paragraphs_joined,
    snake_case_decorator,
    stereotype_named,
)
from cdd_guidance.practices.source_code import PYTHON, CodeBody
from cdd_guidance.practices.clean_engineering.model.code_class_model import (
    CodeClass,
    CodeCleanEngineeringModel,
    CodeModule,
    CodeOperation,
    CodeProperty,
)
from cdd_guidance.practices.clean_engineering.model.member_head import PythonMemberHead
from cdd_guidance.practices.clean_engineering.model.python.doc_lines import doc_comment_lines
from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, module_of
from cdd_guidance.practices.clean_engineering.model.python.python_loads import PythonLoads
from cdd_guidance.practices.clean_engineering.model.python.python_types import PythonTypes
from cdd_guidance.practices.clean_engineering.model.operation import Operation, Parameter
from cdd_guidance.practices.clean_engineering.model.operation_metrics import OwnClass, PythonFunctionBody
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart, name_with_type

_FUTURE_IMPORT = "from __future__ import annotations"
_ABC_IMPORT = "from abc import ABC, abstractmethod"
# The decorators that publish an operation as an MCP tool, whose parameters are the tool's argument schema.
_TOOL_DECORATORS = frozenset({"mcp", "agent_tool"})
# Calls that import a module named by a string: `importlib.import_module("a.b")`, `__import__("a.b")`.
_IMPORT_CALLS = frozenset({"import_module", "__import__"})


Function = ast.FunctionDef | ast.AsyncFunctionDef


def python_type(hint: str) -> str:
    """A type, or a `name: Type` parameter, written the way Python writes it: `Collection<Root>` from another language
    is `Collection[Root]`, `Root[]` is `list[Root]`, and `boolean` is `bool`, so the file reads back as Python. A
    parameter a caller may leave out, which a model line marks `name?: Type`, is `name: Type | None = None`, since
    Python has no `?` and does not parse one."""
    parameter = _PARAMETER.match(hint or "")
    if parameter is None or not (parameter["left_out"] or parameter["type"] is not None):
        return PYTHON.type_name(hint) if (hint or "").strip() else (hint or "")
    name, written = parameter["name"], (parameter["type"] or "").strip()
    if not parameter["left_out"]:
        return f"{name}: {PYTHON.type_name(written)}" if written else hint
    return f"{name}: {PYTHON.type_name(written)} | None = None" if written else f"{name}=None"


# A parameter as a model line writes one: its name, a `?` when a caller may leave it out, then a colon and its type.
_PARAMETER = re.compile(r"^(?P<name>\w+)\s*(?P<left_out>\?)?\s*(?::(?P<type>.*))?$", re.S)


class PythonProperty(CodeProperty):
    language = PYTHON

    @classmethod
    def from_annotation(cls, node: ast.AnnAssign, order: int) -> "PythonProperty":
        """The field an annotated assignment in a class body declares."""
        prop = cls(name=node.target.id, sequential_order=order, type_hint=ast.unparse(node.annotation) if node.annotation else "")
        prop.line = node.lineno
        return prop

    def take_comments_above(self, lines: List[str]) -> None:
        """Keep each `#` comment line right above its declaration as a note, as a brace language keeps its `//` lines:
        the relationship written on it (`# << composition >>`), its cardinality, where it comes from, or an invariant.
        lines are its file's."""
        first = (self.line or 1) - 1
        start = first
        while start > 0 and lines[start - 1].strip().startswith("#"):
            start -= 1
        for line in lines[start:first]:
            if concept_in(line.strip().lstrip("#")) is None:
                self.take_note(line.strip().lstrip("#"))
        self.arrow.derive()

    def lines(self, contract: bool) -> List[str]:
        hint = python_type(self.type_hint) or "object"
        if contract:
            return ["    @property", "    @abstractmethod", f"    def {self.name}(self) -> {hint}: ..."]
        return [f"    {self.name}: {hint}"]


class PythonOperation(CodeOperation):
    language = PYTHON
    # The line its first decorator is written on; none for one with no decorator, or read from no file.
    decorated_from: int | None = None

    @classmethod
    def from_function(cls, node: Function, lines: list[str], owner: OwnClass | None) -> "PythonOperation":
        """The operation a function in a file declares, the file given as its lines: its signature, its body as written,
        and what the rules measure in it, read from its own syntax tree. A method names the class that declares it, read
        once for all its methods (*OwnClass*); a module function, None."""
        function = PythonFunctionBody(node, owner)
        operation = cls(node.name, return_type=ast.unparse(node.returns) if node.returns is not None else "")
        operation.take_parameters(function.parameters())
        operation.place_parameters(function.parameter_lines())
        operation.return_line = node.returns.lineno if node.returns is not None else None
        operation.callees = function.callees()
        operation.take_place(node)
        operation.source_facts.take_body_fingerprint("\n".join(ast.unparse(stmt) for stmt in node.body))
        body = function.body_text(lines)
        operation.source_facts.take_body(body, PYTHON)
        operation.take_comments(body)
        operation.description = paragraphs_joined((ast.get_docstring(node) or "").strip()) or operation.description
        operation.is_setter = any(isinstance(item, ast.Attribute) and item.attr == "setter" for item in node.decorator_list)
        operation.published_as_tool = any(operation._decorator_name(item) in _TOOL_DECORATORS for item in node.decorator_list)
        operation.annotations = [written_annotation(item) for item in node.decorator_list]
        operation.measure(function)
        return operation

    def take_comments(self, body: str) -> None:
        """Keep each `#` comment line of its body as a note, as a brace language keeps its `//` lines."""
        for line in body.splitlines():
            if line.strip().startswith("#"):
                self.add_invariant(line.strip().lstrip("#"))

    def _decorator_name(self, decorator: ast.expr) -> str:
        """The name a decorator is written with, with or without arguments: `@mcp`, `@agent_tool(...)`, `@tools.mcp`."""
        if isinstance(decorator, ast.Call):
            decorator = decorator.func
        if isinstance(decorator, ast.Attribute):
            return decorator.attr
        return decorator.id if isinstance(decorator, ast.Name) else ""

    def take_place(self, node: Function) -> None:
        """Keep where its function sits in its file: its first and last line, and how many lines it spans."""
        self.line = node.lineno
        self.decorated_from = min((decorator.lineno for decorator in node.decorator_list), default=None)
        self.end_line = getattr(node, "end_lineno", None) or node.lineno
        self.line_count = self.end_line - node.lineno + 1

    def measure(self, function: PythonFunctionBody) -> None:
        """Keep what the rules measure on its function: its decorators, the collaborators a constructor builds, and
        what its body does."""
        self.is_property = function.decorated("property") or function.decorated("cached_property")
        self.is_static = function.decorated("staticmethod")
        self.is_classmethod = function.decorated("classmethod")
        self.constructed_types = function.collaborators.built() if self.is_constructor else []
        self.measure_body(function)
        self.peer_private_access = function.collaborators.reaches_peer_private()
        self.packed_parameters = function.packed_parameters()

    def signature(self, contract: bool) -> List[str]:
        lines = [f"    @{decorator}" for decorator in self._decorators(contract)]
        parameters = ", ".join(self._parameter(parameter) for parameter in self.parameters)
        head = ", ".join(part for part in (self._receiver(), parameters) if part)
        definition = f"    def {self.name}({head}) -> {python_type(self.return_type) or 'None'}:"
        if contract:
            return lines + [f"{definition} ..."]
        lines.append(definition)
        doc = self.doc_text()
        if doc:
            lines.extend(doc_comment_lines(doc, "        "))
        return lines

    def _parameter(self, parameter: Parameter) -> str:
        """A parameter as Python writes it, `note: str = ""`: its default in place of the `None` Python gives a parameter
        a caller may leave out, and with no spaces round the `=` when it has no type."""
        return written_parameter(parameter.name, parameter.type_hint, parameter.default)

    def _decorators(self, contract: bool) -> List[str]:
        marks = (
            ("property", self.is_property),
            ("staticmethod", self.is_static),
            ("classmethod", self.is_classmethod),
            ("abstractmethod", contract),
        )
        return [name for name, applies in marks if applies]

    def _receiver(self) -> str:
        if self.is_static:
            return ""
        return "cls" if self.is_classmethod else "self"


def written_annotation(decorator: ast.expr) -> dict:
    """One annotation as a decorator writes it: its name, its arguments and its keyword arguments, each a string as
    written, or its source text when it is no string: `@command(name="close-session")` is `{"name": "command",
    "arguments": [], "keywords": {"name": "close-session"}}`. A decorator read from an object also names the object, as
    written (`{"name": "cached_property", "object": "functools", ...}` for `@functools.cached_property`), which says
    which definition it is (*AnnotationLinks*)."""
    call = decorator if isinstance(decorator, ast.Call) else None
    named = call.func if call is not None else decorator
    held_on = ""
    if isinstance(named, ast.Attribute):
        name, held_on = named.attr, ast.unparse(named.value)
    else:
        name = named.id if isinstance(named, ast.Name) else ast.unparse(named)
    arguments = [_value_written(argument) for argument in call.args] if call is not None else []
    keywords = {keyword.arg: _value_written(keyword.value) for keyword in call.keywords if keyword.arg} if call is not None else {}
    written = {"name": name, "arguments": arguments, "keywords": keywords}
    if held_on:
        written["object"] = held_on
    return written


def _value_written(value: ast.expr) -> str:
    """A decorator's argument: the string it is, or its source text when it is no string."""
    return value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) else ast.unparse(value)


def written_parameter(name: str, hint: str, default: str) -> str:
    """A parameter as Python writes it, `note: str = ""`: its default in place of the `None` Python gives a parameter a
    caller may leave out, and with no spaces round the `=` when it has no type."""
    written = python_type(name_with_type(name, hint))
    if not default:
        return written
    signature, _left_out = default_apart(written)
    return f"{signature} = {default}" if ":" in signature else f"{signature}={default}"


class PythonClass(CodeClass):
    language = PYTHON
    property_type = PythonProperty
    operation_type = PythonOperation
    member_head_type = PythonMemberHead

    def writes_properties_as_getters(self) -> bool:
        """Whether the class writes its properties with ``@property``: it has a getter, and no field it annotates in its
        body, as a dataclass or a TypedDict does, nor a public one its constructor assigns, nor a class attribute its body
        assigns without an annotation, as Pattern's `pattern = ""` beside its getter graph_overlay."""
        has_getter = any(operation.is_property for operation in self.operations)
        if not has_getter or self.properties or self.source_facts.assigned_fields():
            return False
        try:
            body = ast.parse(textwrap.dedent(self.source_facts.span.text)).body
        except SyntaxError:
            return True
        declared = body[0].body if body and isinstance(body[0], ast.ClassDef) else []
        return not any(isinstance(statement, ast.Assign) and any(isinstance(target, ast.Name) and not target.id.startswith("_") for target in statement.targets) for statement in declared)

    def opening(self, known_names: List[str]) -> List[str]:
        bases = ", ".join(self.language.type_name(base) for base in self.declared_bases(known_names) or (["ABC"] if self.is_contract else []))
        heading = f"class {self.name}({bases}):" if bases else f"class {self.name}:"
        lines = ["", ""] + [f"@{snake_case_decorator(item)}" for item in self.stereotypes] + [heading]
        doc = self._doc_intent()
        if doc:
            # One line for each line written, so a line's place among the lines is its line in the file.
            lines.extend([*doc_comment_lines(doc, "    "), ""])
        return lines

    def _doc_intent(self) -> str:
        """Python marks the stereotypes as decorators, so its doc comment does not."""
        return DocComment.from_class(self, marked=False).text()

    def closing(self, has_members: bool) -> List[str]:
        return [] if has_members else ["    pass"]

    def block_close(self) -> List[str]:
        return []

    def constructor_lines(self, constructor: Optional[Operation], body: List[str]) -> List[str]:
        parameters = ", ".join(written_parameter(name, hint, default) for name, hint, default in self.constructor_parameters(constructor))
        receiver = f"self, {parameters}" if parameters else "self"
        return [f"    def __init__({receiver}) -> None:"] + (body or ["        pass"])

    def refused_if_unreadable(self, file: str, before: list[str], after: list[str]) -> None:
        """Refuse after, the lines an edit would leave file with, when Python would not load them (*UnreadableSource*):
        compiled, not only parsed, since a parse takes what no module loads with, such as an operation with two
        parameters of one name. Nothing of it is run."""
        try:
            with warnings.catch_warnings(action="ignore"):
                compile("\n".join(after), file, "exec", dont_inherit=True)
        except SyntaxError as error:
            raise UnreadableSource(f"{file} is left as it was: Python would not load the edit at line {error.lineno}: {error.msg}") from error

    def decorator_names(self, stereotypes: list[str]) -> list[str]:
        """Each of stereotypes as the decorator Python marks the class with, `agent_toolset` of `Agent Toolset`."""
        return [snake_case_decorator(each) for each in stereotypes]

    def needs_import(self, lines: list[str], name: str, file: str) -> bool:
        """Whether file, of lines, reads name only once it imports it: no builtin, and nothing the file imports, declares
        or assigns at its top level (*PythonImports*)."""
        return not PythonImports(lines, file).has(name)

    def imports_put_in(self, lines: list[str], modules: dict[str, str], file: str) -> list[str]:
        """lines, those of file, with `from module import name` for each name of modules, after the file's imports
        (*PythonImports*)."""
        for name, module in modules.items():
            lines = PythonImports(lines, file).with_import(module, name)
        return list(lines)

    def types_of(self, before: list[str], after: list[str], held: list[str], file: str) -> PythonTypes:
        """The type annotations of the class's members an edit wrote."""
        return PythonTypes(before, after, held, file)

    def loads(self, root: Path, written: dict[str, list[str]] | None = None) -> PythonLoads:
        """The files of the project at root a Python file loads as it is imported, those of written as their lines say."""
        return PythonLoads(root, written)

    def import_module_of(self, file: str, read_from: str = "") -> str:
        """The dotted module a Python file of the project is imported as (*PythonImports* ``module_of``), `shop.ledger` for
        `src/shop/ledger.py` read from `src/`."""
        return module_of(file.removeprefix(read_from))

    def file_imports(self, lines: list[str], file: str, read_from: str = "") -> PythonImports | None:
        """The imports of file, a Python file of lines, by its path from the project, its package read from read_from."""
        return PythonImports(lines, file, read_from)


def _documentation_of(tree: ast.Module, text: str) -> str:
    """The doc strings of the file tree was parsed from, of its classes and of its functions, then the comments of its
    text."""
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    docstrings = [ast.get_docstring(node, clean=False) or "" for node in ast.walk(tree) if isinstance(node, documented)]
    if "#" not in text:
        return "\n".join(docstrings)
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        tokens = []
    return "\n".join(docstrings + [token.string for token in tokens if token.type == tokenize.COMMENT])


def _tree_of(text: str) -> ast.Module:
    """The syntax tree of text; text that is not valid Python raises UnreadableSource."""
    try:
        return ast.parse(text)
    except SyntaxError as error:
        raise UnreadableSource(f"Python does not parse at line {error.lineno}: {error.msg}") from error


class PythonModule(CodeModule):
    """A Python file's module. It keeps the syntax tree its file was read into, so its imports are read from that tree."""

    class_type = PythonClass

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.tree: ast.Module | None = None

    def keep_tree(self, tree: ast.Module) -> None:
        """Keep the file's syntax tree, and give each class the private module functions only it calls."""
        self.tree = tree
        helpers = self._private_functions()
        for function, owner in self._sole_calling_classes(set(helpers)).items():
            for oclass in self.classes:
                if oclass.name == owner:
                    oclass.module_helpers.append([function, helpers[function]])

    @property
    def documentation(self) -> str:
        """The doc strings of the file, its classes, and its functions, read from the syntax tree it keeps, then its
        comments."""
        return "" if self.tree is None else _documentation_of(self.tree, self.source_text)

    def import_targets(self, file: Path, root: Path) -> list[str]:
        """Root-relative paths each `import` / `from … import` names, absolute or relative, wherever it sits in the
        file, and each module an `importlib.import_module` call names, as far as its text spells it. An import under
        `if TYPE_CHECKING:` names a type for an annotation and never runs, so it is no dependency and is left out."""
        if self.tree is None:
            return []
        package = file.parent.relative_to(root).parts
        constants = self._string_constants(".".join(package))
        return [target for node in self._runtime_nodes() for target in self._targets_of(node, package, constants)]

    def _targets_of(self, node: ast.AST, package: tuple[str, ...], constants: dict[str, str]) -> list[str]:
        """The module paths one node imports: an `import`, a `from ... import`, or an import call; none for any other."""
        if isinstance(node, ast.Import):
            return [alias.name.replace(".", "/") for alias in node.names]
        if isinstance(node, ast.ImportFrom):
            return self._from_import_targets(node, package)
        if isinstance(node, ast.Call) and self._call_name(node) in _IMPORT_CALLS and node.args:
            return self._dynamic_import_target(node.args[0], constants)
        return []

    def _from_import_targets(self, node: ast.ImportFrom, package: tuple[str, ...]) -> list[str]:
        base = list(package[: len(package) - node.level + 1]) if node.level else []
        module = base + (node.module.split(".") if node.module else [])
        if not module:
            return []
        joined = "/".join(module)
        return [joined] + [f"{joined}/{alias.name}" for alias in node.names if alias.name != "*"]

    def _is_type_checking(self, test: ast.expr) -> bool:
        if isinstance(test, ast.Attribute):
            return test.attr == "TYPE_CHECKING"
        return isinstance(test, ast.Name) and test.id == "TYPE_CHECKING"

    def _call_name(self, node: ast.Call) -> str:
        """`import_module` for `importlib.import_module(...)` or `import_module(...)`; empty for a call on anything else."""
        if isinstance(node.func, ast.Attribute):
            return node.func.attr
        return node.func.id if isinstance(node.func, ast.Name) else ""

    def _dynamic_import_target(self, argument: ast.expr, constants: dict[str, str]) -> list[str]:
        """The module path an import call's argument spells, as far as its text spells it."""
        spelled = self._spelled_module(argument, constants)
        # A relative name, `.x`, is resolved against a package argument the text may not spell.
        if not spelled or spelled.startswith("."):
            return []
        return [spelled.rstrip(".").replace(".", "/")]

    def _spelled_module(self, argument: ast.expr, constants: dict[str, str]) -> str:
        """The dotted module name an argument spells: a string, a constant naming one, or an f-string; empty for any
        other argument."""
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            return argument.value
        if isinstance(argument, ast.Name):
            return constants.get(argument.id, "")
        if isinstance(argument, ast.JoinedStr):
            return self._spelled_prefix(argument, constants)
        return ""

    def _spelled_prefix(self, joined: ast.JoinedStr, constants: dict[str, str]) -> str:
        """The dotted part of an f-string before the first value it cannot read, such as `cdd_guidance.actions` in
        `f"cdd_guidance.actions.{folder}.{folder}"`."""
        spelled = ""
        for part in joined.values:
            if isinstance(part, ast.Constant):
                spelled += str(part.value)
            elif isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name) and part.value.id in constants:
                spelled += constants[part.value.id]
            else:
                return spelled.rsplit(".", 1)[0] if "." in spelled else ""
        return spelled

    def _runtime_nodes(self) -> Iterator[ast.AST]:
        """Every node of its tree that runs: the body of an `if TYPE_CHECKING:` (or `if typing.TYPE_CHECKING:`) block is
        read only by a type checker, so it is left out; its `else` branch runs and is kept."""
        pending: list[ast.AST] = [self.tree]
        while pending:
            node = pending.pop()
            yield node
            if isinstance(node, ast.If) and self._is_type_checking(node.test):
                pending.extend(node.orelse)
                continue
            pending.extend(ast.iter_child_nodes(node))

    def _string_constants(self, package: str) -> dict[str, str]:
        """The string each top-level `NAME = "…"` binds, and `__package__`, so an import spelled through one reads."""
        constants = {"__package__": package}
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                constants.update({target.id: node.value.value for target in node.targets if isinstance(target, ast.Name)})
        return constants

    def _private_functions(self) -> dict[str, int]:
        """The line of each private function the file defines at its top level, by its name."""
        return {
            node.name: node.lineno
            for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("_")
        }

    def _sole_calling_classes(self, function_names: set[str]) -> dict[str, str]:
        """The one class of the file that calls each of the functions, by the function; a function more than one class
        calls is left out."""
        callers: dict[str, set[str]] = {}
        for node in self.tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name) and child.func.id in function_names:
                    callers.setdefault(child.func.id, set()).add(node.name)
        return {function: next(iter(classes)) for function, classes in callers.items() if len(classes) == 1}


class PythonCleanEngineeringModel(CodeCleanEngineeringModel):
    language = PYTHON
    module_type = PythonModule
    suffixes = language.suffixes

    def parse(self, text: str, file: str = "") -> "PythonCleanEngineeringModel":
        """The model the Python text declares. Text that is not valid Python raises UnreadableSource."""
        # The file's lines, split once: each class and function of a big file reads its own lines from them.
        self._lines = text.split("\n")
        tree = _tree_of(text)
        self.modules = []
        module = PythonModule(name="", sequential_order=1)
        for order, node in enumerate((item for item in tree.body if isinstance(item, ast.ClassDef)), start=1):
            module.classes.append(self._class_from_ast(node, order))
        self._attach_top_level_ops(module, tree)
        module.preamble = self._preamble_of(tree)
        module.keep_tree(tree)
        module.source_facts.take_lines(text)
        self._file_module = module
        if module.classes:
            self.modules.append(module)
        return self

    def documentation_in(self, text: str) -> str:
        """The doc strings and comments of the file holding text, without reading its classes: a refresh after a start
        asks every public file of the folder it reads, and measuring each of their classes took over a second of the
        first check (card 2f5349326f11)."""
        return _documentation_of(_tree_of(text), text)

    def _class_from_ast(self, node: ast.ClassDef, class_order: int) -> PythonClass:
        documented = DocComment(ast.get_docstring(node) or "")
        oclass = PythonClass(name=node.name, sequential_order=class_order)
        oclass.line = node.lineno
        documented.describe(oclass)
        oclass.stereotypes = list(dict.fromkeys(self._stereotypes_above(node) + documented.stereotypes))
        oclass.annotations = [written_annotation(item) for item in node.decorator_list]
        oclass.end_line = getattr(node, "end_lineno", None) or node.lineno
        oclass.bases = [ast.unparse(base) for base in node.bases]
        owner = OwnClass(node)
        oclass.operations = [
            PythonOperation.from_function(child, self._lines, owner) for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        fields = [child for child in node.body if isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name)]
        oclass.properties = [PythonProperty.from_annotation(child, order) for order, child in enumerate(fields, start=1)]
        lines = self._lines
        for prop in oclass.properties:
            prop.take_comments_above(lines)
        functions = [child for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
        gather_concepts(oclass, carried((prop, concept_above(lines, prop.line, "#")) for prop in oclass.properties))
        gather_concepts(oclass, carried(
            (operation, concept_above(lines, min([child.lineno, *(item.lineno for item in child.decorator_list)]), "#"))
            for operation, child in zip(oclass.operations, functions)))
        return oclass

    def _stereotypes_above(self, node: ast.ClassDef) -> list[str]:
        """The stereotypes a comment line above the class marks, then each decorator with no arguments."""
        first = min([node.lineno] + [decorator.lineno for decorator in node.decorator_list])
        above = ClassHead.above("\n".join(self._lines[: first - 1])).stereotypes
        return above + [stereotype_named(name) for name in map(_bare_decorator_name, node.decorator_list) if name]

    def _attach_top_level_ops(self, module: PythonModule, tree: ast.Module) -> None:
        """The file's module functions, on a `_module` holder after its classes, as every language puts them."""
        top_ops = [PythonOperation.from_function(n, self._lines, None) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        if not top_ops:
            return
        holder = PythonClass(name=MODULE_FUNCTION_HOLDER, sequential_order=len(module.classes) + 1)
        holder.line = 1
        holder.end_line = 1
        holder.operations = top_ops
        module.classes.append(holder)

    def _preamble_of(self, tree: ast.Module) -> CodeBody:
        """Imports and constants above the first class, as written."""
        first = next((node for node in tree.body if isinstance(node, ast.ClassDef)), None)
        if first is None:
            return CodeBody()
        start = min([first.lineno] + [decorator.lineno for decorator in first.decorator_list])
        above = self._lines[: start - 1]
        return CodeBody("\n".join(above).rstrip(), self.language)

    def file_header(self, preamble: CodeBody) -> List[str]:
        lines = preamble.lines_in(self.language, "", "") or [_FUTURE_IMPORT]
        if lines[0] != _FUTURE_IMPORT:
            lines = [_FUTURE_IMPORT, ""] + lines
        if self._needs_abc() and _ABC_IMPORT not in lines:
            lines.insert(1, _ABC_IMPORT)
        return lines

    def _needs_abc(self) -> bool:
        known = [oclass.name for oclass in self.every_class()]
        return any(
            is_interface_name(oclass.name) or companion_interface_name(oclass.name, known)
            for oclass in self.every_class()
        )


def _bare_decorator_name(decorator: ast.expr) -> str:
    """The name of a decorator written with no arguments, `@entity` or `@entity()`; empty for any other."""
    if isinstance(decorator, ast.Call) and not decorator.args and not decorator.keywords:
        decorator = decorator.func
    return decorator.id if isinstance(decorator, ast.Name) else ""
