"""A render written onto a code file that is already there: the file takes the new shape and loses nothing.

A code file holds what its model does not: bodies, comments, imports, helpers, decorators, the text between members.
So a render onto a file already there never replaces it. It edits the file:

- A class or an operation the source has and the file lacks is **added**, as the render wrote it, empty: an operation
  at the end of its class, a class after the classes the file holds.
- An operation the file has and the source lacks is **kept**: it stays in its class, moved to the end under a line that
  says it is no longer in the model and where it was, with the comments and decorators written above it. It is still
  code, so the file still runs; a person or an agent moves its body into the member that replaced it and then deletes
  it. A class only the file holds stays where it is, since a file often holds classes its model does not, such as an
  exception. So does a member whose name starts with an underscore, a constructor, and everything outside a class.
- A property the source has and the file lacks is **added** to its class, after the properties the class holds, else
  below its docstring and above its operations. A property the class already sets, such as one its constructor
  assigns (``self.lines = []``), is held, so it is not declared again.
- A class whose constructor its language writes for it, a Python ``@dataclass``, gets no constructor from the render:
  the model reads the dataclass's fields as its constructor, and writing that back as an ``__init__`` would replace
  the one the dataclass makes.
- A member both hold stays exactly as the file has it, opening line included, so nothing a person wrote is replaced.
  When the render writes that opening line otherwise, such as an operation that now takes a tax, the member is named
  as **changed** with the render's line, for whoever brings the file's line up to date.

A format that knows its files better writes the new shape onto the existing text itself: its adapter answers
``reshape(rendered, existing)`` with a *Reshaped* (harness/guidance), the text and the members it kept and added. A file
whose members this reader does not find, such as a spec of nested ``with`` blocks, falls back to the rendered shape
with the lines only the file holds set apart below it as comments.

Whichever wrote the text, it is checked: every line of the old file that carried content must be in the new text, else
*RenderWouldLoseContent* names the lines missing and the file is left as it was.
"""

from __future__ import annotations

import re
from typing import Callable

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER, OoadClass, UnreadableSource
from harness.guidance.practice_formats import KEPT_MARK, ExistingText, KeptMark, OutlinedMember, Reshaped, lead_of
from harness.markdown.format import Format

_PYTHON = "python"
# What opens a comment or a decorator line written above a member, which belongs to it.
_LEADING_MARKS = ("#", "@", "//", "/*", "*")
# The members a model does not name: a constructor, and a helper whose name starts with an underscore or a hash.
_CONSTRUCTORS = frozenset({"__init__", "constructor"})
# A decorator that makes a Python class's constructor from its fields.
_DATACLASS = re.compile(r"@(?:dataclasses\.)?dataclass\b")

Reshape = Callable[[str, str], Reshaped | None]
"""A format's own way to write a rendered shape onto existing text: ``reshape(rendered, existing)``, which answers
none for a format that leaves the writing to the Render action."""



class RenderWouldLoseContent(ValueError):
    """A render onto a file already there made text that lacks lines the file held, so it was not written."""

    def __init__(self, missing: list[str]) -> None:
        listed = "; ".join(line.strip() for line in missing)
        super().__init__(f"The render would lose {len(missing)} line(s) the file holds, so the file was left as it was: {listed}")
        self.missing = list(missing)


class CodeMember(OutlinedMember):
    """One class, function or operation of a code file: its name, the lines it covers with the comments and decorators
    written above it (``lead``, ``start``, and ``end``, the line after its last), and, for a class, its operations."""

    def __init__(self, name: str, lead: int, start: int, end: int, indent: str) -> None:
        super().__init__(name, lead, start, end, indent)
        self.operations: list[CodeMember] = []
        self.is_class = False
        # For a class: the first line of its body, and the line each property it declares is written on, by name.
        self.body = start + 1
        self.properties: dict[str, int] = {}
        # For a class: every property it holds, those its operations set included, and the last line of its opening,
        # its docstring when it has one, below which a property it lacks is declared.
        self.held_properties: set[str] = set()
        self.opening_end = start
        # For a class: whether its language writes its constructor for it, as Python's @dataclass does.
        self.makes_its_constructor = False

    @property
    def is_named_by_a_model(self) -> bool:
        return self.name not in _CONSTRUCTORS and not self.name.startswith(("_", "#"))


class CodeOutline:
    """The classes one code text holds, each with the lines it covers, its operations and its properties, as the Clean
    Engineering reader of its language reads them (``CleanEngineering.format_adapters``): Python by its syntax tree,
    TypeScript and JavaScript by their brace reading, so a brace inside a string or a line inside a docstring written
    like a member is read as the language reads it. A member's lines also take the comments and decorators written
    directly above it. A text its reader cannot read, or in a language with no reader, holds no class, and the render
    sets the file's own lines apart instead."""

    def __init__(self, text: str, language: Format) -> None:
        self.lines = text.splitlines()
        self._is_python = language.name == _PYTHON
        self.classes: dict[str, CodeMember] = {read.name: self._class(read) for read in self._read(text, language)}

    def _read(self, text: str, language: Format) -> list[OoadClass]:
        reader = CleanEngineering.format_adapters.get(language.name)
        if not isinstance(reader, type) or not language.is_code:
            return []
        try:
            model = reader().parse(text)
        except UnreadableSource:
            return []
        return [read for module in model.modules for read in module.classes if read.name != MODULE_FUNCTION_HOLDER]

    def _class(self, read: OoadClass) -> CodeMember:
        owner = self._member(read.name, read.line, read.end_line, 0)
        owner.is_class = True
        owner.body = self._body_of(owner)
        owner.operations = sorted((self._member(operation.name, operation.line, operation.end_line or operation.line, owner.body) for operation in read.operations), key=lambda member: member.start)
        inside = {index for operation in owner.operations for index in range(operation.lead, operation.end)}
        lines = {prop.name: prop.line - 1 for prop in read.properties if prop.line}
        owner.properties = {name: line for name, line in lines.items() if owner.body <= line < owner.end and line not in inside}
        owner.held_properties = set(read.source_facts.held_fields())
        owner.opening_end = self._docstring_end(owner.body) if self._is_python else owner.body - 1
        owner.makes_its_constructor = self._is_python and any(_DATACLASS.match(self.lines[index].strip()) for index in range(owner.lead, owner.start))
        return owner

    def _docstring_end(self, body: int) -> int:
        """The last line of the docstring a Python class's body opens with at body; the line above body when it opens
        with none."""
        first = self.lines[body].strip() if body < len(self.lines) else ""
        quote = next((mark for mark in ('"""', "'''") if first.lstrip("rRuUbB").startswith(mark)), None)
        if quote is None:
            return body - 1
        if first.lstrip("rRuUbB").count(quote) >= 2:
            return body
        return next((index for index in range(body + 1, len(self.lines)) if quote in self.lines[index]), body)

    def _member(self, name: str, line: int, end_line: int, floor: int) -> CodeMember:
        """The member the reader read from line to end_line, counted from one: it opens on the first of those lines
        that is no comment or decorator, and takes the ones written directly above that line."""
        start = line - 1
        while start < end_line - 1 and self.lines[start].strip().startswith(_LEADING_MARKS):
            start += 1
        indent = self.lines[start][: len(self.lines[start]) - len(self.lines[start].lstrip())]
        return CodeMember(name, lead_of(self.lines, start, indent, _LEADING_MARKS, floor), start, end_line, indent)

    def _body_of(self, owner: CodeMember) -> int:
        """The first line of a class's body: the line after its opening lines, which end with the colon a Python class
        opens with, or the brace a brace language opens with."""
        opens = ":" if self._is_python else "{"
        for index in range(owner.start, owner.end):
            written = self.lines[index].rstrip()
            if (written.endswith(opens) if self._is_python else opens in written):
                return index + 1
        return owner.start + 1


class ReshapedCode:
    """One language's way to write a rendered shape onto a code file already there, losing nothing: the format's own
    ``reshape`` when it has one, else the edit of the file described above, else the rendered shape with the file's
    own lines set apart; then the check that every line the file held is in the text."""

    def __init__(self, language: Format, reshape: Reshape | None = None) -> None:
        self._language = language
        self._reshape = reshape
        self._comment = "#" if language.name == _PYTHON else "//"

    def onto(self, existing: str, rendered: str) -> Reshaped:
        """The text of existing in the shape rendered has, with the members kept and added; raises
        *RenderWouldLoseContent* when a line existing holds is in it nowhere."""
        reshaped = (self._reshape(rendered, existing) if self._reshape is not None else None) or self._edited(existing, rendered)
        missing = ExistingText(existing).lines_not_in(reshaped.text)
        if missing:
            raise RenderWouldLoseContent(missing)
        return reshaped

    def _edited(self, existing: str, rendered: str) -> Reshaped:
        file, shape = CodeOutline(existing, self._language), CodeOutline(rendered, self._language)
        if not file.classes or not shape.classes:
            return ExistingText(existing).set_apart_below(rendered, self._comment)
        edit = _FileEdit(file, shape, self._comment)
        return Reshaped(edit.text(existing.endswith("\n")), sorted(edit.kept), sorted(edit.added), dict(sorted(edit.changed.items())))


class _FileEdit:
    """The edits that give one file the shape a render brings: operations added to its classes, operations its model
    dropped moved to the end of their class under a marking line, and classes the file lacks added after the others."""

    def __init__(self, file: CodeOutline, shape: CodeOutline, comment: str) -> None:
        self._file = file
        self._shape = shape
        self._comment = comment
        self.kept: list[str] = []
        self.added: list[str] = []
        self.changed: dict[str, str] = {}

    def text(self, ends_with_newline: bool) -> str:
        lines = list(self._file.lines)
        # From the last class up, so the lines of the classes above stay where the outline found them.
        for owner in sorted(self._file.classes.values(), key=lambda member: member.start, reverse=True):
            shaped = self._shape.classes.get(owner.name)
            if shaped is not None:
                lines[owner.start:owner.end] = self._class_lines(owner, shaped)
        lines += [line for name, shaped in self._shape.classes.items() if name not in self._file.classes for line in self._new_class(shaped)]
        return "\n".join(lines) + ("\n" if ends_with_newline else "")

    def _new_class(self, shaped: CodeMember) -> list[str]:
        self.added += [shaped.name, *(f"{shaped.name}.{operation.name}" for operation in shaped.operations)]
        return ["", "", *self._shape.lines[shaped.lead:shaped.end]]

    def _class_lines(self, owner: CodeMember, shaped: CodeMember) -> list[str]:
        """The class's lines with its operations in three runs: those it keeps as they are, those the shape adds, and
        those no longer in the model, each under its marking line."""
        lines = self._file.lines
        in_shape = {operation.name for operation in shaped.operations}
        in_file = {operation.name for operation in owner.operations}
        apart = [operation for operation in owner.operations if self._is_marked(operation) or (operation.is_named_by_a_model and operation.name not in in_shape)]
        added = [
            operation for operation in shaped.operations
            if operation.name not in in_file and not (owner.makes_its_constructor and operation.name in _CONSTRUCTORS)
        ]
        properties = [name for name in shaped.properties if name not in owner.properties and name not in owner.held_properties]
        self.kept += [f"{owner.name}.{operation.name}" for operation in apart]
        self.added += [f"{owner.name}.{name}" for name in [*properties, *(operation.name for operation in added)]]
        self._note_changed(owner, shaped)
        if not added and not properties and all(self._is_marked(operation) for operation in apart):
            return lines[owner.start:owner.end]
        closing = self._closing_of(owner)
        moved = {index for operation in apart for index in self._lines_moved(owner, operation)}
        after = max(owner.properties.values(), default=owner.opening_end)
        declared = self._declared(owner, shaped, properties)
        staying = self._trimmed([
            written for index in range(owner.start, owner.end - len(closing)) if index not in moved
            for written in ([lines[index], *declared] if index == after else [lines[index]])
        ])
        indent = self._member_indent(owner, shaped)
        new = [line for operation in added for line in ["", *self._reindented(operation, indent)]]
        kept = [line for operation in apart for line in ["", *self._set_apart(owner, operation)]]
        return [*staying, *new, *kept, *closing]

    def _declared(self, owner: CodeMember, shaped: CodeMember, properties: list[str]) -> list[str]:
        """The lines that declare the properties the shape adds, at the indent the file's class gives its members,
        with a blank line after them when the class declared none before."""
        if not properties:
            return []
        indent = self._member_indent(owner, shaped)
        written = [f"{indent}{self._shape.lines[shaped.properties[name]].strip()}" for name in properties]
        return written if owner.properties else [*written, ""]

    def _member_indent(self, owner: CodeMember, shaped: CodeMember) -> str:
        if owner.operations:
            return owner.operations[0].indent
        return shaped.operations[0].indent if shaped.operations else owner.indent + "    "

    def _note_changed(self, owner: CodeMember, shaped: CodeMember) -> None:
        """Name each operation both hold whose opening line the shape writes otherwise than the file, with the shape's."""
        in_file = {operation.name: operation for operation in owner.operations}
        for operation in shaped.operations:
            held = in_file.get(operation.name)
            written = " ".join(self._shape.lines[operation.start].split())
            if held is not None and " ".join(self._file.lines[held.start].split()) != written:
                self.changed[f"{owner.name}.{operation.name}"] = written

    def _lines_moved(self, owner: CodeMember, operation: CodeMember) -> range:
        """The lines an operation set apart leaves: its own, with the blank lines above it, which parted it from the
        member before."""
        first = operation.lead
        while first - 1 > owner.start and not self._file.lines[first - 1].strip():
            first -= 1
        return range(first, operation.end)

    def _closing_of(self, owner: CodeMember) -> list[str]:
        """The line that closes a class written with braces; none for one written by indentation."""
        last = self._file.lines[owner.end - 1]
        return [last] if last.strip().startswith("}") else []

    def _is_marked(self, operation: CodeMember) -> bool:
        """Whether an earlier render set the operation apart: its marking line is among the comments above it."""
        return KEPT_MARK.marks(self._file.lines[operation.lead:operation.start])

    def _set_apart(self, owner: CodeMember, operation: CodeMember) -> list[str]:
        """The operation's own lines under its marking line: the one it already has, else one saying where it was."""
        lines = self._file.lines
        if self._is_marked(operation):
            return lines[operation.lead:operation.end]
        marking = (
            f"{operation.indent}{self._comment} ---- {KeptMark.WORDS}: {owner.name}.{operation.name}, kept from lines "
            f"{operation.lead + 1} to {operation.end}. Move its body into the member that replaced it, then delete it. ----"
        )
        return [marking, *lines[operation.lead:operation.end]]

    def _reindented(self, operation: CodeMember, indent: str) -> list[str]:
        """The operation as the shape wrote it, at the indent the file's class gives its operations."""
        written = self._shape.lines[operation.lead:operation.end]
        return [f"{indent}{line[len(operation.indent):]}" if line.strip() else line for line in written]

    def _trimmed(self, lines: list[str]) -> list[str]:
        while lines and not lines[-1].strip():
            lines = lines[:-1]
        return lines
