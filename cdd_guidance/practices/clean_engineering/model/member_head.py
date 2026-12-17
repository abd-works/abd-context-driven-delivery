"""MemberHead. The part of a member's own lines in code that declares it, written over in the member's language by a
declaration, every line of its body as it was."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import List, Optional

from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.parameter_list import CodeText, HeldParameter, ParameterList, Span, Written
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.python.doc_lines import LINE_WIDTH, doc_comment_lines
from cdd_guidance.practices.source_code import PYTHON, BracketStructure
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

    @property
    def unshown_parameters(self) -> List[str]:
        """Each parameter of an operation its class's read names none of, so a class card does not show it, as written:
        one that takes the rest of them, or one taken apart (`{ price, at }: Sale`). An edit keeps it where it was."""
        raise NotImplementedError(f"{type(self).__name__} must name the parameters a card does not show")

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

    def _edited(self, code: CodeText, span: Span, edits: "dict[Span, str]", declared: MemberDeclaration) -> str:
        """The text of code in span with each place of edits written over; refused when that drops a comment, but for
        the parameters, whose list keeps its own or refuses."""
        text, end = "", span[1]
        for place, written in sorted(edits.items(), reverse=True):
            self._refused_where_lost(code, place, written, declared)
            text, end = f"{written}{code.text[place[1]:end]}{text}", place[0]
        return code.text[span[0]:end] + text

    def _refused_where_lost(self, code: CodeText, span: Span, written: str, declared: MemberDeclaration) -> None:
        """Refuse declared when written, which takes the place of span, drops a comment of it, naming its line."""
        lost = code.comment_lost(span, written)
        if lost is not None:
            self._refused_holding(code, lost, declared)

    def _refused_holding(self, code: CodeText, span: Span, declared: MemberDeclaration) -> None:
        """Refuse declared for what its head holds at span, which the declaration cannot write back."""
        line = (self._member.line or 0) + code.line_at(span[0]) - self._lines_above_code
        raise MemberNotRedeclarable(self._member.name, declared.line, f"line {line} of its class's code holds `{code.text[slice(*span)]}`, which would be lost; change that line by hand")

    @property
    def _lines_above_code(self) -> int:
        """How many of the lines its code is read from stand above the line the member is declared on."""
        return 0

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
        self._code = CodeText(self._text, is_python=True)

    @property
    def _lines_above_code(self) -> int:
        return self._at

    def _place(self, line: int, column: int) -> int:
        """The place in the text of a line and a column of its syntax tree, which counts the bytes of a line."""
        before = sum(len(each) + 1 for each in self._plain[: line - 1])
        return before + len(self._plain[line - 1].encode()[:column].decode())

    def _span(self, node: ast.AST) -> Span:
        return self._place(node.lineno, node.col_offset), self._place(node.end_lineno, node.end_col_offset)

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
        self._refused_where_lost(self._code, self._span(node), line, declared)
        noted = [f"# {each}" for each in (declared.description or "").splitlines()]
        return [*self._comments_with(declared.description, self._set_in(noted)), *self._set_in(line.split("\n"))]

    def _operation(self, declared: MemberDeclaration) -> List[str]:
        node, lines = self._node, self._plain
        first = node.body[0]
        above = lines[: min([node.lineno, *(each.lineno for each in node.decorator_list)]) - 1]
        head_end = self._head_end()
        # Its body may be written on the line that ends the head: `def total(self) -> int: ...`.
        is_body_beside = bool(lines[first.lineno - 1][: first.col_offset].strip())
        body = lines[head_end:] if declared.description is None or is_body_beside else self._documented(head_end, declared.description)
        return self._set_in([*above, *self._decorators(declared), *self._signature(declared, head_end).split("\n"), *body])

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
        return [*doc_comment_lines(description.strip(), "    ", LINE_WIDTH - len(self._indent)), *rest]

    def _decorators(self, declared: MemberDeclaration) -> List[str]:
        """The decorators, as written, but for the one that says the kind when declared names another, and the setter's,
        which names its property, as a deleter's does (`@total.deleter`)."""
        kind, kept = self._kind(declared), []
        named = re.compile(rf"(\s*@\s*){re.escape(self._node.name)}(?=\s*\.\s*\w+\s*$)")
        for each in self._node.decorator_list:
            says_kind = ast.unparse(each).split(".")[-1] in (*self._MARKS.values(), "cached_property", "setter")
            if not says_kind or (kind == self._own_kind and kind != "setter"):
                kept += [named.sub(rf"\g<1>{declared.name}", line) for line in self._plain[each.lineno - 1:each.end_lineno]]
        if kind == "setter":
            return [f"@{declared.name}.setter", *kept]
        return kept if kind == self._own_kind or kind not in self._MARKS else [f"@{self._MARKS[kind]}", *kept]

    def _signature(self, declared: MemberDeclaration, head_end: int) -> str:
        """The lines from its `def` to head_end with the name, the parameters and the answer declared, every other
        character as it was."""
        node, code = self._node, self._code
        start, end = self._place(node.lineno, 0), self._place(head_end, 0) + len(self._plain[head_end - 1])
        named = re.compile(r"\s*(?:async\s+)?def\s+(?P<name>\w+)\s*").match(code.code, start)
        opened = named.end()
        if code.code[opened] == "[":
            opened = code.code.index("(", BracketStructure(code.code).closing_bracket(opened, "[", "]"))
        closed = BracketStructure(code.code).closing_bracket(opened, "(", ")")
        held = self._held_parameters(opened, closed)
        edits = {}
        returned = self._type(declared.type_hint, self._written(node.returns))
        if returned != self._written(node.returns):
            edits[(closed + 1, closed + 1) if node.returns is None else self._span(node.returns)] = f" -> {returned}" if node.returns is None else returned
        head = self._edited(code, (closed, end), edits, declared)
        listed = ParameterList(code, opened, closed, held).rewritten(self._parameters(declared, held), "", "    ", "  ")
        return f"{code.text[start:named.start('name')]}{declared.name}{code.text[named.end('name'):opened + 1]}{listed}{head}"

    ## its parameters

    @property
    def unshown_parameters(self) -> List[str]:
        arguments = self._node.args
        return [f"{stars}{self._written(each)}" for each, stars in ((arguments.vararg, "*"), (arguments.kwarg, "**")) if each is not None]

    def _held_parameters(self, opened: int, closed: int) -> List[HeldParameter]:
        """Each parameter its brackets hold, and each mark between them, in their order."""
        arguments = self._node.args
        positional = [*arguments.posonlyargs, *arguments.args]
        defaults = {id(each): value for each, value in [*zip(reversed(positional), reversed(arguments.defaults)), *zip(arguments.kwonlyargs, arguments.kw_defaults)]}
        held = [self._held_parameter(each, defaults.get(id(each))) for each in (*positional, *arguments.kwonlyargs)]
        held += [self._held_parameter(each, None, stars) for each, stars in ((arguments.vararg, "*"), (arguments.kwarg, "**")) if each is not None]
        held.sort(key=lambda each: each.span)
        gaps = zip([opened + 1, *(each.span[1] for each in held)], [*(each.span[0] for each in held), closed])
        marks = [HeldParameter(found.group(), found.span()) for start, end in gaps for found in re.compile(r"[/*]").finditer(self._code.code, start, end)]
        return sorted([*held, *marks], key=lambda each: each.span)

    def _held_parameter(self, argument: ast.arg, default: Optional[ast.expr], stars: str = "") -> HeldParameter:
        start, end = self._span(argument)
        start = self._code.code.rindex(stars, 0, start) if stars else start
        default_at = self._span(default) if default is not None else None
        # A default in brackets of its own, `(1)`, ends after them.
        closing = re.compile(r"[\s)]*(?=,)|[\s)]*\)(?=\s*\))").match(self._code.code, default_at[1]) if default_at else None
        whole = max(default_at[1], default_at[1] + len(closing.group().rstrip())) if closing else default_at[1] if default_at else end
        return HeldParameter(f"{stars}{argument.arg}", (start, whole), (start, self._span(argument)[0] + len(argument.arg)), self._span(argument.annotation) if argument.annotation is not None else None, default_at)

    def _parameters(self, declared: MemberDeclaration, held: List[HeldParameter]) -> List[Written]:
        """Each parameter as declared says it, after what Python hands the operation first, and what a class card does
        not show where it was: `*args`, `**kwargs`, the mark after the parameters given by place alone, and the star
        before those a caller names."""
        by_name = {each.name: each for each in held}
        listed = [self._parameter(each, by_name.get(each.held_as), declared) for each in declared.parameters]
        said = {each.name for each in declared.parameters}
        arguments = self._node.args
        stars = next((each for each in held if each.name.startswith("*") and not each.name.startswith("**")), None)
        named_only = {each.arg for each in arguments.kwonlyargs}
        first_named = next((at for at, each in enumerate(listed) if each.held is not None and each.held.name in named_only), None)
        if stars is not None and not any(re.match(r"\*(?!\*)", name) for name in said) and (arguments.vararg is not None or first_named is not None):
            listed.insert(len(listed) if first_named is None else first_named, self._as_it_is(stars))
        if arguments.kwarg is not None and not any(name.startswith("**") for name in said):
            listed.append(self._as_it_is(by_name[f"**{arguments.kwarg.arg}"]))
        listed = [*self._receiver(declared, by_name), *listed]
        by_place = {each.arg for each in arguments.posonlyargs}
        last = max((at for at, each in enumerate(listed, 1) if each.held is not None and each.held.name in by_place), default=0)
        if last and "/" not in said:
            listed.insert(last, self._as_it_is(by_name["/"]))
        return listed

    def _as_it_is(self, held: HeldParameter) -> Written:
        return Written(self._text[slice(*held.span)], held)

    def _receiver(self, declared: MemberDeclaration, by_name: "dict[str, HeldParameter]") -> List[Written]:
        """What Python hands the operation first: nothing, its class, or its object, as its code writes it."""
        receivers = {"static": "", "classmethod": "cls"}
        receives = receivers.get(self._kind(declared), "self")
        if not receives:
            return []
        if receives != receivers.get(self._own_kind, "self"):
            return [Written(receives)]
        return [self._as_it_is(by_name[each.arg]) for each in [*self._node.args.posonlyargs, *self._node.args.args][:1]]

    def _parameter(self, said: DeclaredParameter, held: Optional[HeldParameter], declared: MemberDeclaration) -> Written:
        """The parameter as said, with the type and the default it has where it says none."""
        hint, default = (self._text[slice(*at)] if at else "" for at in ((held.type_at, held.default_at) if held else (None, None)))
        typed = self._type(said.type_hint, hint)
        given = default if said.default is None else said.default
        if said.optional and not given:
            typed, given = f"{typed} | None" if typed else "", "None"
        if held is not None and (said.name, typed, given) == (held.name, hint, default):
            return self._as_it_is(held)
        equals = " = " if typed else "="
        written = f"{said.name}{f': {typed}' if typed else ''}{f'{equals}{given}' if given else ''}"
        if held is not None:
            self._refused_where_lost(self._code, held.span, written, declared)
        return Written(written, held)


_WORDS = r"(?P<words>(?:[A-Za-z]+\s+)*)"


class BraceMemberHead(MemberHead):
    """A TypeScript member's head, found in the text the member is written in."""

    writes_types = True
    _ACCESSES = ("public", "protected", "private")
    _KIND_WORDS = {"static": "static", "classmethod": "static", "property": "get", "setter": "set"}

    def __init__(self, member: "Operation | Property", lines: List[str], at: int) -> None:
        super().__init__(member, lines, at)
        self._text = "\n".join(lines[at:])
        self._code = CodeText(self._text)
        self._language = member.language

    def _field(self, declared: MemberDeclaration) -> List[str]:
        hint = self._member.type_hint
        typed = rf"(?P<type>\s*:\s*{self._spaced(hint)})?" if hint else "(?P<type>)"
        end = self._field_end()
        found = re.match(rf"(?P<indent>\s*){_WORDS}(?P<mark>#?)(?P<name>\w+)(?P<optional>[?!]?){typed}\s*(?:=(?!>)\s*(?P<value>.*?))?\s*$", self._text[:end], re.S)
        if found is None:
            raise MemberNotRedeclarable(self._member.name, declared.line, "its lines are not read as a field's")
        value = found["value"] if declared.default is None else declared.default
        name = self._spelled(found["mark"], found["name"], declared)
        line = f"{found['indent']}{self._words(found['words'], declared)}{name}{found['optional']}{self._typed(declared.type_hint, found['type'])}{f' = {value}' if value else ''}{self._text[end:]}"
        self._refused_where_lost(self._code, (0, end), line, declared)
        return [*self._comments_with(declared.description, self._doc(declared.description, found["indent"])), *line.split("\n")]

    def _field_end(self) -> int:
        """Where the field's code ends: at its semicolon, else before what follows it on its last line."""
        code = self._code.code
        ending = [BracketStructure(code).top_level_index(";"), code.rfind(";")]
        return next((at for at in ending if at >= 0), len(code.rstrip()))

    def _typed(self, hint: str, held: Optional[str]) -> str:
        """The type as the language writes it after a colon: the one declared, else the one held, as written."""
        return f": {self._language.type_name(hint)}" if hint and self.writes_types else (held or "")

    @staticmethod
    def _spaced(written: str) -> str:
        """A pattern for written, however its spaces break over lines."""
        return r"\s*".join(re.escape(part) for part in written.split())

    def _signature(self) -> "tuple[Optional[re.Match[str]], Optional[int]]":
        """Its head up to the bracket that opens its parameters, and where that bracket is closed; none where its lines
        are not read as an operation's."""
        code = self._code.code
        found = re.match(r"(?P<indent>\s*)(?P<words>(?:[A-Za-z]+\s+)*)(?P<name>[#*]?\w+)\s*(?P<generic><[^(]*>)?\s*\(", code)
        return found, BracketStructure(code).closing_bracket(found.end() - 1, "(", ")") if found else None

    @property
    def unshown_parameters(self) -> List[str]:
        found, closed = self._signature()
        read = {each.name.rstrip("?") for each in self._member.parameters}
        held = self._held_parameters(found.end(), closed) if closed is not None else []
        return [self._text[slice(*each.span)] for each in held if each.name not in (*read, "this")]

    def _operation(self, declared: MemberDeclaration) -> List[str]:
        code = self._code
        found, closed = self._signature()
        if closed is None:
            raise MemberNotRedeclarable(self._member.name, declared.line, "its lines are not read as an operation's")
        held = self._held_parameters(found.end(), closed)
        listed = ParameterList(code, found.end() - 1, closed, held).rewritten(self._parameters(declared, held), found["indent"], "  ", " ")
        words, mark = self._words(found["words"], declared), found["name"][0] if found["name"][0] in "#*" else ""
        edits = {found.span("name"): self._spelled(mark, found["name"].lstrip("#*"), declared)}
        if words.split() != found["words"].split():
            edits[found.span("words")] = words
        head = self._edited(code, (0, found.end()), edits, declared)
        rest = self._edited(code, (closed, len(self._text)), self._answer_edit(found["words"], closed + 1, declared), declared)
        return [*self._documented(declared.description, found["indent"]), *f"{head}{listed}{rest}".split("\n")]

    def _answer_edit(self, words: str, at: int, declared: MemberDeclaration) -> "dict[Span, str]":
        """What to write for the type declared answers, and where: over the type written from at, or at at where none
        is; nothing for a constructor, a setter, a language that writes no type, or the type it has."""
        hint = self._answered(words, declared)
        if not hint or not self.writes_types or self._member.is_constructor or self._kind(declared) == "setter":
            return {}
        held = re.compile(rf"\s*:\s*(?P<type>{self._spaced(self._member.return_type)})").match(self._text, at) if self._member.return_type else None
        if held is None and self._member.return_type:
            raise MemberNotRedeclarable(self._member.name, declared.line, "its lines are not read as an operation's")
        if held is not None and self._is_same(hint, held["type"]):
            return {}
        return {(at, held.end() if held else at): f": {self._language.type_name(hint)}"}

    @staticmethod
    def _is_same(hint: str, held: str) -> bool:
        return "".join(hint.split()) == "".join(held.split())

    def _answered(self, words: str, declared: MemberDeclaration) -> str:
        """The type declared answers, as the promise of it where an async operation, which can answer nothing else, is
        declared to answer the type alone, as its class's card says it."""
        hint = declared.type_hint
        return f"Promise<{hint}>" if hint and "async" in words.split() and not hint.startswith("Promise") else hint

    ## its parameters

    def _held_parameters(self, start: int, end: int) -> List[HeldParameter]:
        """Each parameter between start and end, in their order."""
        commas = [start + at for at in BracketStructure(self._code.code[start:end]).top_level_indexes(",")]
        spans = [self._trimmed(first, last) for first, last in zip([start, *(at + 1 for at in commas)], [*commas, end])]
        return [self._held_parameter(*span) for span in spans if span[0] < span[1]]

    def _trimmed(self, start: int, end: int) -> Span:
        """start and end without the blanks at both ends, a comment among them."""
        written = self._code.code[start:end]
        return start + len(written) - len(written.lstrip()), start + len(written.rstrip())

    def _held_parameter(self, start: int, end: int) -> HeldParameter:
        code = self._code.code[start:end]
        equals = BracketStructure(code).top_level_index("=")
        signature = code[:equals] if equals >= 0 else code
        colon = BracketStructure(signature).top_level_index(":")
        named = re.search(r"(?P<name>(?:\.\.\.)?[\w$]+)\s*(?P<optional>\??)\s*$", signature[:colon] if colon >= 0 else signature)
        type_at = self._trimmed(start + colon + 1, start + len(signature)) if colon >= 0 else None
        default_at = self._trimmed(start + equals + 1, end) if equals >= 0 else None
        if named is None:
            # It takes an object apart, `{ price, at }: Sale`, and is called by what it writes before its type.
            return HeldParameter(self._text[slice(*self._trimmed(start, start + (colon if colon >= 0 else len(signature))))], (start, end), None, type_at, default_at)
        return HeldParameter(named["name"], (start, end), (start + named.start("name"), start + named.end("name")), type_at, default_at, bool(named["optional"]))

    def _parameters(self, declared: MemberDeclaration, held: List[HeldParameter]) -> List[Written]:
        """Each parameter as declared says it, with each the class's read names none of where it was: one that takes the
        rest of them, one taken apart (`{ price, at }: Sale`) and `this`, which a class card does not show, so a
        declaration that leaves one out does not take it off."""
        by_name = {each.name: each for each in held}
        listed = [self._parameter(each, by_name.get(each.held_as), declared) for each in declared.parameters]
        known = {each.name.rstrip("?") for each in self._member.parameters} | {each.held_as for each in declared.parameters}
        for at, each in enumerate(held):
            if each.name not in known:
                self._refused_when_named_twice(each, declared)
                listed.insert(self._place_after(held[:at], each, listed), Written(self._text[slice(*each.span)], each))
        return listed

    def _refused_when_named_twice(self, held: HeldParameter, declared: MemberDeclaration) -> None:
        """Refuse declared when a parameter it declares is called what held, which is taken apart, names already."""
        named = set(re.findall(r"[\w$]+(?=\s*[,=}\]])", held.name)) if held.name_at is None else set()
        if any(each.name in named for each in declared.parameters):
            self._refused_holding(self._code, held.span, declared)

    @staticmethod
    def _place_after(before: List[HeldParameter], held: HeldParameter, listed: List[Written]) -> int:
        """Where in listed held goes: after the last of before still there, and after each one added there when a caller
        may leave held out, since none that must be given can follow it."""
        at = max((place for place, each in enumerate(listed, 1) if each.held in before), default=0)
        is_left_out = held.default_at is not None or held.name.startswith("...")
        while is_left_out and at < len(listed) and listed[at].held is None:
            at += 1
        return at

    def _parameter(self, said: DeclaredParameter, held: Optional[HeldParameter], declared: MemberDeclaration) -> Written:
        """The parameter as said, with its modifiers, and with the type and the default it has where it says none."""
        hint, default = (self._text[slice(*at)] if at else "" for at in ((held.type_at, held.default_at) if held else (None, None)))
        typed = self._language.type_name(said.type_hint) if self.writes_types and said.type_hint and not self._is_same(said.type_hint, hint) else hint
        given = default if said.default is None else said.default
        is_optional = self.writes_types and (said.optional or held is not None and held.is_optional) and not given
        if held is not None and (said.name, typed, given, is_optional) == (held.name, hint, default, held.is_optional):
            return Written(self._text[slice(*held.span)], held)
        if held is not None and held.name_at is None:
            self._refused_holding(self._code, held.span, declared)
        name = said.name if held is not None and said.name == held.name else self._language.identifier(said.name)
        modifiers = self._text[held.span[0]:held.name_at[0]] if held is not None else ""
        written = f"{modifiers}{name}{'?' if is_optional else ''}{f': {typed}' if typed else ''}{f' = {given}' if given else ''}"
        if held is not None:
            self._refused_where_lost(self._code, held.span, written, declared)
        return Written(written, held)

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
