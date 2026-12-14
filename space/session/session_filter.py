"""SessionFilter - what a session narrows its checkout's one knowledge graph to (CDR 0007 of harness/graph): three
areas, each the node paths of every practice the work touches, kept in its session.json and edited as the work goes on."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from space.session.session_record import SessionFields

if TYPE_CHECKING:
    from space.session.session import Session

# The three areas, in the person's words (2026-12-14): the primary area of change is the new code, or the packages,
# stories and epics the work changes; the areas impacted use it, so they may change a little and are tested again; the
# areas depended on are what its code uses.
PRIMARY_AREA_OF_CHANGE = "primary_area_of_change"
AREAS_IMPACTED = "areas_impacted"
AREAS_DEPENDED_ON = "areas_depended_on"
AREAS = (PRIMARY_AREA_OF_CHANGE, AREAS_IMPACTED, AREAS_DEPENDED_ON)

# An area as session.json keeps it: each practice's key with the node paths of that practice it holds, in order.
Area = dict[str, list[str]]


class UnknownAreaError(ValueError):
    """An area was named that is none of the three a session filters by."""

    def __init__(self, area: str) -> None:
        super().__init__(f"{area} is no area of a session; the areas are {', '.join(AREAS)}")
        self.area = area


class NotANodePathError(ValueError):
    """A path was put in an area that no node of the practice is at, such as a story's name for its path: an area holds
    each node by its path, so a rename keeps it and a name never matches two nodes by chance."""

    def __init__(self, practice: str, paths: list[str]) -> None:
        super().__init__(
            f"no node of {practice} is at {', '.join(paths)}: put each node in an area by its path, as the explorer's row"
            " ends with it (id:<path>), never by its name"
        )
        self.practice = practice
        self.paths = paths


class MisshapenFilterError(ValueError):
    """The filter session.json holds is not three areas each holding a list of node paths for each practice, so it is
    refused by name, never read as no filter, which would widen the session to the whole repository unseen."""

    def __init__(self, found: object) -> None:
        super().__init__(f"session.json's filter must hold, for each area, a list of node paths for each practice: found {found!r}")
        self.found = found


class GraphNodePaths:
    """The session's knowledge graph asked whether a path is a node's: the one place the filter reads the graph."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def missing(self, practice: str, paths: list[str]) -> list[str]:
        """Each of paths no node of the practice whose key is practice is at; a practice the graph does not hold is
        refused (*UnknownPractice*)."""
        in_graph = self._session.graph.practices.named(practice).reading.in_graph
        return [path for path in paths if not in_graph.nodes_at_path(path)]


class SessionFilter:
    """The three areas one session narrows its checkout's graph to, each holding, for each practice the work touches,
    the paths of its nodes: code packages and modules, epics, sub-epics, stories, scenarios and model nodes alike. The
    areas narrow what the agent sees; the graph itself stays whole, so its rules and links still run on every node. A
    path put in an area must be a node's of the graph now; one taken out need not be, since the node may have been
    renamed or removed since."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._node_paths = GraphNodePaths(session)

    @property
    def areas(self) -> dict[str, Area]:
        """Every area, primary area of change first, each with its node paths by practice; an area nothing was put in
        holds none."""
        kept = self._kept(self._session.record.fields)
        return {area: kept.get(area, {}) for area in AREAS}

    def of(self, area: str) -> Area:
        """The node paths, by practice, area holds."""
        return self.areas[self._known(area)]

    def set(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Make paths the nodes of practice that area holds, in place of those it held, and answer every area."""
        return self._changed(self._known(area), practice, self._checked(practice, paths), lambda held, given: given, "set")

    def add(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Add paths to the nodes of practice that area holds, each once, after those it holds, and answer every area."""
        return self._changed(self._known(area), practice, self._checked(practice, paths), lambda held, given: held + [path for path in given if path not in held], "add")

    def remove(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Take paths out of the nodes of practice that area holds, and answer every area."""
        return self._changed(self._known(area), practice, list(paths), lambda held, given: [path for path in held if path not in given], "remove")

    def _changed(self, area: str, practice: str, paths: list[str], change: Callable[[list[str], list[str]], list[str]], said: str) -> dict[str, Area]:
        def kept(fields: SessionFields) -> None:
            areas = self._kept(fields)
            held = areas.get(area, {})
            now = change(list(dict.fromkeys(held.get(practice, []))), list(dict.fromkeys(paths)))
            areas[area] = {**held, practice: now} if now else {key: value for key, value in held.items() if key != practice}
            fields.filter = {name: by_practice for name, by_practice in areas.items() if by_practice}

        self._session.record.update(kept, f"filter {said} {area} {practice}: {', '.join(paths)}")
        return self.areas

    def _checked(self, practice: str, paths: list[str]) -> list[str]:
        missing = self._node_paths.missing(practice, list(paths))
        if missing:
            raise NotANodePathError(practice, missing)
        return list(paths)

    def _known(self, area: str) -> str:
        if area not in AREAS:
            raise UnknownAreaError(area)
        return area

    def _kept(self, fields: SessionFields) -> dict[str, Area]:
        held = fields.filter
        if not isinstance(held, dict) or not all(self._is_area(area) for area in held.values()):
            raise MisshapenFilterError(held)
        return {area: {practice: list(paths) for practice, paths in held_area.items()} for area, held_area in held.items()}

    def _is_area(self, area: object) -> bool:
        return isinstance(area, dict) and all(isinstance(paths, list) and all(isinstance(path, str) for path in paths) for paths in area.values())
