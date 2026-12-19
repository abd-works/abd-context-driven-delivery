"""PatternNode: the verbs of an overlay's node types no practice reads, written from their templates alone. A node is
found by its path identity (``demo_tool/clean_engineering/demoView``) in the files of the project the call works on, so
every call stands alone and a restart loses nothing.

Where a node goes is its type's ``path:`` in the overlay schema: a folder (ending in /), a file, or, with no path, the
end of the file its owner is written in. A folder node's own file is written from its template at the place the value
of its field that ends in the template's extension names, such as a practice overlay's ``schema: model/schema.yaml``.
show, new and new_<child> are built; the schema's other verbs are not yet (``BUILT_VERBS``)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from harness.graph.patterned_files import PatternedFiles
from harness.graph.schema_node_tools import NodeTool, SchemaNodeTools
from harness.guidance.schema import Schema

_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def is_built(tool: NodeTool) -> bool:
    """Whether PatternNode runs tool's verb."""
    return tool.verb in ("show", "new") or tool.verb.startswith("new_")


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
    in, and the placeholder values the nodes from its root down to it give."""

    node_type: str
    identity: str
    folder: Path | None
    file: Path | None
    values: dict = field(default_factory=dict)

    def shown(self, project: Path) -> dict:
        relative = lambda place: place.relative_to(project).as_posix() if place is not None else ""
        return {"type": self.node_type, "node": self.identity, "folder": relative(self.folder), "file": relative(self.file)}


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
        values = {**owner.values, **arguments}
        part = self._identity_part(child, arguments)
        return self._placed_new(child, f"{identity}/{part}", values, owner).shown(self.project)

    def placed(self, node_type: str, identity: str) -> Placed:
        """The node of node_type at identity, as the project's files hold it."""
        parts = identity.split("/")
        chain = next((chain for chain in self.tools.chains_to(node_type) if len(chain) == len(parts)), None)
        if chain is None:
            raise OwnerNotHeld(node_type, identity)
        values: dict = {}
        placed: Placed | None = None
        for depth, (key, part) in enumerate(zip(chain, parts)):
            filled = self.tools.identity_placeholder(key)
            if filled:
                values[filled] = part
            placed = self._at(key, "/".join(parts[: depth + 1]), part, values, placed)
            if not self._holds(placed, part):
                raise OwnerNotHeld(key, placed.identity)
        return placed

    def _at(self, key: str, identity: str, part: str, values: dict, owner: Placed | None) -> Placed:
        path = self.tools.path_of(key)
        if not path:
            return Placed(key, identity, None, owner.file if owner else None, dict(values))
        place = self.project / _PLACEHOLDER.sub(lambda match: str(values.get(match.group(1), "*")), path)
        if path.endswith("/"):
            return Placed(key, identity, place, self._folder_file(key, place), dict(values))
        return Placed(key, identity, None, self._one(place), dict(values))

    def _holds(self, placed: Placed, part: str) -> bool:
        if placed.folder is not None:
            return placed.folder.is_dir()
        if placed.file is None or not placed.file.is_file():
            return False
        if self.tools.path_of(placed.node_type):
            return True
        return self._entry_line(placed.node_type, {"name": part}) in placed.file.read_text(encoding="utf-8").splitlines()

    def _placed_new(self, key: str, identity: str, values: dict, owner: Placed | None) -> Placed:
        path = self.tools.path_of(key)
        template = self.files.template(self.practice, key)
        if not path:
            placed = Placed(key, identity, None, owner.file if owner else None, values)
            if self._holds(placed, identity.rsplit("/", 1)[-1]):
                raise NodeAlreadyHeld(key, identity)
            if template is not None and placed.file is not None:
                self.files.write(placed.file, self.files.filled(template, values))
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
        """What names a new node of key's type under its owner: its name, else the field its path is named by, else
        its type."""
        named = arguments.get("name") or arguments.get(self.tools.identity_placeholder(key))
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
