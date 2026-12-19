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
items its template's line tells apart (``ListLines``), such as a node type's comments; and rename for a root written
as a folder, such as an overlay, which moves its folder, each file named after it, and every markdown link to them
(``is_built``). The schema's other verbs are not built yet."""

from __future__ import annotations

import os
import re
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
    if tool.verb.startswith("add_to_"):
        return not tools.path_of(tool.node_type) and template is not None and ListLines.of(template, tool.target) is not None
    return tool.verb.startswith("edit_") and not tools.path_of(tool.node_type) and template is not None and template.suffix == ".md"


@dataclass(frozen=True)
class ListLines:
    """How a block writes the items of one of its list fields: each as its template's line for the field, the text
    before the placeholder and after it. Its items are found by that text alone, so it holds only for a field whose
    line no other line of the template starts the same way, written right under the block's first line, such as a
    node type's comments (``  # {{comments*}}``); a field whose items could not be told apart from other lines is not
    built."""

    before: str
    after: str

    @classmethod
    def of(cls, template: Path, field_name: str) -> ListLines | None:
        lines = template.read_text(encoding="utf-8").splitlines()
        marker = "{{" + field_name + "*}}"
        index = next((index for index, line in enumerate(lines) if marker in line), None)
        first = next((index for index, line in enumerate(lines) if line.strip()), None)
        if index is None or index != first + 1:
            return None
        before, after = lines[index].split(marker, 1)
        others = [line for number, line in enumerate(lines) if number != index]
        if not before.strip() or any(line.startswith(before) for line in others):
            return None
        return cls(before, after)

    def holds(self, line: str) -> bool:
        return line.startswith(self.before) and line.endswith(self.after)

    def written(self, item: str) -> str:
        return f"{self.before}{item}{self.after}".rstrip()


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
        """Write the node at identity again from its template with its field tool.target set to value, over its own
        lines only: its first line and its text, never a block under it."""
        placed = self.placed(tool.node_type, identity)
        template = self.files.template(self.practice, tool.node_type)
        own_end = _own_end(placed.lines(), placed.start, placed.end)
        self.files.replace(placed.file, placed.start, own_end, self.files.filled(template, {**placed.values, tool.target: value}))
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
        or right under its first line when it holds none."""
        placed = self.placed(tool.node_type, identity)
        listed = ListLines.of(self.files.template(self.practice, tool.node_type), tool.target)
        lines = placed.lines()
        held = [index for index in range(placed.start + 1, placed.end) if listed.holds(lines[index])]
        at = held[-1] + 1 if held else placed.start + 1
        lines[at:at] = [listed.written(item) for item in items]
        placed.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.placed(tool.node_type, identity).shown(self.project)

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
