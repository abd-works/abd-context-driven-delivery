"""MemberReads. Whose member each place of one code file names, `.run`, as the practice's reading of the code says: the
class's the rename is of, another's, or one the code does not tell, so a rename writes only what it knows and names the
rest (card e8ba6f4fecb3). The reading takes a local to be what its first assignment says; here it reads the file once
for each value the local may have where the place uses it (*CodeNames* ``values_at``)."""

from __future__ import annotations

import re
from enum import Enum
from typing import TYPE_CHECKING, Callable, Iterable

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace, CopiedObject, ValueRead, placed_in
from cdd_guidance.practices.clean_engineering.model.code_scopes import CodeScopes
from cdd_guidance.practices.clean_engineering.reading.code_file import ReadOn
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import ON_OUTSIDE_OBJECTS, ON_PLAIN_VALUES, ON_UNTYPED_VALUES, ON_WHAT_OUTSIDE_OBJECTS_GIVE, OTHERWISE

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex
    from harness.graph.graph import Node

# The kinds of node whose own code the practice reads for what it calls.
_MEMBERS = ("Operation", "Property")
# What the object itself is called in its class's code, before one of its fields: `self.job`, `this.job`.
_OWN_FIELD = re.compile(r"(?:self|this)\.([\w$]+)$")
_WORD = re.compile(r"[A-Za-z_$][\w$]*")
_NOTHING = re.compile(r"(?:None|null|undefined)\b")


class Whose(Enum):
    """Whose member a place names."""

    ITS_CLASS = "the class's"
    ANOTHERS = "another's"
    # The class's by one value the object may have there, another's by the next.
    EITHER = "the class's or another's"
    NOT_TOLD = "not told"
    # No class's of the code, as far as the reading of the file says: an object from outside it, or nothing yet.
    OF_NO_CLASS = "no class's of the code"


# Whose member an object of no class of the code names, by why it has none.
_WHOSE_WITH_NO_CLASS = {"": Whose.OF_NO_CLASS, ON_OUTSIDE_OBJECTS: Whose.OF_NO_CLASS, ON_PLAIN_VALUES: Whose.ANOTHERS}


class MemberReads:
    """The places of the code file at relative, from the source root, that name a member, read by index: names is the
    file's code, nodes are every practice's nodes written in it, members are the one asked about and its overrides, and
    not_told are members of the name the code does not say to be one of those or not."""

    def __init__(self, names: CodeNames, relative: str, nodes: "Iterable[Node]", index: "CodeIndex", members: "list[Node]", not_told: "Iterable[Node]" = ()) -> None:
        self._names = names
        self._relative = relative
        self._nodes = list(nodes)
        self._index = index
        self._members = members
        self._not_told = list(not_told)
        self._member = member = members[0]
        self._callers = [node for node in self._nodes if node.type in _MEMBERS and node.practice.key == member.practice.key]
        self._classes = [node for node in self._nodes if node.type == "OoadClass" and node.practice.key == member.practice.key and node.name != MODULE_FUNCTION_HOLDER]
        # Each reading of the file, by what its lines give each local and by the caller read.
        self._readings: dict[tuple, dict[CodePlace, ReadOn]] = {}
        self._scopes: dict[object, CodeScopes] = {}
        # Each name the code reaches the object of a place through, when a type that may tell the place is declared in no file read.
        self.names_not_told: set[str] = set()

    def whose(self, place: CodePlace) -> Whose:
        """Whose member the place, one that names the member's name on an object, names."""
        caller = self._caller_at(place.line)
        values = self._names.values_at(place, self._member.name, self._span(caller), caller is not None)
        if caller is None and not self._is_in_class(place.line) and values and values[0].expression in ("self", "this"):
            # What a spec keeps on itself, which is no object of a class of the code.
            return Whose.ANOTHERS
        self._is_type_unread = False
        whose = self._of_all(values, caller, lambda value: self._read_at(value, caller))
        if self._is_type_unread and whose is not Whose.ITS_CLASS:
            self._keep_not_told(name for value in values or () for name in value.names)
        return whose

    def _keep_not_told(self, names: Iterable[str]) -> None:
        self.names_not_told |= {each for name in names for each in (name, name.lstrip("_"))}

    def whose_copy(self, copied: CopiedObject) -> Whose:
        """Whose field the copy of an object gives another value."""
        caller = self._caller_at(copied.place.line)
        values = self._names.values_of(copied, self._member.name, caller is not None)
        return self._of_all(values, caller, lambda value: self._read_expression(value.lines, value.expression, caller, value.place.line))

    def _of_all(self, values: list[ValueRead] | None, caller: "Node | None", read: Callable[[ValueRead], ReadOn | None]) -> Whose:
        """Whose it is when it is the same one's by every value the object may have."""
        if values is None:
            return Whose.NOT_TOLD
        found = set()
        for value in values:
            answered = read(value)
            handed = value.handed if answered is None or answered.holder is None else ()
            whose = self._whose_handed(value, caller, handed) if handed else self._whose_read(answered)
            if whose is Whose.NOT_TOLD and value.declared is not None:
                whose = self._whose_read(read(value.declared))
            found |= {whose, *self._whose_given_later(value, caller)}
        return self._of_every(found)

    def _whose_handed(self, value: ValueRead, caller: "Node | None", handed: tuple[str | None, ...]) -> Whose:
        """Whose it is by each of handed, the objects the one read may be."""
        return self._of_every({self._whose_read(self._read_expression(value.lines, each, caller, value.place.line)) if each is not None else Whose.NOT_TOLD for each in handed})

    @staticmethod
    def _of_every(found: set[Whose]) -> Whose:
        """Whose it is by all of found; another's for none, as a literal's is."""
        if not found:
            return Whose.ANOTHERS
        if found == {Whose.ANOTHERS, Whose.OF_NO_CLASS}:
            return Whose.OF_NO_CLASS
        return next(iter(found)) if len(found) == 1 else Whose.EITHER if Whose.ITS_CLASS in found else Whose.NOT_TOLD

    def _whose_read(self, read: ReadOn | None) -> Whose:
        if read is None or read.holder is None and read.cause in (OTHERWISE, ON_UNTYPED_VALUES, ON_WHAT_OUTSIDE_OBJECTS_GIVE) or read.holder is not None and read.member is None:
            self._is_type_unread = True
        if read is None:
            return Whose.NOT_TOLD
        # The member of each class the object may be of: the one its type names, each that type's hint names beside it,
        # and each that extends it or satisfies it.
        named = [each for each in (read.member, *read.others) if each is not None]
        if read.member is not None and self._is_member(read.member):
            return Whose.ITS_CLASS
        if any(self._is_member(each) for each in named):
            return Whose.EITHER
        if any(self._is_one_of(each, self._not_told) for each in named):
            return Whose.NOT_TOLD
        if named or read.holder is not None and self._holds_a_field(read.holder):
            return Whose.ANOTHERS
        # A class that declares no member of the name is not the one the object is of where the code runs.
        return _WHOSE_WITH_NO_CLASS.get(read.cause, Whose.NOT_TOLD) if read.holder is None else Whose.NOT_TOLD

    def _holds_a_field(self, holder: "Node") -> bool:
        """Whether holder, or a class it extends, gives itself a field of the name in its constructor, which the graph
        holds no property for."""
        line = [holder]
        for each in line:
            if self._member.name in (each.get_fact("held_fields") or {}):
                return True
            file = self._index.file(each.source.file)
            bases = (file.class_named(str(base).split("[")[0].split("<")[0].strip()) for base in each.get_fact("bases") or [])
            line += [base for base in bases if base is not None and base not in line]
        return False

    def _is_member(self, node: "Node") -> bool:
        """Whether node is one of the members, of which a getter keeps two nodes, its property and its operation."""
        return self._is_one_of(node, self._members)

    @staticmethod
    def _is_one_of(node: "Node", members: "Iterable[Node]") -> bool:
        return any(node is asked or (node.name, node.get_fact("owner"), node.source.file) == (asked.name, asked.get_fact("owner"), asked.source.file) for asked in members)

    ## one value read

    def _read_at(self, value: ValueRead, caller: "Node | None") -> ReadOn | None:
        line = value.place.line
        if caller is None and not self._is_in_class(line):
            return self._scope_of(value).read_at(value.place)
        return self._reading(value, caller, line).get(value.place)

    def _reading(self, value: ValueRead, caller: "Node | None", line: int) -> dict[CodePlace, ReadOn]:
        """What each member caller's code names is read on, by place; of a line of a class in none of its members, what
        that line's code does."""
        key = (value.key, id(caller) if caller is not None else line)
        if key not in self._readings:
            lines = value.lines
            first, span = (caller.source.start_line, self._index.span_of(caller, lines[caller.source.start_line - 1: caller.source.end_line])) if caller is not None else (line, self._index.span_after(lines[: line - 1], lines[line - 1]))
            reach = self._index.file(self._relative).reach_of(span)
            self._readings[key] = {placed_in(lines, first, span.text, at): read for at, read in reach.read_on.items()}
        return self._readings[key]

    def _read_expression(self, lines: list[str], expression: str, caller: "Node | None", line: int) -> ReadOn | None:
        """What the member's name is read on after expression, as the code at line reads it."""
        if caller is None and not self._is_in_class(line):
            return self._scopes_of(lines, None).read_after(expression, self._member.name, line)
        if caller is None:
            span = self._index.span_after(lines[: line - 1], f"{expression}.{self._member.name}")
        else:
            span = self._index.span_of(caller, [*lines[caller.source.start_line - 1: caller.source.end_line], f"\n{expression}.{self._member.name}"])
        reads = self._index.file(self._relative).reach_of(span).read_on
        return reads.get(len(span.text) - len(self._member.name))

    ## a field given several values

    def _whose_given_later(self, value: ValueRead, caller: "Node | None") -> set[Whose]:
        """Whose the member is by each other object the code gives the field the place reads it on, `self.job`, where no
        type hint says what the field holds, since the reading takes the field to be the first."""
        field = _OWN_FIELD.match(value.expression)
        if field is None:
            return set()
        declared = self._class_around(value.place.line)
        if declared is None:
            return self._whose_state(value, field.group(1)) if caller is None else set()
        lines = self._names.lines
        span = range(declared.source.start_line, declared.source.end_line + 1)
        name = re.escape(field.group(1))
        if any(re.match(rf"\s*(?:(?:public|private|protected|readonly|static)\s+)*(?:self\.|this\.)?#?{name}[?!]?\s*:(?!=)", lines[line - 1]) for line in span):
            return set()
        giving = re.compile(rf"^\s*(?:self|this)\.{name}\s*=(?!=)\s*(.+?);?\s*$")
        given = {line: found.group(1) for line in span if (found := giving.match(self._names.code_line(line)))}
        given = {line: expression for line, expression in given.items() if not _NOTHING.match(expression)}
        if len(set(given.values())) < 2:
            return set()
        return self._whose_each_given((expression, self._read_expression(lines, expression, self._caller_at(line), line)) for line, expression in given.items())

    def _whose_each_given(self, given: "Iterable[tuple[str, ReadOn | None]]") -> set[Whose]:
        """Whose the member is by each object a field is given, by the code that gives it."""
        found = set()
        for written, read in given:
            whose = self._whose_read(read)
            if whose is Whose.NOT_TOLD:
                self._keep_not_told(_WORD.findall(written))
            found.add(whose)
        return found

    def _whose_state(self, value: ValueRead, name: str) -> set[Whose]:
        """The same of what a spec keeps on `self` in its setups, given more than once in the block that sets it, or
        in a block around that one too, whose value is never the one read."""
        given, around = self._scope_of(value).given_in_scope(name, value.place.line)
        if len(given) + len(around) < 2:
            return set()
        reads = []
        for kept in given:
            lines = list(value.lines)
            for line in (*given, *around):
                if line != kept:
                    lines[line - 1] = "\n"
            reads.append((self._names.code_line(kept), self._scopes_of(lines, (value.key, kept)).read_at(value.place)))
        return self._whose_each_given(reads)

    ## where a line is

    def _scope_of(self, value: ValueRead) -> CodeScopes:
        return self._scopes_of(value.lines, value.key)

    def _scopes_of(self, lines: list[str], key: object) -> CodeScopes:
        if key is None or key not in self._scopes:
            made = CodeScopes(lines, self._index.file(self._relative), self._nodes)
            if key is None:
                return made
            self._scopes[key] = made
        return self._scopes[key]

    def _caller_at(self, line: int) -> "Node | None":
        """The operation the line is in, the innermost when one is in another, else the property it declares. A field the
        constructor assigns is a property at that line, whose own code names no parameter of the constructor."""
        around = [node for node in self._callers if node.source.start_line <= line <= node.source.end_line]
        return max(around, key=lambda node: (node.type == "Operation", node.source.start_line), default=None)

    def _class_around(self, line: int) -> "Node | None":
        return max((node for node in self._classes if node.source.start_line <= line <= node.source.end_line), key=lambda node: node.source.start_line, default=None)

    def _is_in_class(self, line: int) -> bool:
        return self._class_around(line) is not None

    def _span(self, caller: "Node | None") -> range:
        return range(caller.source.start_line, caller.source.end_line + 1) if caller is not None else range(1, len(self._names.lines) + 1)
