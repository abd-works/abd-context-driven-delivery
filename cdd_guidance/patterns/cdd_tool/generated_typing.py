"""The TypeScript the installer generates from a domain class annotated ``@language_adapter(language="typescript")``:
the model, its adapter and the routes that run it, its client with the edits, the view state and the view.

The installer writes these at every install into the web package beside the Python package they come from,
``{module}/web/generated/`` (domain-oriented packaging), which git ignores. Each is made from the domain class it is
generated from, named as the generator names it, and identified by the file the installer writes and its name there,
such as ``space/session/web/generated/session.ts:SessionClientGenerated``. Each stands at the Python class's
place, so a refresh of that file takes it away and types it again; it refines no Clean Engineering node."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from harness.annotations.name import Name
from harness.graph.graph import Node
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity
from harness.installation.web_packages import GENERATED_FOLDER, WEB_PACKAGE
from harness.installation.language_adapter import ADAPTER_CONNECTION, SOURCE_FIELD, VIEW_PARTS, BaseComponent

if TYPE_CHECKING:
    from cdd_guidance.patterns.cdd_tool.graph_overlay import ToolTyping

_RELATIONSHIP = "relationship"
_GENERATOR = "clean_engineering:CddInstaller:harness/installation/language_adapter.py:"
# The installer class that writes the templates' base components into each install.
_INSTALLS = "LanguageAdapters"


class GeneratedNames:
    """What the installer calls each generated piece of one domain class and the files it writes them in, as
    ``TypeScriptToolset`` and ``TypeScriptViews`` in harness/installation/language_adapter.py write them."""

    def __init__(self, class_name: str, folder: str) -> None:
        self.model = class_name
        self.slug = Name(class_name).kebab
        self.data = f"{class_name}Data"
        self.adapter = f"{class_name}Adapter"
        self.client = f"{class_name}ClientGenerated"
        self.edits = f"{class_name}Edits"
        self.routes = f"{Name(self.slug).camel}Routes"
        self.view_state = f"use{class_name}"
        self.view = f"{class_name}ViewGenerated"
        generated = PurePosixPath(folder) / WEB_PACKAGE / GENERATED_FOLDER
        self.file = (generated / f"{self.slug}.ts").as_posix()
        self.views_file = (generated / f"{self.slug}-views.tsx").as_posix()


class GeneratedTyping:
    """The generated nodes of each domain class one read types, placed in the schema's hierarchy and linked."""

    def __init__(self, typing: ToolTyping) -> None:
        self._typing = typing

    def domain_class(self, read: Node, typed: Node) -> None:
        """The generated TypeScript of the domain class typed, which refines read."""
        names = GeneratedNames(read.name, self._folder_of(read))
        tools = self._tools_of(typed)
        model = self._generated("CddGeneratedModel", names.file, names.model, read, typed, {"dataType": names.data})
        self._own("generates", typed, model)
        self._link("mirrors", model, typed)
        for field in self._typing.edges_to("dataFields", typed):
            self._link("fields", model, field)
        adapter = self._extending("CddGeneratedAdapter", names.adapter, names, read, typed, model)
        self._link("through", adapter, self._base_component(ADAPTER_CONNECTION))
        routes = self._generated("CddGeneratedRoutes", names.file, names.routes, read, typed, {})
        self._own("runBy", adapter, routes)
        self._link("runs", routes, adapter)
        self._calling("calls", adapter, [tool for _operation, tool in tools])
        client = self._extending("CddGeneratedClient", names.client, names, read, typed, model)
        self._link("postsTo", client, routes)
        generated = [model, adapter, routes, client]
        if typed.get_fact("identity"):
            edits = self._generated("CddGeneratedEdits", names.file, names.edits, read, typed, {})
            self._own("dependsOn", client, edits)
            self._calling("names", edits, [tool for operation, tool in tools if operation.type == "CddAgenticOperation"])
            generated.append(edits)
        self._generator("TypeScriptToolset", generated)
        self._generator("TypeScriptViews", self._views(names, read, typed, client))

    def _views(self, names: GeneratedNames, read: Node, typed: Node, client: Node) -> list[Node]:
        view_state = self._generated("CddGeneratedViewState", names.views_file, names.view_state, read, typed, {})
        self._own("readBy", client, view_state)
        self._link("reads", view_state, client)
        view = self._generated("CddGeneratedView", names.views_file, names.view, read, typed, {})
        self._own("shownBy", client, view)
        self._link("shows", view, client)
        self._link("uses", view, view_state)
        sourced = any(field.get_fact("sourceFile") for field in self._typing.edges_to("dataFields", typed))
        for part in (*VIEW_PARTS, *([SOURCE_FIELD] if sourced else [])):
            self._link("composes", view, self._base_component(part))
        return [view_state, view]

    def _base_component(self, declared: BaseComponent) -> Node:
        """The base component declared, from the installer's own list of what each generated file is written on
        (harness/installation/language_adapter.py): the scan skips the templates folder, so Clean Engineering holds no
        node of it and it refines none. It stands at its template's first line, which no refresh of a read file takes
        away, and the installer that writes it into each install installs it, when the read holds that installer."""
        node_id = f"clean_engineering:CddBaseComponent:{declared.path}:{declared.name}"
        nodes = self._typing.nodes
        component = nodes.node(node_id)
        if component is None:
            made = Node(nodes.practice, NodeIdentity(type="CddBaseComponent", node_id=node_id, name=declared.name), None)
            component = nodes.add(made, node_id, Location(declared.path, 1, 1))
            component.set_fact("path", declared.path)
            component.set_fact("installedAs", declared.installed_as)
        installer = nodes.node(f"{_GENERATOR}{_INSTALLS}")
        if installer is not None:
            self._link("installs", installer, component)
        return component

    def _extending(self, node_type: str, name: str, names: GeneratedNames, read: Node, typed: Node, model: Node) -> Node:
        """The generated class of node_type that takes the generated model as its base class, placed under it."""
        made = self._generated(node_type, names.file, name, read, typed, {})
        self._own("extendedBy", model, made)
        self._link("baseClass", made, model)
        return made

    def _generated(self, node_type: str, file: str, name: str, read: Node, typed: Node, facts: dict) -> Node:
        """The node of node_type the installer writes as name in file, generated from typed."""
        made = self._typing.held(node_type, f"clean_engineering:{node_type}:{file}:{name}", name, read)
        for fact, value in {"path": file, "isGenerated": True, **facts}.items():
            made.set_fact(fact, value)
        self._link("generatedFrom", made, typed)
        return made

    def _calling(self, kind: str, caller: Node, tools: list[Node]) -> None:
        """caller linked by kind to each of tools, and each tool back to caller by calledBy."""
        for tool in tools:
            self._link(kind, caller, tool)
            self._link("calledBy", tool, caller)

    def _generator(self, name: str, generated: list[Node]) -> None:
        """The installer class name linked to each node it writes, when the read holds it."""
        generator = self._typing.nodes.node(f"{_GENERATOR}{name}")
        for each in generated if generator is not None else []:
            self._link("generates", generator, each)

    def _tools_of(self, typed: Node) -> list[tuple[Node, Node]]:
        """Each MCP tool of the domain class typed with the operation it is published from: its shared bases' first,
        then its own, in the order they are written."""
        owners = [base for base in self._typing.edges_to("baseClass", typed) if base.type == "CddSharedBase"]
        operations = [operation for owner in [*owners, typed] for operation in self._typing.edges_to("operations", owner)]
        return [(operation, tool) for operation in operations for tool in self._typing.edges_to("publishes", operation) if tool.type == "CddMcpTool"]

    def _folder_of(self, read: Node) -> str:
        """The folder the installer writes the class's files under: its module's, from the working copy's root."""
        holder = self._typing.graph.edges.belongs_to(read)
        if holder is not None and holder.type == "Package":
            return holder.source_file
        return PurePosixPath(read.source_file).parent.as_posix()

    def _own(self, kind: str, owner: Node, owned: Node) -> None:
        self._typing.link(kind, owner, owned, "direct")

    def _link(self, kind: str, parent: Node, child: Node) -> None:
        self._typing.link(kind, parent, child, _RELATIONSHIP)
