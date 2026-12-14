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
        """The fidelity that creates node_class's type: the first of the schema types it edits (``edited_types``) that
        names one; empty when the schema names none of them."""
        types = self._practice.schema.types
        for key in self.edited_types(node_class):
            kind = types.get(key)
            if kind is not None and kind.fidelity:
                return kind.fidelity
        return ""

    def edited_types(self, node_class: type) -> tuple[str, ...]:
        """The schema keys of the types node_class's tools edit as its own: those it names (``schema_types``), such as
        ``class`` for ``OoadClass``, else its own name and each of its base classes', camel cased, such as ``story`` and
        ``storyNode`` for ``Story``."""
        named = getattr(node_class, "schema_types", None)
        if named is not None:
            return tuple(named)
        names = [getattr(node_class, "domain_slug", None) or "", *(base.__name__ for base in node_class.__mro__)]
        return tuple(dict.fromkeys(Name(name).camel for name in names if name))

    def toolset_classes(self) -> list[type]:
        """Every node class of the practice annotated ``@agent_toolset``, in the order they are declared."""
        return self._toolsets()

    def tools_of(self, node_class: type) -> list[str]:
        """The name of each of node_class's tools, such as ``rename``, in the order they are declared."""
        return [name for name, _ in self._published(node_class)]

    def _published(self, node_class: type) -> list[tuple[str, str]]:
        """Each of node_class's tools, by its name and the name MCP publishes it under, ``{toolset}.{tool}``, as
        ``AgentToolSet.published_name`` names it."""
        toolset = Name(getattr(node_class, "domain_slug", None) or node_class.__name__).kebab
        members = ToolsetMembers.of(node_class)
        return [(name, f"{toolset}.{name}") for name, _ in members.annotated if name in members.tool_names]


# A node's identity is its path, kept through every rename, so no tool edits it.
_IDENTITY_FACTS = frozenset({"identity", "id"})
# The fields of a schema type that describe the type itself rather than hold a fact of its nodes.
_TYPE_FIELDS = frozenset({"is", "fidelity", "path", "named_by"})
# The tool that edits each of these facts on any kind of node that has the tool.
_CONVENTIONAL_TOOLS = {
    "name": "rename", "description": "edit_description", "description_text": "edit_description",
    "sequential_order": "move_before", "belongsTo": "move_under",
}
# The back-edge to a node's parent, which a node moved under another changes, never one a ``new_`` tool adds.
_PARENT = "belongsTo"
# How a tool that sets one fact is named: ``set_bases``, ``edit_keyword``, ``change_actor``.
_SETTING_VERBS = ("set_", "edit_", "change_")
# The tool that edits any fact of a kind's ``editable_fields``.
_EDIT_FIELD = "edit_field"
# The tools that add, take out and change any link of a kind's ``editable_links``.
_LINK_TOOLS = frozenset({"link", "unlink", "relink"})


class NodeToolCoverage:
    """Which facts and relations of a practice's schema no node tool changes: the rule ``node-tools-cover-the-schema``
    of the CDD architecture pattern, checked by code. Each type the schema names is edited by the node classes whose
    ``edited_types`` hold it as their own, or whose ``part_types`` hold it as a part they edit through named tools,
    as ``OoadClass`` edits an operation through ``rename_member``. A fact of a type is covered on a class when:

    - the class marks it among the facts no tool edits (``facts_not_edited``), with why: derived from the source, such
      as a story's ``invokes``, or not held by that kind, such as the story map's ``belongsTo``;
    - the class names the tool that edits it (``fact_tools``), one of its own (``change_kind``) or another toolset's
      published one (``screen.link``);
    - or the class has the tool the convention gives it: ``rename`` for a name, ``edit_description`` for a description,
      ``move_before`` for an order, ``move_under`` for a parent, ``edit_field`` for one of its ``editable_fields``,
      ``link``, ``unlink`` and ``relink`` together for a relation of its ``editable_links`` and the fact that holds it,
      ``set_``, ``edit_`` or ``change_`` and the fact's name, or ``new_`` and a type the relation leads to.

    Both marks are keyed by the fact, or by ``type.fact`` for a type the class edits beside its own. A node's identity
    is its path, kept through every rename, and needs no tool."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice
        self._tools = practice.node_tools

    def missing(self) -> list[str]:
        """Each fact or relation no node tool changes, in schema order, as ``type.fact on Class, Class`` naming the
        classes it is missing on, or ``type.fact (no node toolset)`` for a type no class edits; none when every fact
        has a tool or a mark."""
        found: list[str] = []
        for key, kind in self._practice.schema.types.items():
            classes = [node_class for node_class in self._tools.toolset_classes() if self._edits(node_class, key)]
            for fact in self._facts_of(kind):
                found.extend(self._missing_on(key, fact, classes))
        return found

    def formats_of(self, key: str) -> list[str]:
        """The formats that hold a node of the type key: those the fidelity creating it declares in its outputs, and
        each fidelity after it, which builds it out. A format is asked to write only the nodes it holds: Stories' drawing
        holds the story map and the thin slice, so it holds a story but no scenario, step or example."""
        types = self._practice.schema.types
        kind = types.get(key)
        while kind is not None and not kind.fidelity and kind.supertype in types:
            kind = types[kind.supertype]
        names = [fidelity.name for fidelity in self._practice.fidelities]
        if kind is None or kind.fidelity not in names:
            return []
        held = (self._formats_declared(fidelity) for fidelity in self._practice.fidelities if fidelity.name in names[names.index(kind.fidelity):])
        return list(dict.fromkeys(format for formats in held for format in formats))

    def _formats_declared(self, fidelity) -> list[str]:
        """Each format fidelity declares an output in: the output's own name when it names a format, else the format of
        each file it declares, as the story map's ``thin_slice`` is markdown, a drawing and a whiteboard."""
        offered = {str(format) for format in fidelity.formats}
        found: list[str] = []
        for label in fidelity.outputs:
            found.extend([label] if label in offered else [str(format) for format in fidelity.declared.formats_written_in(label)])
        return found

    def _missing_on(self, key: str, fact: str, classes: list[type]) -> list[str]:
        if not classes:
            return [f"{key}.{fact} (no node toolset)"]
        lacking = [node_class.__name__ for node_class in classes if not self._covers(node_class, key, fact)]
        return [f"{key}.{fact} on {', '.join(lacking)}"] if lacking else []

    def _facts_of(self, kind) -> list[str]:
        """The facts and relations of kind a node of it holds: every field but those describing the type and the
        identity."""
        fields = (name for name, _ in kind.fields if name not in _TYPE_FIELDS and name not in _IDENTITY_FACTS)
        return list(dict.fromkeys(fields))

    def _edits(self, node_class: type, key: str) -> bool:
        return key in self._tools.edited_types(node_class) or key in getattr(node_class, "part_types", ())

    def _covers(self, node_class: type, key: str, fact: str) -> bool:
        marks = (f"{key}.{fact}", fact) if key in self._tools.edited_types(node_class) else (f"{key}.{fact}",)
        not_edited = getattr(node_class, "facts_not_edited", {})
        named = getattr(node_class, "fact_tools", {})
        if any(mark in not_edited for mark in marks):
            return True
        tools = set(self._tools.tools_of(node_class))
        if any(mark in named for mark in marks):
            return self._exists(named[next(mark for mark in marks if mark in named)], tools)
        return len(marks) == 2 and self._conventional(node_class, key, fact, tools)

    def _exists(self, tool: str, tools: set[str]) -> bool:
        """Whether tool is one of tools, or another toolset's published tool of the practice (``screen.link``)."""
        return tool in tools or "." in tool

    def _conventional(self, node_class: type, key: str, fact: str, tools: set[str]) -> bool:
        if _CONVENTIONAL_TOOLS.get(fact) in tools:
            return True
        if fact in getattr(node_class, "editable_fields", ()) and _EDIT_FIELD in tools:
            return True
        linked = getattr(node_class, "editable_links", {}).values()
        if any(fact in (links.relation, links.fact) for links in linked) and _LINK_TOOLS <= tools:
            return True
        names = {Name(fact).snake, Name(fact).snake.removesuffix("s")}
        if any(f"{verb}{name}" in tools for verb in _SETTING_VERBS for name in names):
            return True
        kind = self._practice.schema.types[key]
        led_to = next((relationship.targets for relationship in kind.relationships if relationship.name == fact and fact != _PARENT), ())
        return any(f"new_{Name(target).snake}" in tools for target in led_to)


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
