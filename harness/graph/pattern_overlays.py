"""PatternOverlays and GraphOverlay. The pattern overlays a graph applies on top of the practices, such as
``lern_domain_driven``, and what each pattern gives the graph.

A pattern is a *PracticeGuidance* (LernDomainDriven, CddArchitecture, CddClaudeMod) that owns a *GraphOverlay*: the
nodes it adds on top of the practices and the rules it adds to each. The pattern makes its overlay once and keeps it as
``graph_overlay``; the overlay holds its pattern. The package that defines the patterns registers their classes with
``REGISTERED_PATTERNS`` when it is imported. Each graph holds one *PatternOverlays*, which makes each pattern once, the first time the graph
applies it or reads its schemas, so the patterns depend on the graph and never the other way round.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Protocol

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.class_folder import class_folder
from harness.annotations.class_registry import ClassRegistry
from harness.installation.data_class import data_field, identity, language_adapter
from harness.mcp.mcp_annotations import idempotent, mcp
from harness.graph.practice_rule import PracticeGraphRule, SharedPracticeGraphRule
from harness.graph.schema_conformance import FRAMEWORK_RULES
from harness.graph.practice_reading import rules_in
from harness.installation.project_guidelines import PROJECT_GUIDELINES

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

# A practice's graph rules by slug.
GraphChecks = dict[str, PracticeGraphRule]


class GraphOverlay:
    """What one pattern or practice supplement gives the graph on top of the practices: the nodes it reads and the rules
    it adds to each practice, which live in its ``practices/<practice>/rules``, and the rules it shares across practices,
    which live in its ``rules``. One that adds no nodes keeps this base, which gives its rules."""

    direct_kinds: frozenset[str] = frozenset()
    """Relationship kinds of the pattern's schema that place a node as a child in the explorer tree; every other kind is
    listed under its kind's name."""

    writes_facts: frozenset[str] = frozenset()
    """The facts the overlay writes on the practices' nodes, once every practice has read: a node a refresh read again
    holds none of them until the overlay reads, so a refresh that compares a node read again with the node it replaces,
    to tell whether a practice reading after it would link anything else (*PracticesReadAgain*), leaves them out."""

    def __init__(self, pattern: PracticeGuidance) -> None:
        self.pattern = pattern
        """The pattern's guidance, which owns this overlay; its rules give each of the overlay's graph rules its prose."""
        self._rules: dict[str, GraphChecks] = {}
        self._replaced: dict[str, GraphChecks] = {}

    @property
    def name(self) -> str:
        """The pattern's or supplement's folder name, such as ``lern_domain_driven`` or ``tdd``, which names its schema
        files and its rule labels."""
        return getattr(self.pattern, "pattern", None) or self.pattern.key

    def display_of(self, kind: str) -> str:
        """How the explorer tree shows an edge of this pattern's kind: as a child, or under the kind's name."""
        return "direct" if kind in self.direct_kinds else "relationship"

    def read(self, graph: Graph) -> None:
        """Add this pattern's nodes and edges to the practices ``graph`` holds."""

    def files_viewed(self, node: Node) -> list[Path]:
        """The files, beside those node's practice reads for it (``PracticeReading.files_viewed``), that a view opening
        node on a graph opened by names reads for the nodes this overlay hangs under it, which it makes only from what is
        read; none for an overlay that hangs nothing there. Asked again after they are read, so the files of what they
        lead to can follow, until none is left (``GraphReads.open_viewed``)."""
        return []

    def explorer_areas_of(self, practice: PracticeGuidance) -> tuple[tuple[str, str], ...]:
        """The areas the explorer tree shows the root of practice in, beside the practice's own
        (``PracticeReading.explorer_areas``), each its name and the kind of direct edge this overlay hangs its entries
        under the root by; none for an overlay that hangs nothing there."""
        return ()

    def types_read_on_opening(self, practice: PracticeGuidance, area: str) -> tuple[str, ...]:
        """The node types this overlay hangs in the area of practice's root called area once a view opens the area on a
        graph opened by names, which reads the files ``files_viewed`` names for it; none for an area it fills only from
        what other views read. The explorer tree shows such an area closed while it holds nothing yet, so a person can
        open it (``_RootAreas.holding``)."""
        return ()

    def let_go_of(self, graph: Graph) -> None:
        """Keep nothing of graph once its holder lets go of it while the overlay lives on, as a supplement's does with
        the practices that hold it (``GraphPractices.let_go``); nothing for an overlay that keeps nothing from one read
        to the next."""

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file this overlay's read of a graph of the folder root reads, as a practice names its own
        (``PracticeReading.candidate_files``), so a graph's manifest keys them; none for an overlay that reads none."""
        return []

    def code_files_of(self, node: Node) -> list[str]:
        """The code files, named from the graph's folder, this pattern says make up node, such as the view of a screen;
        none for a node the pattern writes no code for."""
        return []

    def adds_rules_to(self, node: Node) -> bool:
        """Whether node carries the rules this overlay adds: every node does, unless the pattern is constrained to a
        language, as LERN is to TypeScript."""
        return True

    def practice_file(self, practice_key: str, name: str) -> Path:
        """The file called name the pattern keeps beside its rules for the practice of practice_key, such as its
        ``schema.yaml``; it may not exist."""
        return Path(self.pattern.module_dir) / "practices" / practice_key / "model" / name

    @property
    def roles(self) -> list[str]:
        """The layers the pattern's table names (`| Layer | File | Role |`): the roles a folder can hold of it when its
        layers sit in several folders. None for a pattern with no such table."""
        rows = self.pattern.section_text("Overview").splitlines()
        header = next((index for index, row in enumerate(rows) if row.strip().startswith("| Layer |")), None)
        if header is None:
            return []
        roles: list[str] = []
        for row in rows[header + 2:]:
            if not row.strip().startswith("|"):
                break
            roles.append(row.strip().strip("|").split("|")[0].strip())
        return roles

    def rules_for(self, practice: PracticeGuidance) -> GraphChecks:
        """The graph rules this pattern adds to practice, by slug, read once from the pattern's own folder: its package
        is the held pattern's own, the way a practice reads its rules from its own package."""
        if practice.key not in self._rules:
            package = type(self.pattern).__module__.rsplit(".", 1)[0]
            own = rules_in(f"{package}.practices.{practice.key}.rules")
            self._rules[practice.key] = {**own, **self._shared_rules_for(practice, package)}
        return self._rules[practice.key]

    def replaced_in_text(self, practice: PracticeGuidance) -> GraphChecks:
        """The practice's graph checks of the rules this pattern replaces with a shared rule of the same name and no
        graph rule of its own, each run judged, read once: the practice's check still lists the places, and the judge
        reads each against the pattern's rule, since the practice's text of it is left out of what is judged."""
        if practice.key not in self._replaced:
            own = self.rules_for(practice)
            named = {rule.slug for rule in (self.pattern.rules or ())}
            checks = practice.reading.graph_checks
            self._replaced[practice.key] = {slug: check.judged() for slug, check in checks.items() if slug in named and slug not in own}
        return self._replaced[practice.key]

    def _shared_rules_for(self, practice: PracticeGuidance, package: str) -> GraphChecks:
        """The rules in its own ``rules`` package it shares across practices, each bound to practice's node types; none
        it does not name practice in."""
        bound = {slug: rule.for_practice(practice) for slug, rule in rules_in(f"{package}.rules").items() if isinstance(rule, SharedPracticeGraphRule)}
        return {slug: rule for slug, rule in bound.items() if rule is not None}


# The patterns are classes, and a class is defined once per process, so the registry of them is one per process too:
# each pattern class by its ``pattern`` name, the name a graph applies it by.
REGISTERED_PATTERNS: ClassRegistry[PracticeGuidance] = ClassRegistry(lambda pattern_class: pattern_class.pattern)


def project_patterns(project: Path | str) -> ClassRegistry[PracticeGuidance]:
    """The patterns the project at project works with: those registered in ``REGISTERED_PATTERNS`` and those kept in
    its own guidelines folder, less each its ``.context/config.json`` does not list. The project's own are read first, since
    importing them registers the patterns CDD ships."""
    guidelines = PROJECT_GUIDELINES.of(project)
    own = guidelines.own_classes
    registry: ClassRegistry[PracticeGuidance] = ClassRegistry(lambda pattern_class: pattern_class.pattern)
    registry.register(*guidelines.chosen([*REGISTERED_PATTERNS.classes, *own]))
    return registry


class NotAPatternError(ValueError):
    """An overlay was asked for by a name, or a folder, that is no pattern the project works with. It names what was
    asked for and the patterns there are."""

    def __init__(self, names: list[str], patterns: list[str]) -> None:
        self.names = names
        super().__init__(f"{', '.join(names)} is no pattern; the patterns are {', '.join(patterns)}")


class _OverlaidRecord(Protocol):
    def update(self, change: Callable[[object], object], said: str) -> None: ...


class _OverlaidGraph(Protocol):
    def overlay(self, overlays: list[str]) -> None: ...


class _GuidanceVersion(Protocol):
    def changed(self) -> None: ...


class OverlaidSession(Protocol):
    """The session whose overlays a *PatternOverlays* chooses: its session.json, which keeps the names applied, what
    keeps its graph, which lays them on, and the version its pages wait on, which a choice raises."""

    @property
    def session_file_from_project(self) -> str: ...

    @property
    def record(self) -> _OverlaidRecord: ...

    @property
    def session_graph(self) -> _OverlaidGraph: ...

    @property
    def guidance_version(self) -> _GuidanceVersion: ...


class NoSessionOverlaysError(RuntimeError):
    """A graph's own overlays were asked to choose for a session: only the overlays a session holds keep a choice."""

    def __init__(self) -> None:
        super().__init__("these overlays are a graph's own, kept by no session, so they choose nothing")


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class PatternOverlays:
    """The pattern overlays one graph applies, or one session lays on its graph (``session.pattern_overlays``): every
    pattern its project works with, each a *PatternOverlay* found by index or name, and which of them are applied, so
    the Knowledge Graph shows the code through them. Several may be applied at once. The overlays a session holds keep
    its choice in its session.json; a graph's own, made with no session, publish nothing and choose nothing. Each is a registered pattern holding ``practices/``, named by its name or
    by its folder's path; a pattern is its folder's name. One named that is no such pattern of the registry, such as a
    pattern the project does not list, a name that is no pattern, or another project's pattern folder, is not applied
    and is kept in ``refused``, so the answer can say so. It is made with the registry of pattern classes, the
    process's ``REGISTERED_PATTERNS`` unless a caller hands it another, such as a project's (``from_project``); the
    pattern objects are this object's own, each made the first time it is wanted."""

    def __init__(self, overlays: list[str] | tuple[str, ...] = (), registered: ClassRegistry[PracticeGuidance] = REGISTERED_PATTERNS, session: OverlaidSession | None = None, project: Path | None = None) -> None:
        self._registered = registered
        self._session = session
        self._project = project
        self._made: dict[str, PracticeGuidance] = {}
        self.paths: list[str] = []
        self.patterns: list[PracticeGuidance] = []
        self.refused: list[str] = []
        # The overlay of each supplement each practice holds, found the first time the practice is asked about: every
        # node of a practice asks, and the supplements its set holds it with stay the same.
        self._supplement_overlays: dict[PracticeGuidance, tuple[GraphOverlay, ...]] = {}
        self.apply(overlays)

    @classmethod
    def from_project(cls, project: Path | str, overlays: list[str] | tuple[str, ...] = (), session: OverlaidSession | None = None) -> PatternOverlays:
        """The overlays named, chosen among the patterns the project at project works with (``project_patterns``): a
        pattern it does not list is neither listed nor applied, and one it keeps in its own folder is both. With
        session, they are that session's, which keeps what is chosen."""
        return cls(overlays, project_patterns(project), session, Path(project))

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> PatternOverlays:
        """The pattern overlays of the session whose session.json is session, a path from the project the call names."""
        return call.session_named(session).pattern_overlays

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project; empty for a graph's own overlays."""
        return self._session.session_file_from_project if self._session is not None else ""

    @property
    @data_field
    def every(self) -> list[PatternOverlay]:
        """Every pattern the project works with, in name order, applied or not: the patterns a person can lay on the
        session's graph."""
        return [PatternOverlay(self, name) for name in self.names]

    def __getitem__(self, key: int | str) -> PatternOverlay:
        """The pattern at index key of every, or the one named key; a name that is no pattern of the project is refused
        with NotAPatternError."""
        if isinstance(key, int):
            return self.every[key]
        if key not in self.names:
            raise NotAPatternError([key], self.names)
        return PatternOverlay(self, key)

    @property
    def applied_names(self) -> list[str]:
        """The name of each pattern applied, in the order they were chosen."""
        return [Path(path).name for path in self.paths]

    def folder_of(self, name: str) -> str:
        """The folder the pattern name is defined in, from the project when it lies inside it, else absolute."""
        folder = self._folder_of(name).resolve()
        if self._project is not None and folder.is_relative_to(self._project.resolve()):
            return Path(os.path.relpath(folder, self._project.resolve())).as_posix()
        return str(folder)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> PatternOverlays:
        """Answer the pattern overlays as they stand: every pattern the project works with, and which are applied, as
        the chat bar's + list and the guidance panel's chooser draw them."""
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def add_from_folder(self, folder: str) -> PatternOverlay:
        """Lay the pattern kept in folder, a folder the person picked, named from the project or absolute, on the
        session's graph beside those applied, as the guidance panel's Add folder asks, and answer it. One already applied
        stays applied once; a folder that keeps no pattern of the project is refused with NotAPatternError naming the
        patterns there are, and nothing changes."""
        root = Path(folder) if self._project is None else self._project / folder
        return self[self.root_of(str(root)).name].apply(True)

    @mcp
    @agent_tool
    @noSessionLog
    def choose(self, names: list[str]) -> PatternOverlays:
        """Lay exactly the patterns named on the session's graph, in place of those applied before: kept in its
        session.json, laid on its graph at once when it has one, and every page waiting on its guidance hears it. A name
        that is no pattern of the project is refused with NotAPatternError, and nothing changes."""
        session = self._kept_by()
        unknown = [name for name in names if name not in self.names]
        if unknown:
            raise NotAPatternError(unknown, self.names)
        chosen = list(dict.fromkeys(names))
        session.record.update(lambda fields: setattr(fields, "overlays", list(chosen)), f"overlays {', '.join(chosen)}")
        self.apply(chosen)
        session.session_graph.overlay(chosen)
        session.guidance_version.changed()
        return self

    def _kept_by(self) -> OverlaidSession:
        if self._session is None:
            raise NoSessionOverlaysError()
        return self._session

    def apply(self, overlays: list[str] | tuple[str, ...]) -> None:
        """Apply the overlays named, each a folder or a pattern's name, in place of those applied before. The patterns
        among them are found here, once, and kept, so asking for them reads no folder; each named that is no pattern of
        the registry is kept in ``refused``."""
        named = [str(overlay).strip() for overlay in overlays if str(overlay).strip()]
        self.paths = self._paths_of(named)
        self.patterns = self._patterns_at(self.paths)
        self.refused = [text for text in named if self._pattern_called(text) is None]

    def drop_gone(self) -> list[str]:
        """Stop applying each overlay whose folder is gone, as a project's renamed pattern folder leaves it, and answer
        those folders, so a refresh can drop the nodes read from them; a graph that kept them would save a folder that
        no longer exists among its overlays."""
        gone = [path for path in self.paths if not Path(path).is_dir()]
        if gone:
            self.paths = [path for path in self.paths if path not in gone]
            self.patterns = self._patterns_at(self.paths)
        return gone

    def _paths_of(self, overlays: list[str] | tuple[str, ...]) -> list[str]:
        """The folder of each registered pattern named, once each, in order; a name that is no pattern of the registry
        gives none."""
        paths: list[str] = []
        for overlay in overlays:
            name = self._pattern_called(str(overlay).strip())
            path = str(self._folder_of(name)) if name is not None else ""
            if path and path not in paths:
                paths.append(path)
        return paths

    def _pattern_called(self, overlay: str) -> str | None:
        """The registered pattern holding practices that overlay names, by its name or by its folder's path; none when
        it names no such pattern of the registry."""
        if overlay in self.available:
            return overlay
        candidate = Path(overlay)
        if not candidate.is_dir():
            return None
        resolved = candidate.resolve()
        return next((name for name in self.available if self._folder_of(name).resolve() == resolved), None)

    def _patterns_at(self, paths: list[str]) -> list[PracticeGuidance]:
        """The registered pattern each overlay root is, each made once by this object, each after the patterns it builds
        on (builds_on), which are applied with it whether named or not: a pattern's schema refines their node types by
        key and its reading refines the nodes theirs typed, so neither holds without them."""
        patterns: list[PracticeGuidance] = []
        for path in paths:
            self._with_bases(Path(path).name, patterns, ())
        return patterns

    @property
    def graph_overlays(self) -> list[GraphOverlay]:
        """What each applied pattern gives the graph: its nodes and its rules."""
        return [pattern.graph_overlay for pattern in self.patterns]

    @property
    def every_graph_overlay(self) -> list[GraphOverlay]:
        """The overlay of every registered pattern that holds a practice, applied or not."""
        return [self.pattern_named(name).graph_overlay for name in self.available]

    def checks_of(self, practice: PracticeGuidance, overlays: list[str] | None = None) -> GraphChecks:
        """The graph rules practice checks with these overlays applied, or with the overlays named, such as those a
        saved graph was saved with, by slug: the framework's own, which every practice checks, its own, each judged
        where a pattern replaces its rule in text alone, then those each pattern adds to it, then those each supplement
        the practice holds adds, whatever overlays were chosen. Each pattern is the one this object made, so asking
        again makes none."""
        patterns = self.patterns if overlays is None else self._patterns_at(self._paths_of(overlays))
        merged = {**FRAMEWORK_RULES, **practice.reading.graph_checks}
        for pattern in patterns:
            merged.update(pattern.graph_overlay.replaced_in_text(practice))
            merged.update(pattern.graph_overlay.rules_for(practice))
        for overlay in self._supplements_of(practice):
            merged.update(overlay.rules_for(practice))
        return merged

    def overlays_for(self, practice: PracticeGuidance) -> tuple[GraphOverlay, ...]:
        """The overlays practice's schema reads: each applied pattern's, then each of its supplements', which apply
        whatever overlays were chosen."""
        return (*self.graph_overlays, *self._supplements_of(practice))

    def supplement_overlays_of(self, practices: list[PracticeGuidance]) -> list[GraphOverlay]:
        """The graph overlay of each supplement the practices hold, once each: what a graph reads and checks for its
        supplements, as it does for its applied patterns."""
        found: list[GraphOverlay] = []
        for practice in practices:
            for overlay in self._supplements_of(practice):
                if overlay not in found:
                    found.append(overlay)
        return found

    def _supplements_of(self, practice: PracticeGuidance) -> tuple[GraphOverlay, ...]:
        """The graph overlay of each supplement practice holds that gives one, found once for each practice."""
        held = self._supplement_overlays.get(practice)
        if held is None:
            made = (supplement.graph_overlay for supplement in practice.working_set.supplements)
            held = self._supplement_overlays[practice] = tuple(overlay for overlay in made if overlay is not None)
        return held

    @property
    def names(self) -> list[str]:
        """Every registered pattern by name, in name order, whether its folder holds practices yet or not: the patterns a
        person can choose to overlay."""
        return sorted(self._registered.names)

    @property
    def available(self) -> list[str]:
        """Every registered pattern that holds at least one practice."""
        return [name for name in self.names if self._holds_practices(self._folder_of(name))]

    def root_of(self, overlay: str) -> Path:
        """The overlay root a path or pattern name names, as the explorer asks of a folder (``overlay_of``): the folder
        itself when it holds ``practices/``, else the pattern of that name, else the folder as it is."""
        candidate = Path(overlay)
        if candidate.is_dir() and (candidate / "practices").is_dir():
            return candidate.resolve()
        if self._registered.has(overlay) and (self._folder_of(overlay) / "practices").is_dir():
            return self._folder_of(overlay)
        return candidate.resolve()

    def _folder_of(self, name: str) -> Path:
        """The folder the registered pattern name is defined in."""
        return class_folder(self._registered.named(name))

    def pattern_named(self, name: str) -> PracticeGuidance:
        """The guidance of the registered pattern name, whether its folder holds practices or not, made the first time
        this object wants it: what an action reads a pattern's own rules from."""
        if name not in self._made:
            self._made[name] = self._registered.named(name)()
        return self._made[name]

    def _holds_practices(self, entry: Path) -> bool:
        practices = entry / "practices"
        if not entry.is_dir() or entry.name.startswith(".") or not practices.is_dir():
            return False
        return any(child.is_dir() and not child.name.startswith(".") for child in practices.iterdir())

    def _with_bases(self, name: str, patterns: list[PracticeGuidance], seen: tuple[str, ...]) -> None:
        """Put the pattern called name on patterns after each pattern it builds on, each once; seen are the patterns
        that build on it, so a pattern that builds on itself through others stops there."""
        if name in seen or not self._registered.has(name) or not self._holds_practices(self._folder_of(name)):
            return
        for base in getattr(self._registered.named(name), "builds_on", ()):
            self._with_bases(base, patterns, (*seen, name))
        pattern = self.pattern_named(name)
        if pattern not in patterns:
            patterns.append(pattern)


@identity("session_file", "name")
@language_adapter(language="typescript")
@agent_toolset
class PatternOverlay:
    """One pattern a session can lay on its graph, such as cdd_tool: its name, the icon the chat bar shows for it, the
    folder it is defined in, and whether the session applies it."""

    def __init__(self, overlays: PatternOverlays, name: str) -> None:
        self._overlays = overlays
        self._name = name

    @classmethod
    @tool_subject
    def load(cls, session: str, name: str, *, call: ToolCall) -> PatternOverlay:
        """The pattern called name among the overlays of the session whose session.json is session."""
        return call.session_named(session).pattern_overlays[name]

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project."""
        return self._overlays.session_file

    @property
    @data_field
    def name(self) -> str:
        """The pattern's name, its folder's name, such as lern_domain_driven."""
        return self._name

    @property
    @data_field
    def icon(self) -> str:
        """The pattern's first and last letter in capitals: LN for lern_domain_driven."""
        return f"{self._name[:1]}{self._name[-1:]}".upper()

    @property
    @data_field
    def folder(self) -> str:
        """The folder the pattern is defined in, from the project when it lies inside it."""
        return self._overlays.folder_of(self._name)

    @property
    @data_field
    def applied(self) -> bool:
        """Whether the session lays this pattern on its graph."""
        return self._name in self._overlays.applied_names

    @mcp
    @agent_tool
    @noSessionLog
    def apply(self, is_applied: bool = True) -> PatternOverlay:
        """Lay this pattern on the session's graph beside those applied, or take it off, as a press on its chip in the
        guidance panel or the chat bar asks; a press in one window never undoes another window's choice."""
        others = [name for name in self._overlays.applied_names if name != self._name]
        self._overlays.choose([*others, self._name] if is_applied else others)
        return self
