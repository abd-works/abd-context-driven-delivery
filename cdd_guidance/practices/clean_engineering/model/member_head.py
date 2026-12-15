"""MemberHead. The part of a member's own lines in code that declares it, written over in the member's language by a
declaration, every line of its body as it was."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import List, Optional

from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart
from cdd_guidance.practices.source_code import PYTHON, split_top_level
from harness.annotations.name import Name

_COMMENT_MARKS = re.compile(r"^(?:#|//|/\*\*?|\*/?)\s*|\s*\*/$")


class MemberNotRedeclarable(ValueError):
    """A member is declared again as what it cannot become with its body kept, such as a field as an operation, or its
    lines are not read as a declaration; nothing is written."""

    def __init__(self, member: str, declaration: str, why: str) -> None:
        super().__init__(f"{member} cannot be declared again as {declaration!r}: {why}")
        self.member = member


class MemberHead:
    """*MemberHead* is the part of one member's lines that declares it, which a declaration is written over in the
    member's language: its decorators, its modifiers, its signature and its doc comment."""

    def __init__(self, member: "Operation | Property", lines: List[str], at: int) -> None:
        self._member = member
        self._lines = lines
        # The line of lines the declaration itself starts on, under its decorators and comments.
        self._at = at

    def redeclared(self, declared: MemberDeclaration) -> List[str]:
        """The member's lines, declared as declared says."""
        if not isinstance(self._member, Property):
            return self._operation(declared)
        if declared.is_operation:
            raise MemberNotRedeclarable(self._member.name, declared.line, "it is a field, so take it off and add the operation")
        return self._field(declared)

    def _field(self, declared: MemberDeclaration) -> List[str]:
        raise NotImplementedError(f"{type(self).__name__} must write a field")

    def _operation(self, declared: MemberDeclaration) -> List[str]:
        raise NotImplementedError(f"{type(self).__name__} must write an operation")

    def _kind(self, declared: MemberDeclaration) -> str:
        """The kind the member is of once declared: the one declared names, else its own."""
        return declared.kind or self._own_kind

    @property
    def _own_kind(self) -> str:
        member = self._member
        kinds = (("setter", member.is_setter), ("property", member.is_property), ("classmethod", member.is_classmethod), ("static", member.is_static))
        return next((kind for kind, is_so in kinds if is_so), "instance")

    def _comments_with(self, description: Optional[str], written: List[str]) -> List[str]:
        """The lines above a field, with written, its description, in place of those that describe it when one is given;
        those that name its relationship, its cardinality or where it comes from stay."""
        comments = self._lines[: self._at]
        if description is None:
            return comments
        return [*(line for line in comments if not self._describes(line)), *written]

    def _describes(self, line: str) -> bool:
        said = Property("noted")
        said.take_note(_COMMENT_MARKS.sub("", line.strip()))
        return not (said.stereotype or said.cardinality or said.origin)


class PythonMemberHead(MemberHead):
    """A Python member's head, read from its syntax tree."""

    _MARKS = {"static": "staticmethod", "classmethod": "classmethod", "property": "property"}

    def __init__(self, member: "Operation | Property", lines: List[str], at: int) -> None:
        super().__init__(member, lines, at)
        self._indent = lines[at][: len(lines[at]) - len(lines[at].lstrip())]
        self._text = textwrap.dedent("\n".join(lines))
        self._plain = self._text.split("\n")
        self._node = ast.parse(self._text).body[0]

    def _set_in(self, lines: List[str]) -> List[str]:
        return [f"{self._indent}{line}" if line else line for line in lines]

    def _written(self, node: Optional[ast.AST]) -> str:
        """node as its source writes it; nothing for none."""
        return (ast.get_source_segment(self._text, node) or "") if node is not None else ""

    @staticmethod
    def _type(hint: str, held: str = "") -> str:
        """hint as Python writes it, else the type held, as written; held too where it names the same type in quotes."""
        return held if not hint or held.strip("\"'") == hint else PYTHON.type_name(hint)

    def _field(self, declared: MemberDeclaration) -> List[str]:
        node = self._node
        value = self._written(node.value) if declared.default is None else declared.default
        after = self._plain[node.end_lineno - 1].encode()[node.end_col_offset:].decode()
        line = f"{declared.name}: {self._type(declared.type_hint, self._written(node.annotation))}{f' = {value}' if value else ''}{after}"
        noted = [f"# {each}" for each in (declared.description or "").splitlines()]
        return [*self._comments_with(declared.description, self._set_in(noted)), *self._set_in(line.split("\n"))]

    def _operation(self, declared: MemberDeclaration) -> List[str]:
        node, lines = self._node, self._plain
        first = node.body[0]
        above = lines[: min([node.lineno, *(each.lineno for each in node.decorator_list)]) - 1]
        head_end = self._head_end()
        head = self._signature(declared, spread=head_end > node.lineno)
        if lines[first.lineno - 1][: first.col_offset].strip():
            # The body is written on the line that ends the head: `def total(self) -> int: ...`.
            body = lines[first.lineno:]
            head[-1] += f" {lines[first.lineno - 1][first.col_offset:]}"
        else:
            body = lines[head_end:] if declared.description is None else self._documented(head_end, declared.description)
        return self._set_in([*above, *self._decorators(declared), *head, *body])

    def _head_end(self) -> int:
        """The line its head ends on, counted from its first."""
        node, first = self._node, self._node.body[0]
        if self._plain[first.lineno - 1][: first.col_offset].strip():
            return first.lineno
        end = first.lineno - 1
        while end > node.lineno and (not self._plain[end - 1].strip() or self._plain[end - 1].strip().startswith("#")):
            end -= 1
        return end

    def _documented(self, head_end: int, description: str) -> List[str]:
        """The lines under the head, with description as the operation's doc comment in place of the one it has."""
        held = ast.get_docstring(self._node, clean=False) is not None
        rest = self._plain[self._node.body[0].end_lineno:] if held else self._plain[head_end:]
        if not description.strip():
            return rest if any(line.strip() for line in rest) else ["    pass"]
        return [*textwrap.indent(f'"""{description.strip()}"""', "    ").split("\n"), *rest]

    def _decorators(self, declared: MemberDeclaration) -> List[str]:
        """The decorators, as written, but for the one that says the kind when declared names another, and the setter's,
        which names its property."""
        kind, kept = self._kind(declared), []
        for each in self._node.decorator_list:
            says_kind = ast.unparse(each).split(".")[-1] in (*self._MARKS.values(), "cached_property", "setter")
            if not says_kind or (kind == self._own_kind and kind != "setter"):
                kept += self._plain[each.lineno - 1:each.end_lineno]
        if kind == "setter":
            return [f"@{declared.name}.setter", *kept]
        return kept if kind == self._own_kind or kind not in self._MARKS else [f"@{self._MARKS[kind]}", *kept]

    def _signature(self, declared: MemberDeclaration, spread: bool) -> List[str]:
        """The `def` line, or its lines when it was spread over several, a parameter on each."""
        node = self._node
        returned = self._type(declared.type_hint, self._written(node.returns))
        ending = f"){f' -> {returned}' if returned else ''}:"
        opening = f"{'async ' if isinstance(node, ast.AsyncFunctionDef) else ''}def {declared.name}("
        parameters = [*self._receiver(declared), *self._parameters(declared)]
        if spread and parameters:
            return [opening, *(f"    {each}," for each in parameters), ending]
        return [f"{opening}{', '.join(parameters)}{ending}"]

    def _receiver(self, declared: MemberDeclaration) -> List[str]:
        """What Python hands the operation first: nothing, its class, or its object, by the name it has."""
        receivers = {"static": "", "classmethod": "cls"}
        receives = receivers.get(self._kind(declared), "self")
        held = [*self._node.args.posonlyargs, *self._node.args.args]
        if not receives:
            return []
        return [held[0].arg] if held and receives == receivers.get(self._own_kind, "self") else [receives]

    def _parameters(self, declared: MemberDeclaration) -> List[str]:
        """Each parameter as declared says it, with the type and default it has where declared says none. What a class
        card does not show stays: `*args`, `**kwargs`, and the star before the parameters a caller names."""
        arguments = self._node.args
        annotated = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]
        hints = {each.arg: self._written(each.annotation) for each in annotated}
        positional = [*arguments.posonlyargs, *arguments.args]
        defaults = {each.arg: value for each, value in [*zip(reversed(positional), reversed(arguments.defaults)), *zip(arguments.kwonlyargs, arguments.kw_defaults)]}
        written = [self._parameter(each, hints.get(each.held_as, ""), defaults.get(each.held_as)) for each in declared.parameters]
        said = {each.name.lstrip("*") for each in declared.parameters if each.name.startswith("*")}
        named_only = {each.arg for each in arguments.kwonlyargs}
        star = f"*{ast.unparse(arguments.vararg)}" if arguments.vararg is not None else "*"
        first_named = next((at for at, each in enumerate(declared.parameters) if each.held_as in named_only), None)
        stars_said = any(each.name.startswith("*") and not each.name.startswith("**") for each in declared.parameters)
        if not stars_said and (arguments.vararg is not None or first_named is not None):
            written.insert(len(written) if first_named is None else first_named, star)
        if arguments.kwarg is not None and arguments.kwarg.arg not in said:
            written.append(f"**{ast.unparse(arguments.kwarg)}")
        return written

    def _parameter(self, said: DeclaredParameter, hint: str, default: Optional[ast.expr]) -> str:
        typed = self._type(said.type_hint, hint)
        given = self._written(default) if said.default is None else said.default
        if said.optional and not given:
            typed, given = f"{typed} | None" if typed else "", "None"
        equals = " = " if typed else "="
        return f"{said.name}{f': {typed}' if typed else ''}{f'{equals}{given}' if given else ''}"


_WORDS = r"(?P<words>(?:[A-Za-z]+\s+)*)"
_UNKNOWN_PARAMETER = {"words": "", "optional": "", "type": "", "default": None}


class BraceMemberHead(MemberHead):
    """A TypeScript member's head, found in the text the member is written in."""

    writes_types = True
    _ACCESSES = ("public", "protected", "private")
    _KIND_WORDS = {"static": "static", "classmethod": "static", "property": "get", "setter": "set"}

    def __init__(self, member: "Operation | Property", lines: List[str], at: int) -> None:
        super().__init__(member, lines, at)
        self._text = "\n".join(lines[at:])
        self._language = member.language

    def _field(self, declared: MemberDeclaration) -> List[str]:
        hint = self._member.type_hint
        typed = rf"(?P<type>\s*:\s*{self._spaced(hint)})?" if hint else "(?P<type>)"
        found = re.match(rf"(?P<indent>\s*){_WORDS}(?P<mark>#?)(?P<name>\w+)(?P<optional>[?!]?){typed}\s*(?:=(?!>)\s*(?P<value>.*?))?(?P<end>\s*;[^;\n]*|\s*)$", self._text, re.S)
        if found is None:
            raise MemberNotRedeclarable(self._member.name, declared.line, "its lines are not read as a field's")
        value = found["value"] if declared.default is None else declared.default
        name = self._spelled(found["mark"], found["name"], declared)
        line = f"{found['indent']}{self._words(found['words'], declared)}{name}{found['optional']}{self._typed(declared.type_hint, found['type'])}{f' = {value}' if value else ''}{found['end']}"
        return [*self._comments_with(declared.description, self._doc(declared.description, found["indent"])), *line.split("\n")]

    def _typed(self, hint: str, held: Optional[str]) -> str:
        """The type as the language writes it after a colon: the one declared, else the one held, as written."""
        return f": {self._language.type_name(hint)}" if hint and self.writes_types else (held or "")

    @staticmethod
    def _spaced(written: str) -> str:
        """A pattern for written, however its spaces break over lines."""
        return r"\s*".join(re.escape(part) for part in written.split())

    def _operation(self, declared: MemberDeclaration) -> List[str]:
        found = re.match(rf"(?P<indent>\s*){_WORDS}(?P<mark>[#*]?)(?P<name>\w+)\s*(?P<generic><[^(]*>)?\s*\(", self._text)
        if found is None:
            raise MemberNotRedeclarable(self._member.name, declared.line, "its lines are not read as an operation's")
        end = self._closed(found.end() - 1)
        rest = self._text[end + 1:]
        returned = re.match(rf"\s*:\s*{self._spaced(self._member.return_type)}", rest) if self._member.return_type else None
        answered = "" if self._member.is_constructor or self._kind(declared) == "setter" else self._typed(self._answered(found["words"], declared), returned.group(0) if returned else "")
        name = self._spelled(found["mark"], found["name"], declared)
        listed = self._listed(self._text[found.end():end], found["indent"], declared)
        written = f"{found['indent']}{self._words(found['words'], declared)}{name}{found['generic'] or ''}({listed}){answered}{rest[returned.end():] if returned else rest}"
        return [*self._documented(declared.description, found["indent"]), *written.split("\n")]

    def _answered(self, words: str, declared: MemberDeclaration) -> str:
        """The type declared answers, as the promise of it where an async operation, which can answer nothing else, is
        declared to answer the type alone, as its class's card says it."""
        hint = declared.type_hint
        return f"Promise<{hint}>" if hint and "async" in words.split() and not hint.startswith("Promise") else hint

    def _closed(self, at: int) -> int:
        """The place of the bracket that closes the one at at."""
        depth = 0
        for place in range(at, len(self._text)):
            depth += {"(": 1, ")": -1}.get(self._text[place], 0)
            if not depth:
                return place
        return len(self._text)

    def _listed(self, inner: str, indent: str, declared: MemberDeclaration) -> str:
        """The parameters between the brackets, each as declared says it, on a line of its own where they were."""
        held = {found["name"]: found for found in map(self._parameter_read, split_top_level(inner)) if found}
        written = [self._parameter(each, held.get(each.held_as, _UNKNOWN_PARAMETER)) for each in declared.parameters]
        if not inner.startswith("\n") or not written:
            return ", ".join(written)
        return "\n" + "".join(f"{indent}  {each},\n" for each in written) + indent

    @staticmethod
    def _parameter_read(written: str) -> Optional[dict]:
        signature, default = default_apart(written)
        found = re.match(rf"{_WORDS}(?P<name>(?:\.\.\.)?\w+)(?P<optional>\??)(?P<type>\s*:.*)?$", signature, re.S)
        return {**found.groupdict(), "default": default} if found else None

    def _parameter(self, said: DeclaredParameter, held: dict) -> str:
        given = held["default"] if said.default is None else said.default
        name = said.name if said.name == held.get("name") else self._language.identifier(said.name)
        optional = "?" if self.writes_types and (said.optional or held["optional"]) and not given else ""
        return f"{held['words']}{name}{optional}{self._typed(said.type_hint, held['type'])}{f' = {given}' if given else ''}"

    def _words(self, written: str, declared: MemberDeclaration) -> str:
        """The modifiers before the name, as written but for those the declaration's access and kind change."""
        words = written.split()
        if declared.kind:
            words = [word for word in words if word not in self._KIND_WORDS.values()]
            if declared.kind in self._KIND_WORDS:
                at = next((index for index, word in enumerate(words) if word not in self._ACCESSES), len(words))
                words.insert(at, self._KIND_WORDS[declared.kind])
        if declared.access == "+":
            words = [word for word in words if word not in ("private", "protected")]
        elif declared.access == "-" and self.writes_types and "private" not in words:
            words = ["private", *(word for word in words if word not in self._ACCESSES)]
        return "".join(f"{word} " for word in words)

    def _spelled(self, mark: str, written: str, declared: MemberDeclaration) -> str:
        """The name as the language spells it: as it is written while the declaration gives it no other."""
        if self._member.name in ("constructor",) or Name(written).kebab == Name(declared.name).kebab:
            return f"{mark}{written}"
        return f"{mark}{self._language.identifier(declared.name)}"

    def _doc(self, description: Optional[str], indent: str) -> List[str]:
        lines = (description or "").strip().splitlines()
        if len(lines) < 2:
            return [f"{indent}/** {lines[0]} */"] if lines else []
        return [f"{indent}/**", *(f"{indent} * {line.strip()}".rstrip() for line in lines), f"{indent} */"]

    def _documented(self, description: Optional[str], indent: str) -> List[str]:
        """The lines above the declaration, with description as the doc comment in place of the one they write."""
        above = self._lines[: self._at]
        if description is None:
            return above
        start = next((at for at, line in enumerate(above) if line.strip().startswith("/**")), None)
        if start is None:
            return [*self._doc(description, indent), *above]
        end = next(at for at in range(start, len(above)) if above[at].strip().endswith("*/")) + 1
        return [*above[:start], *self._doc(description, indent), *above[end:]]


class JavaScriptMemberHead(BraceMemberHead):
    """A JavaScript member's head: it writes no type, and marks a private name with `#`."""

    writes_types = False

    def _spelled(self, mark: str, written: str, declared: MemberDeclaration) -> str:
        return super()._spelled({"-": "#", "+": ""}.get(declared.access, mark), written, declared)
