"""PatternNode: the verbs of an overlay's node types no practice reads, written from their templates alone. A node is
found by its path identity (``demo_tool/clean_engineering/demoView``) in the files of the project the call works on, so
every call stands alone and a restart loses nothing.

Where a node goes is its type's ``path:`` in the overlay schema: a folder (ending in /), a file, or, with no path, a
block of the file its owner is written in. A folder node's own file is written from its template at the place the
value of its field that ends in the template's extension names, such as a practice overlay's ``schema: model/schema.yaml``.

A node with no path is named under its owner by its naming field (``SchemaNodeTools.naming_field``), such as a
section by its heading, and is the block its template's first line starts: a markdown heading's block runs to the next
heading of its level or above, a YAML entry's to the next line that starts a top-level entry. A new one goes at the end
of its owner's block, and a type that owns its own type, such as a section its subsections, writes each level one
heading deeper (its template's ``{{depth|hashes}}``).

show, new and new_<child> are built for every type; edit_<field> for a type written as a markdown block, whose text it
writes again under the same heading, its subsections left as they are; add_to_<field> for a list field of a block whose
items its template's lines tell apart from every other line (``ListLines``), such as a node type's comments, links or
constraints; edit_in_<field>, which writes one item of such a field again, found by its key or its position; and rename for a root written
as a folder, such as an overlay, which moves its folder, each file named after it, and every markdown link to them
(``is_built``). The schema's other verbs are not built yet."""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from harness.graph.patterned_files import PatternedFiles
from harness.graph.schema_node_tools import NodeTool, SchemaNodeTools
from harness.guidance.schema import Schema

_PLACEHOLDER = re.compile(r"\{(\w+)\}")
_HEADING = re.compile(r"^(#+) ")
_YAML_ENTRY = re.compile(r"^[^\s#]")
_FENCE = "```"
_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s#]+)(#[^)\s]*)?\)")


def is_built(tool: NodeTool, tools: SchemaNodeTools, template: Path | None) -> bool:
    """Whether PatternNode runs tool's verb, given the schema's tools and the template of tool's node type."""
    if tool.verb in ("show", "new") or tool.verb.startswith("new_"):
        return True
    if tool.verb == "rename":
        return tools.is_root(tool.node_type) and tools.path_of(tool.node_type).endswith("/")
    if tool.verb == "remove":
        return tools.path_of(tool.node_type).endswith("/") or (not tools.path_of(tool.node_type) and template is not None)
    if tool.verb.startswith(("add_to_", "edit_in_")):
        if template is None:
            return False
        listed = ListLines.of(template, relationship_fields(tools.schema, tool.node_type))
        return listed.line_of(tool.target) is not None and (tool.verb.startswith("edit_in_") or listed.told_apart(tool.target))
    return tool.verb.startswith("edit_") and not tools.path_of(tool.node_type) and template is not None and template.suffix == ".md"


_COUNTED = re.compile(r"\[\d+(?:\.\.(?:\d+|\*))?\]$")
_COMMENT = re.compile(r'^((?:[^"#]|"[^"]*")*?)\s+#.*$')
_KEYED = re.compile(r"^(\w+)\??:")


def relationship_fields(schema: Schema, key: str) -> frozenset[str]:
    """The list fields of key's type whose items are relationships, each ending in its cardinality: those whose line's
    comment starts ``relationships:``, such as a node type's links."""
    kind = schema.types.get(key)
    meanings = kind.meanings if kind is not None else {}
    return frozenset(name for name, meaning in meanings.items() if meaning.startswith("relationships:"))


@dataclass(frozen=True)
class TemplateLine:
    """One line of a block's template: the list field it writes one line for each item of (none for a fixed line), the
    text before and after that field's placeholder (a fixed line's text before its first placeholder), its indentation,
    and the line above it with less indentation that it is written under (header)."""

    index: int
    text: str
    field: str | None
    before: str
    after: str
    header: int

    @property
    def indent(self) -> int:
        return len(self.text) - len(self.text.lstrip())


@dataclass(frozen=True)
class Item:
    """One item of a list field as a block holds it: its lines, from first to end (not included), continuation lines
    with it, and its text without the line's form around it."""

    first: int
    end: int
    text: str

    @property
    def key(self) -> str:
        keyed = _KEYED.match(self.text)
        return keyed.group(1) if keyed else ""


class ListLines:
    """How a block written from its template holds the items of its list fields. Each written line is matched to the
    template line it was written from: a fixed line by its own text, such as a node type's ``  - is:`` or ``  where:``,
    an item by its field's line form under the same header, such as a constraint under ``  where:``; a line indented
    further than the item above it carries on that item. Two list fields of one line form under one header, such as a
    node type's fields and links, are told apart by the schema's grammar: an item ending in a cardinality belongs to
    the one of them the schema says holds relationships (``relationship_fields``), every other item to the other.
    Without that, their items are found only by key, never by position, and none is added."""

    def __init__(self, lines: list[TemplateLine], relationships: frozenset[str]) -> None:
        self.template = lines
        self.relationships = relationships

    @classmethod
    def of(cls, template: Path, relationships: frozenset[str] = frozenset()) -> ListLines:
        lines: list[TemplateLine] = []
        written = template.read_text(encoding="utf-8").splitlines()
        first = next((index for index, text in enumerate(written) if text.strip()), 0)
        for index, text in enumerate(written[first:]):
            listed = re.search(r"\{\{(\w+)\*\}\}", text)
            field, before, after = (listed.group(1), text[:listed.start()], text[listed.end():]) if listed else (None, text.split("{{")[0], "")
            indent = len(text) - len(text.lstrip())
            header = next((line.index for line in reversed(lines) if line.text.strip() and line.indent < indent), 0)
            lines.append(TemplateLine(index, text, field, before, after, header))
        return cls(lines, relationships)

    def line_of(self, field_name: str) -> TemplateLine | None:
        line = next((line for line in self.template if line.field == field_name), None)
        return line if line is not None and line.before.strip() else None

    def sharing(self, field_name: str) -> list[TemplateLine]:
        """The list lines of field_name's form and header, its own first."""
        own = self.line_of(field_name)
        if own is None:
            return []
        return [own] + [line for line in self.template if line.field not in (None, field_name)
                        and (line.before, line.after, line.header) == (own.before, own.after, own.header)]

    def told_apart(self, field_name: str) -> bool:
        """Whether field_name's items are known from every other line of the block, so they can be counted and added to."""
        shared = self.sharing(field_name)
        if len(shared) == 1:
            return True
        return len(shared) == 2 and sum(line.field in self.relationships for line in shared) == 1

    def items(self, lines: list[str], start: int, end: int, field_name: str, by_key: bool = False) -> list[Item]:
        """The items of field_name the block from start to end holds, in order; by_key also takes the items of a field
        of its form it is not told apart from, since a key names one line of the block whichever field holds it."""
        fields = {field_name} | ({line.field for line in self.sharing(field_name)} if by_key and not self.told_apart(field_name) else set())
        return [item for owner, item in self._read(lines, start, end) if owner in fields or (isinstance(owner, frozenset) and owner & fields)]

    def insert_at(self, lines: list[str], start: int, end: int, field_name: str) -> tuple[int, list[str]]:
        """Where a new item of field_name goes, after the items it holds, else after everything written from the template
        lines above its own, and the header line to write first when the block holds none."""
        own = self.line_of(field_name)
        read = self._read(lines, start, end)
        held = [item for owner, item in read if owner == field_name]
        if held:
            return held[-1].end, []
        order = {(line.field if line.field is not None else line.index): line.index for line in self.template}
        placed = lambda owner: min(order[field] for field in owner) if isinstance(owner, frozenset) else order.get(owner, -1)
        above = [item for owner, item in read if placed(owner) < own.index]
        at = max((item.end for item in above), default=start + 1)
        header = self.template[own.header]
        has_header = own.header == 0 or any(owner == header.index for owner, _ in read)
        return at, [] if has_header else [header.text.rstrip()]

    def wrote(self, line: str) -> bool:
        """Whether a line of the template's top level could have written line."""
        return self._owner(line, 0) is not None

    def written(self, field_name: str, item: str) -> str:
        own = self.line_of(field_name)
        return f"{own.before}{item}{own.after}".rstrip()

    def _read(self, lines: list[str], start: int, end: int) -> list[tuple]:
        """Each (owner, Item) of the block: owner the list field an item belongs to, a frozenset of the fields it could
        belong to when they are not told apart, or the index of the fixed template line it was written from."""
        read: list[list] = []
        header = 0
        for index in range(start + 1, end):
            line = lines[index]
            if not line.strip():
                continue
            owner = self._owner(line, header) or self._owner(line, 0)
            if owner is None:
                if read and len(line) - len(line.lstrip()) > len(lines[read[-1][1]]) - len(lines[read[-1][1]].lstrip()):
                    read[-1][2] = index + 1
                continue
            if isinstance(owner, int) and any(other.header == owner for other in self.template):
                header = owner
            read.append([owner, index, index + 1])
        return [(owner, Item(first, last, self._text(owner, lines[first]))) for owner, first, last in read]

    def _owner(self, line: str, header: int):
        fixed = [candidate for candidate in self.template if candidate.field is None and candidate.header == header and candidate.index != 0
                 and candidate.before.strip() and (line.startswith(candidate.before) if "{{" in candidate.text else line.rstrip() == candidate.text.rstrip())]
        listed = [candidate for candidate in self.template if candidate.field is not None and candidate.header == header
                  and candidate.before.strip() and (line.startswith(candidate.before) or line.rstrip() == candidate.before.rstrip()) and line.endswith(candidate.after)]
        longest = max((len(candidate.before) for candidate in listed), default=0)
        fixed = [candidate for candidate in fixed if len(candidate.before) > longest]
        if fixed:
            return max(fixed, key=lambda candidate: len(candidate.before)).index
        if not listed:
            return None
        if len(listed) == 1:
            return listed[0].field
        fields = frozenset(candidate.field for candidate in listed)
        related = fields & self.relationships
        if len(listed) == 2 and len(related) == 1:
            return next(iter(related)) if self._counted(line, listed[0]) else next(iter(fields - related))
        return fields

    @staticmethod
    def _counted(line: str, form: TemplateLine) -> bool:
        text = line[len(form.before):]
        uncommented = _COMMENT.match(text)
        return bool(_COUNTED.search((uncommented.group(1) if uncommented else text).strip()))

    def _text(self, owner, line: str) -> str:
        form = next((candidate for candidate in self.template if candidate.field == owner), None)
        if form is None and isinstance(owner, frozenset):
            form = next(candidate for candidate in self.template if candidate.field in owner)
        if form is None:
            return line.strip()
        text = line[len(form.before):]
        return text[: len(text) - len(form.after)] if form.after and text.endswith(form.after) else text


class ItemNotHeld(LookupError):
    """An item of a list field addressed by a key or position the block does not hold, refused before anything is
    written."""

    def __init__(self, field_name: str, identity: str, address) -> None:
        super().__init__(f"the {field_name} of {identity!r} hold no item at {address!r}")


class ItemsNotToldApart(ValueError):
    """An item addressed by position, or added, in a list field whose items share their line with another field's and
    the schema does not tell them apart: refused before anything is written; address it by its key."""

    def __init__(self, field_name: str) -> None:
        super().__init__(f"the items of {field_name} are not told apart from another field's: address one by its key")


class OwnerNotHeld(LookupError):
    """A node named by a path identity the project's files do not hold, refused before anything is written."""

    def __init__(self, node_type: str, identity: str) -> None:
        super().__init__(f"the project holds no {node_type} at {identity!r}")


class NodeAlreadyHeld(ValueError):
    """A new node whose path identity the project's files already hold, refused before anything is written."""

    def __init__(self, node_type: str, identity: str) -> None:
        super().__init__(f"the project already holds the {node_type} {identity!r}")


@dataclass
class Placed:
    """Where one node is: its type, its path identity, the folder it is (for a folder type), the file it is written
    in, the lines of that file it is (from start to end, not included; the whole file when start is None), how many
    nodes of its own type it stands under plus one (depth), and the placeholder values the nodes from its root down to
    it give."""

    node_type: str
    identity: str
    folder: Path | None
    file: Path | None
    values: dict = field(default_factory=dict)
    start: int | None = None
    end: int | None = None
    depth: int = 1

    def lines(self) -> list[str]:
        return self.file.read_text(encoding="utf-8").splitlines() if self.file is not None and self.file.is_file() else []

    def span(self) -> tuple[int, int]:
        """The lines of its file it is: its own block, or the whole file."""
        return (self.start, self.end) if self.start is not None else (0, len(self.lines()))

    def text(self) -> str:
        """Its body: the lines after its first line before the first block under it, without blank lines around them."""
        if self.start is None:
            return ""
        lines = self.lines()
        return "\n".join(lines[self.start + 1:_own_end(lines, self.start, self.end)]).strip("\n")

    def shown(self, project: Path) -> dict:
        relative = lambda place: place.relative_to(project).as_posix() if place is not None else ""
        shown = {"type": self.node_type, "node": self.identity, "folder": relative(self.folder), "file": relative(self.file)}
        if self.start is not None:
            shown.update(line=self.start + 1, text=self.text())
        return shown


def _unfenced(lines: list[str], start: int, end: int):
    """Each (index, line) from start to end that is outside a fenced code block, which can hold lines that look like
    headings or entries."""
    fenced = False
    for index in range(start, end):
        line = lines[index]
        if line.lstrip().startswith(_FENCE):
            fenced = not fenced
            continue
        if not fenced:
            yield index, line


def _block_end(lines: list[str], start: int, limit: int) -> int:
    """Where the block whose first line is at start ends, before limit: at the next heading of its level or above, or
    at the next line that starts a top-level YAML entry."""
    heading = _HEADING.match(lines[start])
    for index, line in _unfenced(lines, start + 1, limit):
        found = _HEADING.match(line)
        if heading and found and len(found.group(1)) <= len(heading.group(1)):
            return index
        if not heading and _YAML_ENTRY.match(line):
            return index
    return limit


def _own_end(lines: list[str], start: int, limit: int) -> int:
    """Where a markdown block's own text ends: at its first heading of any level, or the block's end."""
    if not _HEADING.match(lines[start]):
        return limit
    return next((index for index, line in _unfenced(lines, start + 1, limit) if _HEADING.match(line)), limit)


_ONE_FIELD = re.compile(r"^([^{]*)\{\{(\w+)\}\}([^{]*)$")


class HeldValues:
    """The values a markdown block already holds, read back against the template it was written from, so an edit of one
    field writes the block again with every other field as it was: a field with text of its own around it on its line,
    such as a fence's ``action: {{action}}``, from the block's line that has that text; a field that is a whole line,
    such as ``{{text}}``, from the block's lines no other template line wrote. Its first line, which names it, is its
    owner's to read, and blank lines are the body's."""

    def __init__(self, template_lines: list[str]) -> None:
        self._fixed = {line for line in template_lines[1:] if line.strip() and "{{" not in line}
        self._framed = [match.groups() for match in map(_ONE_FIELD.match, template_lines[1:]) if match and (match.group(1) or match.group(3))]
        self._body = next((match.group(2) for match in map(_ONE_FIELD.match, template_lines[1:]) if match and not match.group(1) and not match.group(3)), "")

    def read(self, own_lines: list[str]) -> dict[str, str]:
        """The field values own_lines, the block's lines after its first, hold."""
        values: dict[str, str] = {}
        body: list[str] = []
        for line in own_lines:
            if line in self._fixed:
                continue
            framed = next(((name, before, after) for before, name, after in self._framed if name not in values and self._frames(line, before, after)), None)
            if framed is None:
                body.append(line)
                continue
            name, before, after = framed
            values[name] = line[len(before):len(line) - len(after)]
        if self._body:
            values[self._body] = "\n".join(body).strip("\n")
        return values

    def _frames(self, line: str, before: str, after: str) -> bool:
        return line.startswith(before) and line.endswith(after) and len(line) >= len(before) + len(after)


class PatternNode:
    """The built verbs of every node type of one overlay schema, on one project."""

    def __init__(self, project: Path, schema: Schema, files: PatternedFiles, practice: str) -> None:
        self.project = Path(project)
        self.schema = schema
        self.tools = SchemaNodeTools(schema)
        self.files = files
        self.practice = practice

    def new(self, tool: NodeTool, name: str) -> dict:
        """Make a node of a root type, named name: its folder, and its file from its template."""
        key = tool.node_type
        values = {self.tools.identity_placeholder(key): name, "name": name}
        placed = self._placed_new(key, name, values, owner=None)
        return placed.shown(self.project)

    def show(self, tool: NodeTool, identity: str) -> dict:
        return self.placed(tool.node_type, identity).shown(self.project)

    def new_child(self, tool: NodeTool, identity: str, arguments: dict) -> dict:
        owner = self.placed(tool.node_type, identity)
        child = tool.target
        part = self._identity_part(child, arguments)
        values = {**owner.values, **arguments}
        naming = self.tools.naming_field(child)
        if naming:
            values[naming] = part
        return self._placed_new(child, f"{identity}/{part}", values, owner).shown(self.project)

    def edit(self, tool: NodeTool, identity: str, value) -> dict:
        """Write the node at identity again from its template with its field tool.target set to value and every other
        field as it holds it (*HeldValues*), over its own lines only: its first line and its text, never a block under
        it."""
        placed = self.placed(tool.node_type, identity)
        template = self.files.template(self.practice, tool.node_type)
        lines = placed.lines()
        own_end = _own_end(lines, placed.start, placed.end)
        held = HeldValues(template.read_text(encoding="utf-8").splitlines()).read(lines[placed.start + 1:own_end])
        self.files.replace(placed.file, placed.start, own_end, self.files.filled(template, {**held, **placed.values, tool.target: value}))
        return self.placed(tool.node_type, identity).shown(self.project)

    def rename(self, tool: NodeTool, identity: str, name: str) -> dict:
        """Rename the root at identity to name: its folder moves to where its path puts name, each file of a type whose
        path names it by its identity alone moves with it, such as an overlay's document {overlay}.md, and every
        markdown link beside its folder that reached them reaches them where they are now. A name another root holds is
        refused before anything moves."""
        key = tool.node_type
        placed = self.placed(key, identity)
        renamed = self._at(key, name, {self.tools.identity_placeholder(key): name}, None)
        if renamed.folder.exists():
            raise NodeAlreadyHeld(key, name)
        moved = {placed.folder: renamed.folder, **self._files_named_by(key, placed.folder, identity, renamed.folder, name)}
        placed.folder.rename(renamed.folder)
        for old, new in moved.items():
            if old != placed.folder:
                (renamed.folder / old.relative_to(placed.folder)).rename(new)
        self._links_carried(renamed.folder.parent, moved, placed.folder, renamed.folder)
        return self.placed(key, name).shown(self.project)

    def add_to(self, tool: NodeTool, identity: str, items: list[str]) -> dict:
        """Write each item of the list field tool.target of the block at identity, in order, after the items it holds,
        or, when it holds none, after what the template lines above its own wrote, under its header line, which is
        written first when the block has none (a node type's ``  where:`` for its first constraint)."""
        placed = self.placed(tool.node_type, identity)
        listed = self._list_lines(tool)
        if not listed.told_apart(tool.target):
            raise ItemsNotToldApart(tool.target)
        lines = placed.lines()
        start, end = self._own_lines(placed, listed, lines)
        at, header = listed.insert_at(lines, start, end, tool.target)
        lines[at:at] = header + [listed.written(tool.target, item) for item in items]
        placed.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.placed(tool.node_type, identity).shown(self.project)

    def edit_in(self, tool: NodeTool, identity: str, item: str, key: str = "", position: int = 0) -> dict:
        """Write the one item of the list field tool.target of the block at identity that key names (the name before its
        colon, such as a link's) or that stands at position (counted from 1) again as item, its continuation lines
        with it, every other line left as it is. Give key or position, not both; position needs the field's items told
        apart from another field's of the same line (``ListLines``)."""
        if bool(key) == bool(position):
            raise ValueError("give the item's key or its position, one of them")
        placed = self.placed(tool.node_type, identity)
        listed = self._list_lines(tool)
        lines = placed.lines()
        start, end = self._own_lines(placed, listed, lines)
        if position:
            if not listed.told_apart(tool.target):
                raise ItemsNotToldApart(tool.target)
            held = listed.items(lines, start, end, tool.target)
            found = held[position - 1] if 0 < position <= len(held) else None
        else:
            found = next((held for held in listed.items(lines, start, end, tool.target, by_key=True) if held.key == key), None)
        if found is None:
            raise ItemNotHeld(tool.target, identity, key or position)
        lines[found.first:found.end] = [listed.written(tool.target, item)]
        placed.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.placed(tool.node_type, identity).shown(self.project)

    def remove(self, tool: NodeTool, identity: str) -> dict:
        """Take the node at identity out of the project: the folder it is, every file under it with it, or the lines of
        its block in its owner's file; answer what was removed. A node the project does not hold is refused before
        anything is removed (*OwnerNotHeld*)."""
        placed = self.placed(tool.node_type, identity)
        if placed.folder is not None:
            shutil.rmtree(placed.folder)
            return {"type": tool.node_type, "node": identity, "removed": placed.folder.relative_to(self.project).as_posix()}
        lines = placed.lines()
        del lines[placed.start:placed.end]
        placed.file.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
        return {"type": tool.node_type, "node": identity, "removed": f"{placed.file.relative_to(self.project).as_posix()}:{placed.start + 1}"}

    @staticmethod
    def _own_lines(placed: Placed, listed: ListLines, lines: list[str]) -> tuple[int, int]:
        """The lines a node's list fields are read from, as ListLines reads a block, after its first line: a block's own,
        or, for a node that is a whole file, such as a practice overlay's schema, the lines its template writes at the
        file's top, up to the first line no template line wrote (the node types under its header)."""
        if placed.start is not None:
            return placed.start, placed.end
        end = next((index for index, line in enumerate(lines) if line.strip() and not listed.wrote(line)), len(lines))
        return -1, end

    def _list_lines(self, tool: NodeTool) -> ListLines:
        template = self.files.template(self.practice, tool.node_type)
        return ListLines.of(template, relationship_fields(self.schema, tool.node_type))

    def _files_named_by(self, key: str, folder: Path, identity: str, new_folder: Path, name: str) -> dict[Path, Path]:
        """Each file under folder of a type whose path's one placeholder is key's identity, with where it goes when the
        root is named name."""
        placeholder = self.tools.identity_placeholder(key)
        moved: dict[Path, Path] = {}
        for other in self.schema.types:
            path = self.tools.path_of(other)
            if other == key or path.endswith("/") or set(_PLACEHOLDER.findall(path)) != {placeholder}:
                continue
            old = self.project / path.replace("{" + placeholder + "}", identity)
            if old.is_file() and folder in old.parents:
                moved[old] = self.project / path.replace("{" + placeholder + "}", name)
        return moved

    def _links_carried(self, beside: Path, moved: dict[Path, Path], folder: Path, new_folder: Path) -> None:
        """Every markdown file under beside with its links to a moved folder or file pointed where it is now, and a
        link's text that showed the old file's name or the old path showing the new one."""
        def now(old: Path) -> Path | None:
            if old in moved:
                return moved[old]
            return new_folder / old.relative_to(folder) if old == folder or folder in old.parents else None

        back = {new: old for old, new in moved.items()}
        for markdown in beside.rglob("*.md"):
            was = back.get(markdown) or (folder / markdown.relative_to(new_folder) if new_folder in markdown.parents else markdown)
            text = markdown.read_text(encoding="utf-8")

            def carried(match: re.Match) -> str:
                shown, target = match.group(1), match.group(2)
                if "://" in target or target.startswith("/"):
                    return match.group(0)
                old = Path(os.path.normpath(was.parent / target))
                reached = now(old)
                if reached is None:
                    return match.group(0)
                relative = Path(os.path.relpath(reached, markdown.parent)).as_posix()
                shown = {old.name: reached.name, target: relative}.get(shown, shown)
                return f"[{shown}]({relative}{match.group(3) or ''})"

            written = _LINK.sub(carried, text)
            if written != text:
                markdown.write_text(written, encoding="utf-8")

    def placed(self, node_type: str, identity: str) -> Placed:
        """The node of node_type at identity, as the project's files hold it."""
        parts = identity.split("/")
        chain = self.tools.chain_of_length(node_type, len(parts))
        if chain is None:
            raise OwnerNotHeld(node_type, identity)
        values: dict = {}
        placed: Placed | None = None
        for depth, (key, part) in enumerate(zip(chain, parts)):
            named_by = self.tools.identity_placeholder(key) or ("" if self.tools.path_of(key) else self.tools.naming_field(key))
            if named_by:
                values[named_by] = part
            placed = self._at(key, "/".join(parts[: depth + 1]), values, placed)
            if not self._holds(placed):
                raise OwnerNotHeld(key, placed.identity)
        return placed

    def _at(self, key: str, identity: str, values: dict, owner: Placed | None) -> Placed:
        path = self.tools.path_of(key)
        if not path:
            depth = owner.depth + 1 if owner is not None and owner.node_type == key else 1
            placed = Placed(key, identity, None, owner.file if owner else None, {**values, "depth": depth}, depth=depth)
            return self._found_in(placed, owner)
        place = self.project / _PLACEHOLDER.sub(lambda match: str(values.get(match.group(1), "*")), path)
        if path.endswith("/"):
            return Placed(key, identity, place, self._folder_file(key, place), dict(values))
        return Placed(key, identity, None, self._one(place), dict(values))

    def _found_in(self, placed: Placed, owner: Placed | None) -> Placed:
        """placed with the lines of its block, when its first line stands in its owner's block."""
        lines = placed.lines()
        if owner is None or not lines:
            return placed
        start, end = owner.span()
        entry = self._entry_line(placed.node_type, placed.values)
        first = start if owner.start is None else start + 1
        found = next((index for index, line in _unfenced(lines, first, end) if line == entry), None)
        if found is not None:
            placed.start, placed.end = found, _block_end(lines, found, end)
        return placed

    def _holds(self, placed: Placed) -> bool:
        if placed.folder is not None:
            return placed.folder.is_dir()
        if placed.file is None or not placed.file.is_file():
            return False
        if self.tools.path_of(placed.node_type):
            return True
        return placed.start is not None

    def _placed_new(self, key: str, identity: str, values: dict, owner: Placed | None) -> Placed:
        path = self.tools.path_of(key)
        template = self.files.template(self.practice, key)
        if not path:
            placed = self._at(key, identity, values, owner)
            if self._holds(placed):
                raise NodeAlreadyHeld(key, identity)
            if template is not None and placed.file is not None:
                text = self.files.filled(template, placed.values)
                if owner is not None and owner.start is not None:
                    self.files.insert(placed.file, text, owner.end)
                else:
                    self.files.write(placed.file, text)
            return placed
        place = self.project / _PLACEHOLDER.sub(lambda match: str(values.get(match.group(1), "")), path)
        if path.endswith("/"):
            if place.is_dir():
                raise NodeAlreadyHeld(key, identity)
            place.mkdir(parents=True)
            file = self._folder_file_named(key, place, values, template)
            if file is not None:
                self.files.write(file, self.files.filled(template, values))
            return Placed(key, identity, place, file, values)
        if place.is_file() and self._file_holds(place, template, values):
            raise NodeAlreadyHeld(key, identity)
        if template is not None:
            self.files.write(place, self.files.filled(template, values))
        return Placed(key, identity, None, place, values)

    def _identity_part(self, key: str, arguments: dict) -> str:
        """What names a new node of key's type under its owner: its naming field, else its type."""
        naming = self.tools.naming_field(key)
        named = arguments.get(naming) if naming else None
        return str(named) if named else key

    def _folder_file_named(self, key: str, folder: Path, values: dict, template: Path | None) -> Path | None:
        """The file a new folder node's template is written as: the place its field ending in the template's extension
        names."""
        if template is None:
            return None
        named = next((str(value) for value in values.values() if isinstance(value, str) and value.endswith(template.suffix)), "")
        return folder / named if named else None

    def _folder_file(self, key: str, folder: Path) -> Path | None:
        """The file a folder node already written holds its template in: the one file of the template's extension
        under it, nearest first."""
        template = self.files.template(self.practice, key)
        if template is None or not folder.is_dir():
            return None
        return next(iter(sorted(folder.rglob(f"*{template.suffix}"), key=lambda file: len(file.parts))), None)

    def _one(self, place: Path) -> Path:
        """place itself, or, when a placeholder no identity fills was left as *, the first file it matches."""
        if "*" not in place.as_posix():
            return place
        found = sorted(Path(place.anchor).glob(place.as_posix()[len(place.anchor):]))
        return found[0] if found else place

    def _entry_line(self, key: str, values: dict) -> str:
        """The first line of key's template with its values, which names an entry in its owner's file."""
        template = self.files.template(self.practice, key)
        lines = [line for line in self.files.filled(template, values).splitlines() if line.strip()] if template else []
        return lines[0] if lines else ""

    def _file_holds(self, place: Path, template: Path | None, values: dict) -> bool:
        """Whether the file at place already holds the node: its class, for a template that writes one, since one
        Python file may hold several; else the file being there at all."""
        classes = [line for line in self.files.filled(template, values).splitlines() if line.startswith("class ")] if template else []
        return classes[0] in place.read_text(encoding="utf-8") if classes else True
