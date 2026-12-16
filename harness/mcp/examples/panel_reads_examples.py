"""The examples the specs of the reads the Graph app's page sends again share: the page's list of them (READ_ROUTES in
page-api.ts), and the tools its server serves the page, read from the routes array its server registers.

Specs: harness/mcp/mcp_host_calls_spec.py (the page's own files, and small sources that show each way the reader refuses)
and harness/mcp/mcp_host_calls_heavy_spec.py (held to the marks of every toolset the server enrols).
"""
from __future__ import annotations

import re
from pathlib import Path

# Seed: the Graph app's folder, whose page lists its reads and whose server serves the page.
PANEL_APP = Path(__file__).resolve().parents[3] / "space" / "guidance_panel" / "app"
# The array the page's server registers a route for each element of (``for (const route of routes)`` in server.ts).
SERVED_ARRAY = "routes"
# One part of a route a tool's name is made of: a toolset or an operation, written in kebab case.
_NAME_PART = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
# A list of routes as the servers write one: ``const name = [...]`` or ``export const name: CddRoute[] = [...]``.
_ARRAY = re.compile(r"(?:export )?const (\w+)(?:: [\w\[\]]+)? = \[(.*?)\];?\n", re.S)
# A spread of a list of routes, whole or kept to some of them: ``...name`` or ``...name.filter(...)``.
_SPREAD = re.compile(r"\.\.\.(\w+)(\.filter\(.*?\)(?=\s*(?:,|$)))?", re.S)
# The one filter the reader reads: the routes whose path a list of paths holds.
_KEPT_BY_LIST = re.compile(r"^\.filter\(\(?route\)? => (\w+)\.includes\(route\.path\)\)$")


class RouteNotShapedAsTool(ValueError):
    """A route the page sends or its server keeps does not name a tool, toolset first and operation last."""

    def __init__(self, route: str) -> None:
        super().__init__(f"{route} is not shaped /toolset/.../operation, so it names no tool")
        self.route = route


class ServedRoutesUnreadable(ValueError):
    """The server's sources keep routes in a way this reader cannot read, such as a filter of another shape, so which
    routes it serves is not known."""

    def __init__(self, what: str) -> None:
        super().__init__(f"which routes the page's server serves cannot be read: {what}")


class PanelReads:
    """The reads the Graph app's page sends again when they get no answer (READ_ROUTES in page-api.ts), and the tools its
    server serves the page, each as the tool its route names: a route names its tool's toolset first and its operation
    last, as the same verb runs from page to domain (``/session/:session/graph-trees`` is ``session.graph_trees``). A
    toolset's routes are served only when the server's routes array holds them, spread into it whole or through another
    list of the servers' sources, or kept by a list of paths."""

    def __init__(self, page_api: str, servers: list[str]) -> None:
        listed = re.search(r"const READ_ROUTES = \[(.*?)\];", page_api, re.S)
        self.routes = re.findall(r"'([^']+)'", listed.group(1)) if listed else []
        self._arrays = {name: body for server in servers for name, body in _ARRAY.findall(server)}
        if SERVED_ARRAY not in self._arrays:
            raise ServedRoutesUnreadable(f"no server source holds the array {SERVED_ARRAY}")
        self._served = self._spread_into(SERVED_ARRAY)

    @classmethod
    def of_app(cls) -> PanelReads:
        """The Graph app's own page and server, as they are in this checkout."""
        servers = [(PANEL_APP / "server.ts").read_text(encoding="utf-8"), (PANEL_APP / "server" / "files-routes.ts").read_text(encoding="utf-8")]
        return cls((PANEL_APP / "page-api.ts").read_text(encoding="utf-8"), servers)

    @property
    def tools(self) -> list[str]:
        return [self.tool_of(route) for route in self.routes]

    def tool_of(self, route: str) -> str:
        """The tool route names, ``toolset.operation``; a route not shaped /toolset/.../operation is refused."""
        parts = route.strip("/").split("/")
        if len(parts) < 2 or not _NAME_PART.match(parts[0]) or not _NAME_PART.match(parts[-1]):
            raise RouteNotShapedAsTool(route)
        return f"{parts[0]}.{parts[-1].replace('-', '_')}"

    def served(self, tool: str) -> bool:
        """Whether the page's server serves tool's route: its toolset's routes are in the routes array, and, where only
        some of them are kept (``chatRoutes.filter((route) => CHAT_ROUTES.includes(route.path))``), its route is one."""
        kept = self._served.get(tool.split(".")[0])
        if kept is None:
            return False
        return not kept or tool in kept

    def _spread_into(self, array: str) -> dict[str, set[str]]:
        """Each toolset whose routes array spreads, by its toolset, with the tools a filter keeps of them; none kept
        means every one. A list another array of the sources is spread whole is followed into."""
        served: dict[str, set[str]] = {}
        for name, filtered in self._spreads_of(array):
            if name in self._arrays and not filtered:
                served.update(self._spread_into(name))
                continue
            served[self._toolset_of(name)] = self._kept_by(name, filtered)
        return served

    def _spreads_of(self, array: str) -> list[tuple[str, str]]:
        body = self._arrays[array]
        elements = [element.strip() for element in re.split(r",(?![^(]*\))", body) if element.strip()]
        spreads = [_SPREAD.fullmatch(element) for element in elements]
        unread = [element for element, spread in zip(elements, spreads) if spread is None]
        if unread:
            raise ServedRoutesUnreadable(f"{array} holds {', '.join(unread)}, which is not a spread of a list of routes")
        return [(spread.group(1), spread.group(2) or "") for spread in spreads]

    def _kept_by(self, name: str, filtered: str) -> set[str]:
        """The tools a filter of name's routes keeps; none for a spread that keeps them all. A filter of another shape,
        or one whose list of paths no source holds or holds empty, is refused, since an empty set means every route."""
        if not filtered:
            return set()
        kept = _KEPT_BY_LIST.match(filtered)
        if kept is None:
            raise ServedRoutesUnreadable(f"{name}{filtered} keeps routes by a filter this reader does not read")
        paths = re.fullmatch(r"\s*((?:'[^']*'\s*,?\s*)*)", self._arrays.get(kept.group(1), "\0"))
        if kept.group(1) not in self._arrays or paths is None:
            raise ServedRoutesUnreadable(f"{name}{filtered} keeps the paths of {kept.group(1)}, which no source lists as paths")
        listed = re.findall(r"'([^']+)'", paths.group(1))
        if not listed:
            raise ServedRoutesUnreadable(f"{name}{filtered} keeps the paths of {kept.group(1)}, which lists none")
        return {self.tool_of(path) for path in listed}

    def _toolset_of(self, name: str) -> str:
        """The toolset a list of routes is named for, ``paneLayoutRoutes`` for ``pane-layout``; a name that does not end
        in Routes is refused."""
        if not name.endswith("Routes"):
            raise ServedRoutesUnreadable(f"{name} is spread into the routes but names no toolset's routes")
        return re.sub(r"(?<!^)([A-Z])", r"-\1", name[: -len("Routes")]).lower()
