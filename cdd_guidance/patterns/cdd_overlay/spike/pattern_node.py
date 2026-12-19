"""Spike (card 7b3f260fdab3): PatternNode as cdd_overlay.md proposes it, for node types no practice reads, which are
written from their templates alone. A node is kept here by its path identity (`demo_tool/clean_engineering/demoView`),
standing in for the knowledge graph the real one would hold it in.

Where a new node goes is read from its type's `path:` in the overlay schema: a folder (ending in /), a file, or, with
no path, the end of the file its owner is written in. Only new_<child> and show are built; the other verbs answer
that the spike did not build them."""

from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.patterns.cdd_overlay.spike.patterned_files import PatternedFiles
from cdd_guidance.patterns.cdd_overlay.spike.schema_node_tools import NodeTool, SchemaNodeTools
from harness.guidance.schema import Schema

_OVERLAY = Path(__file__).resolve().parents[1]
_PATTERNS_PREFIX = "cdd_guidance/patterns/"
_UNRESOLVED = re.compile(r"\{(\w+)\}")
# GAP: a folder node type that has a file of its own (a practice overlay's model/schema.yaml) has no node type for the
# file and no field saying where its template is written; the spike names it here.
_FOLDER_FILE = {"cddPracticeOverlay": "model/schema.yaml"}
# GAP: a path placeholder no field fills (a rule's {file}) is filled with this.
_DEFAULT_PLACE = "rules"


class RefusedBySchema(Exception):
    """A call the overlay schema does not allow, refused before anything is written."""


class NotBuiltInSpike(Exception):
    """A verb the spike did not build."""


class PatternNode:
    """The node verbs of every node type of one overlay schema."""

    def __init__(self, root: Path, schema: Schema, files: PatternedFiles, practice: str) -> None:
        self.root = Path(root)
        self.schema = schema
        self.files = files
        self.practice = practice
        self.tools = {tool.name: tool for tool in SchemaNodeTools(schema).of()}
        self.nodes: dict[str, dict] = {}
        self.not_filled: list[str] = []

    @classmethod
    def for_cdd_overlay(cls, root: Path) -> PatternNode:
        schema = Schema.load(_OVERLAY / "practices" / "clean_engineering" / "model" / "schema.yaml")
        return cls(root, schema, PatternedFiles(Path(__file__).parent / "templates"), "clean_engineering")

    def create_root(self, node_type: str, name: str) -> str:
        """GAP: no type owns the root, so no node tool makes it; the spike makes it here."""
        folder = self._place(node_type, {"overlay": name})
        folder.mkdir(parents=True, exist_ok=True)
        self.nodes[name] = {"type": node_type, "values": {"name": name}, "file": None, "folder": folder}
        return name

    def call(self, tool_name: str, node: str, **arguments) -> str:
        tool = self.tools.get(tool_name)
        if tool is None:
            raise RefusedBySchema(f"{tool_name}: the schema gives no such tool")
        if self.nodes[node]["type"] != tool.node_type:
            raise RefusedBySchema(f"{tool_name}: {node} is a {self.nodes[node]['type']}")
        if tool.verb == "show":
            return self.nodes[node]
        if tool.verb.startswith("new_"):
            return self._new_child(tool, node, arguments)
        raise NotBuiltInSpike(tool_name)

    def _new_child(self, tool: NodeTool, node: str, arguments: dict) -> str:
        child = self.schema.types[tool.target]
        allowed = {name for name, _ in child.fields}
        refused = sorted(set(arguments) - allowed)
        if refused:
            raise RefusedBySchema(f"{tool.name}: {tool.target} declares no {', '.join(refused)}")
        values = {**self._context(node), **arguments}
        identity = f"{node}/{arguments.get('name') or arguments.get('practice') or tool.target}"
        self.nodes[identity] = {"type": tool.target, "values": arguments, **self._written(tool.target, node, values)}
        return identity

    def _context(self, node: str) -> dict:
        """The values of the nodes above it a path is filled from: the overlay's name and the practice overlay's."""
        context: dict = {}
        parts = node.split("/")
        for depth in range(1, len(parts) + 1):
            held = self.nodes["/".join(parts[:depth])]
            key = {"cddOverlay": "overlay", "cddPracticeOverlay": "practice"}.get(held["type"])
            if key:
                context[key] = held["values"].get("practice" if key == "practice" else "name")
        return context

    def _written(self, node_type: str, owner: str, values: dict) -> dict:
        template = self.files.template(self.practice, node_type)
        place = self._place(node_type, values) if self.schema.types[node_type].field("path") else None
        if place is None:
            file = self.nodes[owner]["file"]
            if template is not None and file is not None:
                self.files.write(file, self.files.filled(template, values))
            return {"file": file, "folder": None}
        if self.schema.types[node_type].field("path").rstrip('"').endswith("/"):
            place.mkdir(parents=True, exist_ok=True)
            file = place / _FOLDER_FILE[node_type] if node_type in _FOLDER_FILE else None
            if template is not None and file is not None:
                self.files.write(file, self.files.filled(template, values))
            return {"file": file, "folder": place}
        if template is not None:
            self.files.write(place, self.files.filled(template, values))
        return {"file": place, "folder": None}

    def _place(self, node_type: str, values: dict) -> Path:
        written = self.schema.types[node_type].field("path").strip('"').removeprefix(_PATTERNS_PREFIX)
        for placeholder in _UNRESOLVED.findall(written):
            if not values.get(placeholder):
                self.not_filled.append(f"{node_type}: {{{placeholder}}}")
        filled = _UNRESOLVED.sub(lambda match: str(values.get(match.group(1)) or _DEFAULT_PLACE), written)
        return self.root / filled
