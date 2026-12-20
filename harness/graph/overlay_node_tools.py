"""OverlayNodeTools: the node tools of every overlay that writes its node types from templates, served by the cdd server
as every annotated toolset's are. Each node type of such an overlay's schema that is not generated is one toolset, named
by the type in kebab case (``cdd-practice-overlay``), with the verbs SchemaNodeTools makes from the schema and
PatternNode runs (``TemplatedOverlay.builds``), so a chat or ``graph.batch`` calls ``cdd-overlay.new_cdd_practice_overlay`` as it calls
``epic.new_story``. No Python is written for a node type: its schema entry and its template make its tools."""

from __future__ import annotations

import inspect
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool
from harness.annotations.name import Name
from harness.graph.pattern_node import PatternNode, is_built
from harness.graph.patterned_files import PatternedFiles, pascal
from harness.graph.schema_node_tools import NodeTool, SchemaNodeTools
from harness.guidance.schema import Schema
from harness.mcp.mcp_annotations import mcp

_PATTERNS = Path(__file__).resolve().parents[2] / "cdd_guidance" / "patterns"
_KEYWORD = inspect.Parameter.KEYWORD_ONLY
_EMPTY = {str: "", bool: False, float: 0.0, int: 0}


@dataclass(frozen=True)
class TemplatedOverlay:
    """One overlay whose node types are written from templates: its schema on one practice and the templates beside
    it, found by convention as ``templates/<practice>/<nodeType>.<ext>`` of its folder."""

    folder: Path
    practice: str

    @property
    def schema(self) -> Schema:
        return _schema(self.folder / "practices" / self.practice / "model" / "schema.yaml")

    @property
    def files(self) -> PatternedFiles:
        return PatternedFiles(self.folder / "templates")

    def nodes_on(self, project: Path) -> PatternNode:
        return PatternNode(project, self.schema, self.files, self.practice)

    def builds(self, tool: NodeTool) -> bool:
        """Whether PatternNode runs tool's verb on this overlay's node types."""
        return is_built(tool, SchemaNodeTools(self.schema), self.files.template(self.practice, tool.node_type))

    @classmethod
    def found(cls) -> list[TemplatedOverlay]:
        """Each overlay of the checkout whose templates folder holds a template named after a node type of its schema
        on that practice."""
        found = []
        for schema in sorted(_PATTERNS.glob("*/practices/*/model/schema.yaml")):
            folder, practice = schema.parents[3], schema.parents[1].name
            templates = folder / "templates" / practice
            if templates.is_dir() and any(any(templates.glob(f"{key}.*")) for key in _schema(schema).types):
                found.append(cls(folder, practice))
        return found


@cache
def _schema(path: Path) -> Schema:
    return Schema.load(path)


class NodeToolOperation:
    """The operation one node tool is published as: its arguments read from the tool, the project from the call."""

    def __init__(self, overlay: TemplatedOverlay, tool: NodeTool) -> None:
        self.overlay = overlay
        self.tool = tool

    def made(self) -> Any:
        overlay, tool = self.overlay, self.tool

        def operation(self: Any, project: Path, **arguments: Any) -> dict:
            nodes = overlay.nodes_on(Path(project))
            if tool.verb == "new":
                return nodes.new(tool, arguments["name"])
            node = arguments.pop("node")
            if tool.verb == "show":
                return nodes.show(tool, node)
            if tool.verb.startswith("edit_in_"):
                return nodes.edit_in(tool, node, arguments["item"], arguments.get("key", ""), arguments.get("position", 0))
            if tool.verb.startswith("edit_"):
                return nodes.edit(tool, node, arguments[tool.target])
            if tool.verb == "rename":
                return nodes.rename(tool, node, arguments["name"])
            if tool.verb == "remove":
                return nodes.remove(tool, node)
            if tool.verb.startswith("add_to_"):
                return nodes.add_to(tool, node, arguments[tool.target])
            given = {name: value for name, value in arguments.items() if value not in ("", None, [])}
            return nodes.new_child(tool, node, given)

        operation.__name__ = operation.__qualname__ = tool.verb
        operation.__doc__ = self._described()
        parameters = [inspect.Parameter("self", inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        annotations: dict[str, Any] = {"return": dict, "project": Path}
        if tool.verb != "new":
            parameters.append(inspect.Parameter("node", _KEYWORD, annotation=str))
            annotations["node"] = str
        for name, held in tool.arguments:
            required = name in ("name", "item") or (tool.verb.startswith(("edit_", "add_to_")) and not tool.verb.startswith("edit_in_"))
            default = inspect.Parameter.empty if required else (_EMPTY.get(held) if held in _EMPTY else None)
            hint = held if required or held in _EMPTY else held | None
            parameters.append(inspect.Parameter(name, _KEYWORD, default=default, annotation=hint))
            annotations[name] = hint
        parameters.append(inspect.Parameter("project", _KEYWORD, annotation=Path))
        operation.__signature__ = inspect.Signature(parameters, return_annotation=dict)
        operation.__annotations__ = annotations
        return mcp(agent_tool(operation))

    def _described(self) -> str:
        tool, kind = self.tool, Name(self.tool.node_type).kebab.replace("-", " ")
        if tool.verb == "new":
            return f"Make a new {kind} named name in the project, written from its template where its schema's path: puts it, and answer where it is."
        if tool.verb == "show":
            return f"Answer the {kind} at node, its path identity, as the project's files hold it: its type, folder and file, and for one written as a block of its owner's file, its line and its text."
        if tool.verb.startswith("edit_in_"):
            return (f"Write one item of the {tool.target} of the {kind} at node, its path identity, again as item: the one key names (the name "
                    f"before its colon, such as a link's) or the one at position, counted from 1; give one of them. Every other line is left as "
                    f"it is. An item it does not hold, or a {kind} the project does not hold, is refused before any line is written.")
        if tool.verb.startswith("edit_"):
            return (f"Write the {tool.target} of the {kind} at node, its path identity, again as given, under the same heading, every block under it "
                    f"left as it is, and answer it. A {kind} the project does not hold is refused before any line is written.")
        if tool.verb == "rename":
            return (f"Rename the {kind} at node, its path identity, to name: its folder moves, each file named after it moves with it, and every "
                    f"markdown link beside its folder that reached them is pointed where they are now; answer it at its new path identity. "
                    f"A name another {kind} holds, or a {kind} the project does not hold, is refused before anything moves.")
        if tool.verb == "remove":
            return (f"Remove the {kind} at node, its path identity, from the project: the folder it is, with every file under it, or its "
                    f"lines in its owner's file; answer what was removed. A {kind} the project does not hold is refused before anything is removed.")
        if tool.verb.startswith("add_to_"):
            return (f"Add each line of {tool.target}, in order, to the {tool.target} of the {kind} at node, its path identity, after the ones it "
                    f"holds, or where its template puts the first, and answer it. A {kind} the project does not hold is refused before any line is written.")
        child = Name(tool.target).kebab.replace("-", " ")
        return (f"Add a {child} under the {kind} at node, its path identity, written from the {child}'s template with the values given, "
                f"and answer where it is. A {child} it already holds, or a {kind} the project does not hold, is refused before any line is written.")


def _node_type_toolset(overlay: TemplatedOverlay, key: str, tools: list[NodeTool]) -> type:
    namespace = {tool.verb: NodeToolOperation(overlay, tool).made() for tool in tools}
    namespace.update(__module__=__name__, __qualname__=pascal(key), domain_slug=Name(key).kebab,
                     __doc__=f"The node tools of the {key} node type of the {overlay.folder.name} overlay, made from its schema.")
    return agent_toolset(type(pascal(key), (), namespace))


@cache
def _toolset_classes() -> tuple[type, ...]:
    classes = []
    for overlay in TemplatedOverlay.found():
        made = [tool for tool in SchemaNodeTools(overlay.schema).of() if overlay.builds(tool)]
        for key in SchemaNodeTools(overlay.schema).node_types():
            classes.append(_node_type_toolset(overlay, key, [tool for tool in made if tool.node_type == key]))
    return tuple(classes)


@agent_toolset
class OverlayNodeTools:
    """The node tools of every overlay whose node types are written from templates, one toolset for each node type."""

    @mcp
    @agent_tool
    def node_types(self) -> dict[str, list[str]]:
        """Answer each node type that has node tools, with the tools served for it, and the tools its schema gives it
        that are not built yet."""
        answered: dict[str, list[str]] = {}
        for overlay in TemplatedOverlay.found():
            for tool in SchemaNodeTools(overlay.schema).of():
                answered.setdefault(tool.node_type, []).append(tool.name if overlay.builds(tool) else f"{tool.name} (not built)")
        return answered

    def child_toolsets(self) -> Iterator[Any]:
        for toolset_class in _toolset_classes():
            yield toolset_class()
