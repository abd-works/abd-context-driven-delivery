"""The node tools of one practice, and its model files: the tools that change its model one node at a time, and the files
those tools write, which nobody edits by hand."""
from __future__ import annotations

from typing import TYPE_CHECKING

from harness.agent_tools.agent_tools import AgentToolSet, AgentToolSetAnnotation, ToolsetMembers
from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

# The format a node tool writes a model file in: the story map and each scenarios file are markdown, while a drawing
# or a story test's code is written by a render or by hand.
MODEL_FILE_FORMAT = "markdown"
# How a node tool that adds a node under its own is named: ``new_`` and the type it adds, such as ``new_scenario``.
_ADDS = "new_"


class PracticeNodeTools:
    """The ``@agent_tool`` operations of the ``@agent_toolset`` node classes whose ``practice_class`` is one practice, as
    ``StoryNode.practice_class = Stories`` ties the Stories node toolsets to Stories. They are read from the annotations,
    so the tools a fidelity names and a refusal lists cannot drift from the code. Each node class belongs to the fidelity
    the practice's schema says creates its type, the type named as the class is, or as its nearest base class is."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice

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
        """The fidelity that creates node_class's type: the schema's type named as the class, else as its nearest base
        class; empty when the schema names none of them."""
        types = self._practice.schema.types
        for base in node_class.__mro__:
            kind = types.get(Name(base.__name__).camel)
            if kind is not None and kind.fidelity:
                return kind.fidelity
        return ""

    def _published(self, node_class: type) -> list[tuple[str, str]]:
        """Each of node_class's tools, by its name and the name MCP publishes it under, ``{toolset}.{tool}``, as
        ``AgentToolSet.published_name`` names it."""
        toolset = Name(getattr(node_class, "domain_slug", None) or node_class.__name__).kebab
        members = ToolsetMembers.of(node_class)
        return [(name, f"{toolset}.{name}") for name, _ in members.annotated if name in members.tool_names]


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
