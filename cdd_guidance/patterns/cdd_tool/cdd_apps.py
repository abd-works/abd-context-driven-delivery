"""The CDD apps of a project, each a folder of ``panel/apps``, and the node tool that scaffolds a new one around views
the installer generates, rather than an agent writing it from memory: the app's root, which instantiates one generated
client for each view; its page, which draws each view with that client; its entry and its page file; its server, which
lists the generated routes of each view's domain class; and what it needs to build (its package, its type check, its
Vite config and its ports). Each is written from the CDD tool pattern's templates (``templates/typescript/cddApp*``),
whose text carries the rules the agent filling them in follows.

An app is a root of its own in the pattern's schema (``cddApp``, ``panel/apps/{app}/``), so the tool is published on the
project's apps, ``cdd-apps.new_cdd_app``. Each view is named by its path identity, as the hand-written view tool names
it (``space/session/session/SessionViewGenerated``), and is found in the project's install, so an app around a view the
install does not hold is refused before any file is written."""

from __future__ import annotations

import re
from pathlib import Path

from harness.agent_tools.agent_tools import agent_tool, agent_toolset, tool_subject
from harness.annotations.name import Name
from harness.graph.patterned_files import PatternedFiles
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.patterns.cdd_tool.hand_written_code import CddGeneratedClient, CddGeneratedView

_TEMPLATES = PatternedFiles(Path(__file__).resolve().parent / "templates")
_LANGUAGE = "typescript"
_APPS_FOLDER = Path("panel") / "apps"
# The IDE folders an install writes, in the order one is looked for.
_INSTALL_FOLDERS = (".claude", ".cursor", ".github")
_PORTS_FILE = "ports.json"
_VIEW_SUFFIX = "ViewGenerated"
_CLIENT_SUFFIX = "ClientGenerated"
_IDENTITY = re.compile(r", (\w+): string")
_ROUTES = re.compile(r"export const (\w+Routes): CddRoute\[\]")


class AppFolderHeld(FileExistsError):
    """An app the project already holds at the folder the new one would go, refused before it is written over, since it
    holds code somebody wrote."""

    def __init__(self, folder: str) -> None:
        super().__init__(f"the project already holds the app {folder}; name the new app another way, or build on that one")
        self.folder = folder


class AppPortHeld(ValueError):
    """A port another app of the project already answers on, as its ports file says; two apps on one port cannot both
    start."""

    def __init__(self, port: int, held_by: str) -> None:
        super().__init__(f"port {port} is already the port of {held_by}; choose a port no app of panel/apps lists")
        self.port = port
        self.held_by = held_by


class AppWithoutViews(ValueError):
    """An app asked for with no view to draw, which would be a page with nothing on it."""

    def __init__(self, name: str) -> None:
        super().__init__(f"the app {name!r} names no generated view to draw; name at least one")
        self.name = name


class GeneratedRoutesNotInstalled(LookupError):
    """A generated file that declares a client but no routes for the app's server to list."""

    def __init__(self, file: str) -> None:
        super().__init__(f"the install's {file} declares no generated routes; install again")
        self.file = file


class AppView:
    """One generated view a new app draws, with the generated client it draws and the routes of its domain class: the
    lines each file of the app writes for it."""

    def __init__(self, project: Path, node: str, folder: Path) -> None:
        # The app's folder from the project, which its files import each generated class from by relative path.
        self._folder = folder.as_posix()
        self.view = CddGeneratedView.load(node, project=project)
        self.object = self.view.name.removesuffix(_VIEW_SUFFIX)
        self.client = CddGeneratedClient.load(f"{self.view.adapter_module}/{self.object}{_CLIENT_SUFFIX}", project=project)
        text = self.client.generated_file.read_text(encoding="utf-8")
        self.identities = self._identities_in(text)
        self.routes = self._routes_in(text)

    @property
    def field(self) -> str:
        """The root's property that holds the client: the object's name in camel case, such as sessionStage."""
        return Name(self.object).camel

    @property
    def root_lines(self) -> tuple[str, str, str]:
        """The root's import of the client, its property, and the line that instantiates it."""
        named = f"{self.client.name}.named({', '.join(['api', *self.identities])})" if self.identities else f"new {self.client.name}(api)"
        return (f"import {{ {self.client.name} }} from '{self.client.imported_from(self._folder)}'",
                f"readonly {self.field}: {self.client.name}",
                f"this.{self.field} = {named}")

    @property
    def page_lines(self) -> tuple[str, str]:
        """The page's import of the view, and the pane it draws it in with the root's client."""
        return (f"import {{ {self.view.name} }} from '{self.view.imported_from(self._folder)}'",
                f'<section className="cdd-app-pane"><{self.view.name} client={{app.{self.field}}} /></section>')

    @property
    def server_lines(self) -> tuple[str, str]:
        """The server's import of the routes of the view's domain class, and their place in its list."""
        return f"import {{ {self.routes} }} from '{self.client.imported_from(self._folder)}'", f"...{self.routes},"

    def _identities_in(self, text: str) -> list[str]:
        """The identities the client is named by, after the api, as its static named(...) takes them; none for a client
        made with the api alone."""
        start = text.index(f"export class {self.client.name} ")
        end = text.find("\nexport ", start + 1)
        declared = re.search(r"static named\(api: CddApi((?:, \w+: string)*)\)", text[start:end if end > 0 else None])
        return _IDENTITY.findall(declared.group(1)) if declared else []

    def _routes_in(self, text: str) -> str:
        found = _ROUTES.search(text)
        if not found:
            raise GeneratedRoutesNotInstalled(str(self.client.generated_file))
        return found.group(1)


@agent_toolset
class CddApps:
    """The CDD apps of one project, each a folder of panel/apps with its page and, when it is opened on its own, its
    server."""

    def __init__(self, project: Path) -> None:
        self.project = Path(project)

    @classmethod
    @tool_subject
    def load(cls, *, project: Path) -> CddApps:
        """The apps of project, the folder the tool call names."""
        return cls(Path(project))

    @mcp
    @agent_tool
    def new_cdd_app(self, name: str, views: list[str], port: int) -> dict:
        """Scaffold the app called name in panel/apps, around the generated views named by their path identities (such
        as space/session/session/SessionViewGenerated), answering on port: its root instantiates each view's generated
        client, named by the identities the page's address gives (?session=...); its page draws each view with that
        client in a pane of its own; its server lists the generated routes of each view's domain class and serves the
        page; and its package, type check, Vite config and ports file let it build. Each file is written from the CDD
        tool pattern's templates, with the pattern's rules in its text. Install its packages, then start it with npm
        start. A view the install does not hold, an app already there, or a port another app answers on is refused
        before anything is written."""
        if not views:
            raise AppWithoutViews(name)
        folder = _APPS_FOLDER / Name(name).snake
        drawn = [AppView(self.project, view, folder) for view in views]
        self._refuse_held(folder, port)
        values = self._values(name, drawn, port)
        files = {self._file_of(node_type, values): node_type for node_type in _APP_FILES}
        for file, node_type in files.items():
            _TEMPLATES.write(self.project / folder / file, _TEMPLATES.filled(_TEMPLATES.template(_LANGUAGE, node_type), values))
        return {"type": "cddApp", "node": folder.as_posix(), "folder": folder.as_posix(), "files": list(files), "views": views, "port": port}

    @property
    def _install_folder(self) -> str:
        """The project's IDE folder whose install keeps what every package shares, which the app reaches by @cdd/."""
        return next((name for name in _INSTALL_FOLDERS if (self.project / name / "language-adapters").is_dir()), _INSTALL_FOLDERS[0])

    def _refuse_held(self, folder: Path, port: int) -> None:
        if (self.project / folder).exists():
            raise AppFolderHeld(folder.as_posix())
        for ports in sorted((self.project / _APPS_FOLDER).glob(f"*/{_PORTS_FILE}")):
            if any(port in listed for listed in JsonFile(ports).read().values()):
                raise AppPortHeld(port, ports.parent.relative_to(self.project).as_posix())

    def _values(self, name: str, drawn: list[AppView], port: int) -> dict:
        camel = Name(name).camel
        root = camel[:1].upper() + camel[1:]
        identities = list(dict.fromkeys(identity for view in drawn for identity in view.identities))
        return {
            "title": " ".join(word.capitalize() for word in Name(name).words), "slug": Name(name).kebab, "port": port,
            "root": root, "rootFile": Name(name).kebab, "page": f"{root}Page", "pageFile": f"{Name(name).kebab}-page",
            "install": self._install_folder,
            "parameters": ", ".join(["api: CddApi", *(f"{identity}: string" for identity in identities)]),
            "arguments": ", ".join(["api", *(f"address.get('{identity}') ?? ''" for identity in identities)]),
            **self._lines(drawn),
        }

    def _lines(self, drawn: list[AppView]) -> dict:
        roots, pages, servers = ([view.root_lines for view in drawn], [view.page_lines for view in drawn],
                                 [view.server_lines for view in drawn])
        return {
            "imports": [line for line, _, _ in roots], "fields": [field for _, field, _ in roots], "made": [made for _, _, made in roots],
            "pageImports": [line for line, _ in pages], "panes": [pane for _, pane in pages],
            "routeImports": list(dict.fromkeys(line for line, _ in servers)), "routes": list(dict.fromkeys(route for _, route in servers)),
        }

    def _file_of(self, node_type: str, values: dict) -> str:
        return {"cddAppRoot": f"{values['rootFile']}.ts", "cddAppPage": f"{values['pageFile']}.tsx"}.get(node_type, _APP_FILES[node_type])


# Each file of a new app, by the template it is written from, and its name in the app's folder; the root and the page
# are named after the app.
_APP_FILES = {
    "cddAppRoot": "",
    "cddAppPage": "",
    "cddAppMain": "main.tsx",
    "cddAppIndex": "index.html",
    "cddAppServer": "server.ts",
    "cddAppPackage": "package.json",
    "cddAppTsconfig": "tsconfig.json",
    "cddAppVite": "vite.config.ts",
    "cddAppPorts": _PORTS_FILE,
}
