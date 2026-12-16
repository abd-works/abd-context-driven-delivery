"""The node tools of one practice, and its model files: the tools that change its model one node at a time, and the files
those tools write, which nobody edits by hand."""
from __future__ import annotations

from functools import cached_property
from typing import TYPE_CHECKING

from harness.agent_tools.agent_tools import AgentToolSet, AgentToolSetAnnotation, ToolsetMembers
from harness.annotations.name import Name
from harness.guidance.written_blocks import WrittenBlocks

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.schema import Schema

# The format a node tool writes a model file in: the story map and each scenarios file are markdown, while a drawing
# or a story test's code is written by a render or by hand.
MODEL_FILE_FORMAT = "markdown"
# How a node tool that adds a node under its own is named: ``new_`` and the type it adds, such as ``new_scenario``.
_ADDS = "new_"


def published_tool(node_class: type, tool: str) -> str:
    """The name MCP publishes tool of node_class under, ``{toolset}.{tool}``, as ``AgentToolSet.published_name`` names
    it: the toolset is node_class when it is annotated one, else the nearest class it extends that is, as
    ``JsonTransition`` is called by the tools of ``Transition``."""
    toolset = next((each for each in node_class.__mro__ if AgentToolSetAnnotation.flag in vars(each)), node_class)
    return f"{Name(getattr(toolset, 'domain_slug', None) or toolset.__name__).kebab}.{tool}"


def edited_types(node_class: type) -> tuple[str, ...]:
    """The schema keys of the types node_class's tools edit as its own: those it names (``schema_types``), such as
    ``class`` for ``OoadClass``, else its own name and each of its base classes', camel cased, such as ``story`` and
    ``storyNode`` for ``Story``."""
    named = getattr(node_class, "schema_types", None)
    if named is not None:
        return tuple(named)
    names = [getattr(node_class, "domain_slug", None) or "", *(base.__name__ for base in node_class.__mro__)]
    return tuple(dict.fromkeys(Name(name).camel for name in names if name))


class PracticeNodeTools:
    """The ``@agent_tool`` operations of the ``@agent_toolset`` node classes whose ``practice_class`` is one practice, as
    ``StoryNode.practice_class = Stories`` ties the Stories node toolsets to Stories. They are read from the annotations,
    so the tools a fidelity names and a refusal lists cannot drift from the code. Each node class belongs to the fidelity
    the practice's schema says creates its type, the type named as the class is, or as its nearest base class is."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice

    @property
    def schema(self) -> Schema:
        """The practice's schema, which says how its node classes' types are written."""
        return self._practice.schema

    @cached_property
    def written_blocks(self) -> WrittenBlocks:
        """How the practice's files write each relationship as links, as the ``written:`` blocks of its schema and of
        the patterns shipped beside it say (*WrittenBlocks*)."""
        return WrittenBlocks.of_practice(self._practice)

    def of_fidelity(self, fidelity: str) -> list[str]:
        """The published name of each node tool that changes a node type fidelity creates, such as ``epic.new_story``
        for the story map, each once, in the order the classes and their tools are declared; none for a practice whose
        model has no node toolsets."""
        tools = (published for node_class in self._toolsets() for name, published in self._published(node_class) if self._tool_fidelity(node_class, name) == fidelity)
        return list(dict.fromkeys(tools))

    def every(self) -> list[str]:
        """The published name of every node tool of the practice, each once, in the order the classes and their tools
        are declared: what an implementation fidelity's code holds, since its code declares every node type the
        fidelities before it designed, such as ``ooad-class.new_member`` for Clean Engineering's code; none for a
        practice whose model has no node toolsets."""
        return list(dict.fromkeys(published for node_class in self._toolsets() for _, published in self._published(node_class)))

    def _tool_fidelity(self, node_class: type, tool: str) -> str:
        """The fidelity a tool changes the model of: for a tool that adds a node of a type the schema names, such as
        ``story.new_scenario``, the fidelity creating that type; for any other, the fidelity creating its class's type."""
        added = tool.removeprefix(_ADDS)
        kind = self._practice.schema.types.get(Name(added).camel) if tool.startswith(_ADDS) else None
        if kind is not None and kind.fidelity:
            return kind.fidelity
        return self._fidelity_of(node_class)

    def _toolsets(self) -> list[type]:
        """Every class annotated ``@agent_toolset`` that names this practice's class as its ``practice_class``."""
        found: list[type] = []
        waiting = list(AgentToolSet.__subclasses__())
        while waiting:
            toolset_class = waiting.pop(0)
            waiting.extend(toolset_class.__subclasses__())
            if AgentToolSetAnnotation.flag in vars(toolset_class) and self._belongs(toolset_class):
                found.append(toolset_class)
        return found

    def _belongs(self, toolset_class: type) -> bool:
        practice_class = getattr(toolset_class, "practice_class", None)
        return isinstance(practice_class, type) and isinstance(self._practice, practice_class)

    def _fidelity_of(self, node_class: type) -> str:
        """The fidelity that creates node_class's type: the first of the schema types it edits (``edited_types``) that
        names one; empty when the schema names none of them."""
        types = self._practice.schema.types
        for key in self.edited_types(node_class):
            kind = types.get(key)
            if kind is not None and kind.fidelity:
                return kind.fidelity
        return ""

    def edited_types(self, node_class: type) -> tuple[str, ...]:
        """The schema keys of the types node_class's tools edit as its own (``edited_types``)."""
        return edited_types(node_class)

    def toolset_classes(self) -> list[type]:
        """Every node class of the practice annotated ``@agent_toolset``, in the order they are declared."""
        return self._toolsets()

    def tools_of(self, node_class: type) -> list[str]:
        """The name of each of node_class's tools, such as ``rename``, in the order they are declared."""
        return [name for name, _ in self._published(node_class)]

    def _published(self, node_class: type) -> list[tuple[str, str]]:
        """Each of node_class's tools, by its name and the name MCP publishes it under (``published_tool``)."""
        members = ToolsetMembers.of(node_class)
        return [(name, published_tool(node_class, name)) for name, _ in members.annotated if name in members.tool_names]


class NodeToolsSection:
    """The Node tools section of a guidance's instructions: the node tools it names, and what to do with them. Guidance
    followed while code is written, such as an implementation fidelity or an overlay laid over the practices, says to
    change what the code declares through the tools first, writing by hand only what no tool writes and reporting a tool
    that fails or is missing; a model fidelity says its model changes through them."""

    def __init__(self, tools: list[str], declared: str = "") -> None:
        self._tools = tools
        # What the guidance has someone write in code, as the tools change it, such as ``what this fidelity's code
        # declares``; empty for a model fidelity.
        self._declared = declared

    @property
    def markdown(self) -> str:
        """The section, headed ``#### Node tools``; empty when it names no tool."""
        if not self._tools:
            return ""
        listed = "\n".join(f"- `{tool}`" for tool in self._tools)
        return (
            "#### Node tools\n\n"
            f"{self._opening}\n\n"
            f"{listed}\n\n"
            "To make more than one edit, send them together in one call of `graph.batch`, in the order they are to be "
            'made: `edits` is a list of `{"tool": "<one of the tools above>", "arguments": {...}}`, each taking the '
            "arguments its tool takes. Each file is written once, after the last edit, so fifty edits take about as long "
            "as a few. A failed edit stops the batch there and keeps the edits before it: read its failure, fix that "
            "edit, and send the edits from it on again."
        )

    @property
    def _opening(self) -> str:
        if not self._declared:
            return (
                "Change this fidelity's model through these MCP tools, one node at a time: each edit changes the node in "
                "the knowledge graph and only its own lines in its file, and in every other active format."
            )
        return (
            f"Change {self._declared} through these MCP tools first, one node at a time: adding, renaming, "
            "moving and removing what the knowledge graph holds of the code, such as a class, a member, a scenario or a "
            "describe. Each edit changes the node in the graph and its own lines in the code, and in every other active "
            "format, so the model and the drawings stay current. Write by hand only what no tool writes, such as a body; "
            "when a tool fails, refuses or is missing, report it as `mcp-fail-loud` says."
        )


class HandEditRefusal:
    """Whether an agent may edit one file by hand: a model file a fidelity of the practice declares in markdown and its
    node tools write is refused, naming the file, the practice, and those tools; any other file is allowed."""

    def __init__(self, practice: PracticeGuidance, path: str) -> None:
        self._practice = practice
        self._path = path.replace("\\", "/")

    @property
    def reason(self) -> str:
        """Why the edit is refused, with the tools to use instead; empty when the edit is allowed."""
        fidelity = self._fidelity_writing()
        if fidelity is None:
            return ""
        tools = ", ".join(self._practice.node_tools.of_fidelity(fidelity.name))
        return (
            f"{self._path} is the {type(self._practice).__name__} practice's model ({fidelity.name}), changed only through "
            f"its node tools, so that each edit changes the node in the knowledge graph and only its own lines in the file. "
            f"Use: {tools}."
        )

    def _fidelity_writing(self) -> FidelityGuidance | None:
        """The fidelity whose node tools write the file: one that declares it in markdown and has node tools."""
        for fidelity in self._practice.fidelities:
            if fidelity.declared.includes(self._path, MODEL_FILE_FORMAT) and self._practice.node_tools.of_fidelity(fidelity.name):
                return fidelity
        return None
