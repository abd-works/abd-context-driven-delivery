"""The hand-written TypeScript that builds on a CDD tool's generated TypeScript: a class beside the domain class that
sub-types a generated client (``cddHandWrittenClient``), and each app of ``panel/apps/`` (``cddApp``) with its root, the
class that instantiates a generated client, its page, the function that draws a generated view, and its server, the
function that runs the generated routes.

Every join is by identity: a script's import of a generated file (``./generated/session`` from ``space/session/web/``,
or ``../../../space/session/web/generated/session`` from an app) names the file in its package's ``web/generated/``
folder the generated node is written in, and the import's name names the node in that file, so a class or function is
joined to the generated node its file imports, never by its name alone. The app is a root of its own, joined to the
tool's hierarchy by links only."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.graph import Node
from harness.installation.web_packages import GENERATED_FOLDER, WEB_PACKAGE

if TYPE_CHECKING:
    from cdd_guidance.patterns.cdd_tool.graph_overlay import ToolTyping

_APPS = "panel/apps"
# The folder of a web package that holds what the install generates, which a script's imports of a generated file name.
_GENERATED = f"/{WEB_PACKAGE}/{GENERATED_FOLDER}/"
_RELATIONSHIP = "relationship"
_MODULE_CLASS = "_module"
# The generated nodes a hand-written file joins to by its imports.
_IMPORTED = ("CddGeneratedClient", "CddGeneratedRoutes", "CddGeneratedView")
# What a script calls to make a generated client, beside new: SessionClientGenerated.named(api, name).
_MADE_BY = "named"
# What a server calls on a route to answer a request with it: route.run(connection, request).
_ROUTE_RUN = "run"
# The file an app's page is rendered from, as panel/apps/guidance_panel/main.tsx renders GuidancePage.
_ENTRY = "main"
# The extensions a script an import names may be written with.
_SCRIPTS = (".tsx", ".ts", ".jsx", ".js")


class AppTyping:
    """The hand-written nodes of one read: each class and function whose file imports a generated node."""

    def __init__(self, typing: ToolTyping) -> None:
        self._typing = typing

    def read(self) -> None:
        members = self._members_by_file()
        self._pages(members)
        generated = self._generated_by_import()
        if not generated:
            return
        apps: dict[int, Node] = {}
        for relative, references in self._imports_by_file().items():
            imported = [generated[key] for key in references if key in generated]
            if imported:
                app = self._file(relative, imported, members.get(relative, []))
                apps.update({id(app): app} if app is not None else {})
        for app in apps.values():
            served = f"{app.source_file}/server.ts"
            for node in members.get(served, []):
                if node.type == "Operation" and self._is_function(node):
                    self._server(app, node, served)

    def _file(self, relative: str, imported: list[Node], members: list[Node]) -> Node | None:
        """The hand-written nodes of the file at relative, which imports the generated nodes imported; the app it is in,
        none outside every app."""
        app = self._app_of(relative)
        for node in members:
            if node.type == "OoadClass" and app is None:
                self._hand_written_client(node, imported)
            elif node.type == "OoadClass" and node.name != _MODULE_CLASS:
                self._root(app, node, imported)
            elif node.type == "Operation" and app is not None and self._is_function(node):
                self._page(app, node, imported)
        return app

    def _hand_written_client(self, read: Node, imported: list[Node]) -> None:
        """read, a class outside every app, as a hand-written client of each generated client it sub-types."""
        bases = set(read.get_fact("bases") or [])
        for client in (node for node in imported if node.type == "CddGeneratedClient" and node.name in bases):
            typed = self._typing.typed("CddHandWrittenClient", read, {"isGenerated": False, "path": read.source_file})
            self._typing.link("extendedBy", client, typed, "direct")
            self._typing.link("baseClass", typed, client, _RELATIONSHIP)

    def _root(self, app: Node, read: Node, imported: list[Node]) -> None:
        """read as the app's root when it makes one of the generated clients its file imports."""
        made = set(read.get_fact("constructs") or [])
        calls = {call for operation in self._typing.edges_to("owns", read) for call in self._callees(operation)}
        clients = [node for node in imported if node.type == "CddGeneratedClient" and (node.name in made or f"{node.name}.{_MADE_BY}" in calls)]
        if clients:
            root = self._owned(app, "root", "CddAppRoot", read)
            for client in clients:
                self._typing.link("instantiates", root, client, _RELATIONSHIP)

    def _page(self, app: Node, read: Node, imported: list[Node]) -> None:
        """read, a function of the app, as its page when its file imports a generated view, which it draws."""
        views = [node for node in imported if node.type == "CddGeneratedView"]
        if views and _ROUTE_RUN not in self._callees(read):
            page = self._owned(app, "page", "CddAppPage", read)
            for view in views:
                self._typing.link("draws", page, view, _RELATIONSHIP)
                self._typing.link("drawnBy", view, page, _RELATIONSHIP)

    def _pages(self, members: dict[str, list[Node]]) -> None:
        """Each app's page: each function component its entry (main.tsx) imports from the app's own folder, which it
        renders; then, of an app with no entry, such as the Knowledge Graph drawn as a pane of the guidance panel, each
        function component a page of another app imports from it. Each is joined through the import, by the file it
        names and the function that file declares, never by its name alone."""
        imports = self._all_imports_by_file()
        pages: list[Node] = []
        for relative, references in imports.items():
            app = self._app_of(relative) if PurePosixPath(relative).stem == _ENTRY else None
            if app is not None:
                pages.extend(self._page_of(app, function) for function in self._functions_imported(references, members) if self._app_of(function.source_file) is app)
        entered = {id(self._app_of(relative)) for relative in imports if PurePosixPath(relative).stem == _ENTRY}
        for page in pages:
            for function in self._functions_imported(imports.get(page.source_file, []), members):
                app = self._app_of(function.source_file)
                if app is not None and id(app) not in entered:
                    self._page_of(app, function)

    def _page_of(self, app: Node, read: Node) -> Node:
        """read, a function component, as a page of app; the Clean Engineering node it refines, for the pages it
        imports in turn."""
        self._owned(app, "page", "CddAppPage", read)
        return read

    def _functions_imported(self, references: list, members: dict[str, list[Node]]) -> list[Node]:
        """The function each of references imports: the one of its name the file the import names declares."""
        found = []
        for reference in references:
            for extension in _SCRIPTS:
                declared = [node for node in members.get(f"{reference.source}{extension}", []) if node.type == "Operation" and node.name == reference.name and self._is_function(node)]
                if declared:
                    found.extend(declared)
                    break
        return found

    def _all_imports_by_file(self) -> dict[str, list]:
        """Each script's imports, by the script's path from the working copy's root, each naming the file it imports
        from as a path from that root when it is one of the working copy's."""
        found: dict[str, list] = {}
        for folder in (*self._typing.nodes.nodes("Package"), *self._typing.nodes.nodes("Module")):
            kept = folder.get_fact("imported_classes_by_file") if folder.has_fact("imported_classes_by_file") else {}
            for relative, references in kept.items():
                found.setdefault(relative, []).extend(references)
        return found

    def _server(self, app: Node, read: Node, relative: str) -> None:
        """read as the app's server when it is a function of the app's server.ts that runs a route; it serves the
        generated routes every file of the app's server imports."""
        if relative != f"{app.source_file}/server.ts" or _ROUTE_RUN not in self._callees(read):
            return
        server = self._owned(app, "server", "CddAppServer", read)
        for routes in self._routes_served(app):
            self._typing.link("serves", server, routes, _RELATIONSHIP)
            self._typing.link("servedBy", routes, server, _RELATIONSHIP)

    def _routes_served(self, app: Node) -> list[Node]:
        generated = self._generated_by_import()
        served = PurePosixPath(app.source_file) / "server"
        files = self._imports_by_file()
        return [generated[key] for relative, keys in files.items() if relative == f"{app.source_file}/server.ts"
                or PurePosixPath(relative).parent == served for key in keys if key in generated and generated[key].type == "CddGeneratedRoutes"]

    def _owned(self, app: Node, kind: str, node_type: str, read: Node) -> Node:
        typed = self._typing.typed(node_type, read, {})
        self._typing.link(kind, app, typed, "direct")
        self._typing.link("belongsTo", typed, app, _RELATIONSHIP)
        return typed

    def _app_of(self, relative: str) -> Node | None:
        """The app whose folder of panel/apps/ holds the file at relative, typed on its package; none outside every app."""
        parts = PurePosixPath(relative).parts
        if len(parts) < 4 or "/".join(parts[:2]) != _APPS:
            return None
        folder = "/".join(parts[:3])
        package = self._typing.nodes.node(f"clean_engineering:Package:{folder}")
        return self._typing.root("CddApp", package, {}, name=folder.replace("/", ".")) if package is not None else None

    def _is_function(self, read: Node) -> bool:
        """Whether read is a function of its file, not an operation of a class in it."""
        holder = self._typing.graph.edges.belongs_to(read)
        return holder is not None and holder.name == _MODULE_CLASS

    def _callees(self, read: Node) -> set[str]:
        """What the operation read calls, as Clean Engineering wrote each call: run, or SessionClientGenerated.named."""
        return set(read.get_fact("callees") or [])

    def _generated_by_import(self) -> dict[tuple[str, str], Node]:
        """Each generated node a script may import, by its file from the project without the file's extension, and its
        name."""
        found = {}
        for node_type in _IMPORTED:
            for node in self._typing.nodes.nodes(node_type):
                file, _, name = node.node_id.split(":", 2)[2].rpartition(":")
                found[(PurePosixPath(file).with_suffix('').as_posix(), name)] = node
        return found

    def _imports_by_file(self) -> dict[str, list[tuple[str, str]]]:
        """Each script's imports of a generated file, each by that file from the project as Clean Engineering resolved it,
        by the script's path from the working copy's root."""
        found: dict[str, list[tuple[str, str]]] = {}
        for folder in (*self._typing.nodes.nodes("Package"), *self._typing.nodes.nodes("Module")):
            kept = folder.get_fact("imported_classes_by_file") if folder.has_fact("imported_classes_by_file") else {}
            for relative, references in kept.items():
                adapters = [(source, name) for source, name in references if _GENERATED in f"/{source}"]
                if adapters:
                    found.setdefault(relative, []).extend(adapters)
        return found

    def _members_by_file(self) -> dict[str, list[Node]]:
        found: dict[str, list[Node]] = {}
        for node_type in ("OoadClass", "Operation"):
            for node in self._typing.nodes.nodes(node_type):
                if node.file_language in ("typescript", "javascript"):
                    found.setdefault(node.source_file, []).append(node)
        return found
