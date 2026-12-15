"""One project's story canvas, rendered in one call: what the UX practice's mockup fidelity runs in the claude_design
format.

``ProjectStoryCanvas(project_root, ux_root, stories_root, graph, fixtures, scope).render(screens)``:

1. reads the story map from the session's knowledge graph (*StoryCanvasGraph*), its Stories nodes with the screens each
   is shown on, the classes its steps name and invoke and the examples they observe, and the UX map
   (``<ux root>/ux.json``) as the UX reading keeps it, or followed from its nodes when it is the graph's slice, stopping with *UxMapNotFound* or *UxMapUnreadable*, naming the file, when it is missing
   or is not a JSON object, and with *UxMapDrawsNoScreen*, naming what the map lacks, when it draws no screen;
2. takes the working version of the UX root's design canvas (``CanvasVersions.working()``), the latest while it is
   unpublished, else a new one copied from it, or the latest itself when ``versions.json`` keeps one canvas
   (``"keep_one": true``); a render asked for a new version (``new_version``) starts the next one whatever the latest is;
3. builds the active pattern's fixtures bundle into ``project/fixtures/canvas-fixtures.js``, and stops with
   *FixturesNotBuilt*, rendering nothing, when it cannot be built (``stop-when-fixtures-fail``);
4. copies the files each screen's markup source names (*ScreenFiles*: a ported canvas's component and the scripts
   and stylesheets it loads) into ``project/`` (the screens handed, else those the UX map names, *CanvasConfiguration*), recording where each comes from (*ScreenSources*,
   ``project/screen-sources.json``), writes each story's prototype screen (*StoryScreen*) to
   ``project/screens/<slug>.dc.html`` and names it as that screen's prototype in ``ux.json``;
5. renders the story map and the story explorer (*ClaudeDesignStoryMap*), whose step groups CDD derives from the
   scenarios, with each scenario's ``path:line``, where its node is written, and each story's, the line of its
   scenarios' file that names it, for the explorer's open request;
6. walks the screens at every step group and writes the report to ``walk.md`` in the version's folder.

See ``story_canvas.md`` beside this file, *Steps*.
"""

from __future__ import annotations

import dataclasses
import shutil
import sys
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Protocol, Sequence, TextIO

from cdd_guidance.practices.stories.model.story_map import Scenario, Story, StoryMap
from cdd_guidance.practices.ux.model.claude_design.brand_tokens import BrandTokens
from cdd_guidance.practices.ux.model.claude_design.canvas_file import CanvasFile
from cdd_guidance.practices.ux.model.claude_design.enum_props import EnumProps
from cdd_guidance.practices.ux.model.claude_design.map_configuration import CanvasConfiguration
from cdd_guidance.practices.ux.model.claude_design.screen_sources import FIXTURES, ScreenSources
from cdd_guidance.practices.ux.model.claude_design.screen_walk import StoryCanvasWalk
from cdd_guidance.practices.ux.model.claude_design.step_paths import StepPaths
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap, StoryCanvasSetup, source_key
from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import StoryCanvasGraph
from cdd_guidance.practices.ux.model.claude_design.story_screen import PortedCanvasMarkup, StoryScreen
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.model.shown_places import ShownPlaces
from cdd_guidance.practices.ux.model.slice_links import SliceLinks
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.design_canvas.canvas import CanvasProject
from harness.design_canvas.versions import PROJECT_FOLDER, CanvasVersion, CanvasVersions
from harness.graph.file_lines import text_at
from harness.graph.graph import Graph, Node

FIXTURES_FILE = "fixtures/canvas-fixtures.js"
SCREENS_FOLDER = "screens"
UX_MAP_FILE = "ux.json"
WALK_FILE = "walk.md"
# What a render drawn while the graph holds only Stories and UX says first, since its steps open no class yet.
CLASSES_STILL_READ = ("Drawn while the classes its steps name are still being read with the rest of the graph, so no step opens a "
                      "class yet: the canvas is rendered again, into this version, with them once the rest is read. Wait for that "
                      "render, which the session log names, before publishing or reviewing it.")


class CanvasFixtures(Protocol):
    """What builds a pattern's fixtures bundle: every story's scenarios, run through the real domain, in one script."""

    def check(self) -> None:
        """Stop with *FixturesNotBuilt*, saying what is missing, when the bundle cannot be built; nothing otherwise. It
        reads no story and no graph, so a render that is going to stop stops before it reads them."""

    def build(self, story_paths: Sequence[str], out_file: Path) -> Path:
        """Write the bundle to out_file holding the stories at story_paths, each scenario known by its path."""


class FixturesNotBuilt(RuntimeError):
    """The fixtures bundle could not be built, so the canvas is not rendered: screens drawn without it would show
    whatever an agent typed in, not what the stories hold (``stop-when-fixtures-fail``)."""


class ScreenNotOnUxMap(ValueError):
    """A prototype screen was handed for a slug the UX map holds no screen for, so no story would show it."""


class ScreenLeftOut(LookupError):
    """A screen of the UX map the story screens left out, since nothing places it, was asked for: it names the screen
    and why it was left out, so a project's script learns what to mend rather than meeting a bare missing key."""


class StoryScreens(dict):
    """The story screens placed from the UX map, by slug, with each screen of the map they leave out and why
    (``left_out``). Asking for a screen left out stops with *ScreenLeftOut*, naming why; asking for a slug the map holds
    no screen for stops with *ScreenNotOnUxMap*."""

    def __init__(self, placed: Dict[str, StoryScreen], left_out: Dict[str, str]) -> None:
        super().__init__(placed)
        self.left_out = dict(left_out)

    def __missing__(self, slug: str) -> StoryScreen:
        if slug in self.left_out:
            raise ScreenLeftOut(f"The UX map's screen {slug} is left out of the story screens: {self.left_out[slug]}.")
        raise ScreenNotOnUxMap(f"The UX map holds no screen for {slug}; add the screen to ux.json first.")


class ProjectRootNotAbsolute(ValueError):
    """The project's root is a relative path: the pattern's fixtures builder, made from the same root, starts its build
    in that folder with paths relative to the caller's, and would look for its script at a doubled path."""


class UxMapNotFound(FileNotFoundError):
    """The UX practice's root holds no ux.json, the UX map that names each story's screen."""


class UxMapUnreadable(ValueError):
    """The UX practice's ux.json is there but is not a UX map's JSON."""


class UxMapScopesNothing(ValueError):
    """The UX map's scope links no increment and no epic, so the story canvas would draw the whole story map, where the
    stories the map is about sit far off-screen; the canvas always draws the increment or epics its scope links."""


class UxMapDrawsNoScreen(ValueError):
    """The UX map draws no screen: it holds none, or names nothing to draw them with, or places none at a state. A
    canvas with no screen shows the story map alone, which reads as a design that is not there, so nothing is
    rendered."""


class NoCanvasFixtures:
    """The fixtures builder of a session that overlays no pattern able to build canvas fixtures: building stops."""

    def __init__(self, overlays: Sequence[str]) -> None:
        self.overlays = list(overlays)

    def check(self) -> None:
        chosen = ", ".join(self.overlays) or "none"
        raise FixturesNotBuilt(
            f"No pattern the session overlays builds canvas fixtures (overlays: {chosen}). Overlay the project's stack "
            "pattern, such as lern_domain_driven, so the screens draw each scenario's fixture through the real domain.")

    def build(self, story_paths: Sequence[str], out_file: Path) -> Path:
        self.check()
        return out_file


class WalkReport(Protocol):
    @property
    def misses(self) -> Sequence[str]: ...

    @property
    def differences(self) -> Sequence: ...

    @property
    def warnings(self) -> Sequence[str]: ...

    def write(self, path: Path) -> Path: ...


@dataclass(frozen=True)
class RenderedStoryCanvas:
    """What one render left: the canvas version it rendered into, the files it wrote there, the walk of its
    screens, saved at ``walk_file``, the UX map it drew the screens from, and what reading that map did with each link
    whose step the graph no longer held (*SliceLinks*); *ux_root*, the UX practice's root, where the screenshots the
    map names are kept beside ``ux.json``."""

    version: CanvasVersion
    files: list
    walk: WalkReport
    walk_file: Path
    ux_map: UxMap
    links: SliceLinks
    ux_root: Path
    links_lost: List[str] = field(default_factory=list)
    unwritten_links: List[str] = field(default_factory=list)
    """Each link of the UX map's screens and controls no format can write, why: left out of the canvas rather than
    stopping the render (``UxMap.unwritten_links``)."""
    """What writing ux.json back would lose, said before it was written (``UxGraphSlice.links_lost``): how many links it
    keeps of those it held, and the file of each link dropped; none when it keeps them all."""
    dropped: List[str] = field(default_factory=list)
    """Each page of the screens and context folders the render took out, by its path from the project folder, since it
    did not draw it again: the page of a screen taken off the UX map (``_pages_dropped``)."""
    stale_keys: List[str] = field(default_factory=list)
    """Each key of a copied page's step or Givens actions that the UX map no longer links, by its page
    (``StepPaths.stale_in_pages``): a story renamed or moved since the page was keyed, whose actions the page no longer
    runs until it is keyed by the new path."""
    classes_read: bool = True
    """Whether the graph held the classes the canvas's steps name when it was drawn (``ProjectStoryCanvas.classes_read``)."""

    @property
    def pages(self) -> List[Path]:
        """Each HTML page of the version's project folder, the screens, the context pages and the main page this render
        wrote, which the UX practice stamps as its mockup's render drew them."""
        return sorted((self.version.folder / PROJECT_FOLDER).rglob("*.html"))

    @property
    def unshot(self) -> List[Screen]:
        """The screens of the UX map whose screenshot the version does not carry, so their thumbnails read *No
        screenshot* (``thumbnails-need-screenshots``): one the map names no image for, or names one kept nowhere."""
        project = CanvasProject(self.version.folder / PROJECT_FOLDER)
        return [screen for screen in self.ux_map.screens if not (screen.image and project.holds(screen.image))]

    @property
    def warnings(self) -> List[str]:
        """Every warning of the render, so whoever called it reads them from its result and not only from a log: each
        the screens gave as the walk rendered them, such as a story the fixtures bundle did not load, then each link of
        the UX map re-linked, kept stale or dropped, and each link left out because no format can write it, after what
        writing ux.json back lost, which comes first, and each key a copied page holds that the UX map no longer links."""
        return [*self.links_lost, *self.walk.warnings, *self.links.warnings, *self.unwritten_links, *self.stale_keys]

    @property
    def changed(self) -> List[str]:
        """The files of the version's project folder that differ from its last publish, the ones to publish."""
        return self.version.changed_files()

    def summary(self) -> str:
        """The render in a few lines: first, each file it was drawn from that changed since, then what writing ux.json back lost, so links leaving the UX map are never
        missed; where it went, the walk's misses and the warnings its screens gave, and how to publish it: a version published
        before gets exactly the files that changed since, after its live canvas.json is read for people's edits; a new
        one is published whole under the version's own title (``CanvasVersion.title``, such as
        ``ux-mockup.version-7``)."""
        return "\n".join([*self._reading_lines(), *self._stale_lines(), *self._lost_lines(), *self._walk_lines(), *self._unshot_lines(), *self._warning_lines(),
                          *self._difference_lines(), *self._dropped_lines(), *self._publish_lines()])

    def _reading_lines(self) -> List[str]:
        """That the classes were still being read when it was drawn, first, so nobody publishes or reviews a canvas whose
        steps open no class."""
        return [] if self.classes_read else [CLASSES_STILL_READ]

    def _dropped_lines(self) -> List[str]:
        """Each page the render took out, since no screen of the UX map draws it any more."""
        if not self.dropped:
            return []
        return [f"Took out {len(self.dropped)} page(s) no screen of the UX map draws any more:", *(f"  - project/{path}" for path in self.dropped)]

    def _stale_lines(self) -> List[str]:
        """Each file the version was drawn from that changed after the render, first, since the version then shows
        work that is no longer there, and publishing it is refused (*StaleSources*)."""
        stale = self.version.stale_sources()
        if not stale:
            return []
        return [f"Stale: {len(stale)} file(s) this version was drawn from changed after it was rendered at {self.version.rendered_at}; "
                "render the canvas again before publishing or reviewing it:", *(f"  - {path}" for path in stale)]

    def _lost_lines(self) -> List[str]:
        """What writing ux.json back lost, first, so links leaving the UX map are never missed."""
        if not self.links_lost:
            return []
        return ["Writing the UX map back kept fewer links than it held:", *(f"  - {lost}" for lost in self.links_lost)]

    def _walk_lines(self) -> List[str]:
        """Where the canvas went, and the walk's misses."""
        return [f"Rendered {len(self.files)} canvas files into {self.version.folder}.",
                f"Walk: {self.walk_file} ({len(self.walk.misses)} value(s) the screens leave out or action(s) that leave the screen as it was).",
                *(f"  - {miss}" for miss in self.walk.misses)]

    def _unshot_lines(self) -> List[str]:
        """Each screen this version has no screenshot of, with where its screenshot is expected."""
        if not self.unshot:
            return []
        return [f"{len(self.unshot)} screen(s) have no screenshot in this version, so their thumbnails read No screenshot; keep "
                f"each screenshot beside ux.json under the path the UX map names and render again, which copies it into the version:",
                *(f"  - {screen.slug}: {screen.image}, expected at {(self.ux_root / screen.image).as_posix()}" if screen.image
                  else f"  - {screen.slug}: the UX map names no image" for screen in self.unshot)]

    def _warning_lines(self) -> List[str]:
        """The warnings the screens gave while the walk rendered them, the links the UX map's reading settled, and the
        links no format can write."""
        lines: List[str] = []
        if self.walk.warnings:
            lines.append(f"The screens gave {len(self.walk.warnings)} warning(s) while the walk rendered them, which often name why a screen "
                         "draws no data, such as a story the fixtures bundle could not load because it has no shared story:")
            lines += [f"  - {warning}" for warning in self.walk.warnings]
        if self.links.warnings:
            lines.append(f"Reading the UX map ({self.links.file}) settled {len(self.links.warnings)} link(s) whose step the graph no longer "
                         "held: re-linked to the step now at its place, kept under its old id as stale, or dropped with its deleted story:")
            lines += [f"  - {warning}" for warning in self.links.warnings]
        if self.unwritten_links:
            lines.append(f"{len(self.unwritten_links)} link(s) of the UX map could not be written, so the canvas leaves them out:")
            lines += [f"  - {warning}" for warning in self.unwritten_links]
        if self.stale_keys:
            lines.append(f"{len(self.stale_keys)} key(s) of the copied pages' actions name a step or scenario the UX map no longer "
                         "links, so the page runs none of their actions; key each by the path the UX map links now:")
            lines += [f"  - {stale}" for stale in self.stale_keys]
        return lines

    def _difference_lines(self) -> List[str]:
        """Each step where a production view's text differs from its prototype's."""
        if not self.walk.differences:
            return []
        return [f"Production views beside their prototypes: {len(self.walk.differences)} step(s) where the text differs (see {self.walk_file}).",
                *(f"  - {difference.line}" for difference in self.walk.differences)]

    def _publish_lines(self) -> List[str]:
        """What is ready to publish, the files changed since the version's last publish, else the whole version under its
        own title, and that nothing is published until the person says so in chat: a render never publishes, and an
        agent that read these lines as a step to take published canvases nobody had asked to see."""
        if self.version.link is None:
            return [f"Ready to publish as a new canvas titled exactly {self.version.title!r}. Do not publish it until the person "
                    f"says so in chat; when they do, publish it under that title and keep its link with version.publish_at."]
        changed = self.changed
        return [f"The {len(changed)} file(s) that changed since the last publish to {self.version.link}, the canvas this project "
                f"keeps updating in place, are ready to publish. Do not publish them until the person says so in chat; when "
                f"they do, first read that canvas's live canvas.json for edits people made there, then publish exactly these "
                f"and record the link again with version.publish_at:",
                *(f"  - project/{path}" for path in changed)]

    def print_summary(self, out: Optional[TextIO] = None) -> None:
        """Print the summary to out (standard output by default), writing each character out's encoding cannot hold,
        such as a minus sign a step value quotes on a Windows console, as its escape (``\\u2212``)."""
        out = out or sys.stdout
        encoding = getattr(out, "encoding", None) or "utf-8"
        out.write(self.summary().encode(encoding, "backslashreplace").decode(encoding) + "\n")


@dataclass
class ProjectStoryCanvas:
    """A project's story canvas: the project's root, the UX practice's root (where the canvas versions and ``ux.json``
    live), the Stories practice's root (where the story map lives, which the fixtures bundle is recorded as built
    from), the session's knowledge graph, holding the Stories and UX practices the canvas is drawn from, the pattern's
    fixtures builder, and the scope the canvas covers, which names it: none for the whole repository (``ux-mockup``),
    else the increment, feature, epic or module's name (``{scope}-ux-mockup``); and the one *theme* every screen is
    drawn in, ported prototype and mounted view alike (empty for each markup's own)."""

    project_root: Path
    ux_root: Path
    stories_root: Path
    graph: Graph
    fixtures: CanvasFixtures
    scope: str = ""
    theme: str = ""
    walk_type: type = field(default=StoryCanvasWalk)
    # Start the next version for this render, beside the latest, even when versions.json keeps one canvas, so the live
    # one stays as people see it and the new one is published as a new canvas.
    new_version: bool = False
    # Whether the graph holds the classes the steps name: not while a whole read with no saved graph reads Stories and UX
    # first and the rest after (*ViewsFirst*), when the canvas says so and is rendered again once the rest is read.
    classes_read: bool = True
    _story_graphs: Dict[str, StoryCanvasGraph] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.project_root.is_absolute():
            raise ProjectRootNotAbsolute(
                f"The project's root {self.project_root} is relative; give the story canvas and the pattern's fixtures builder the "
                f"absolute root ({self.project_root.resolve()}), such as Path(...).resolve().")

    def render(self, screens: Optional[Mapping[str, StoryScreen]] = None) -> RenderedStoryCanvas:
        """Render the canvas into the working version, with screens, by UX-map slug, written beside the screens already
        there; with none handed, the screens the UX map names (``configured_screens``). Stops with *FixturesNotBuilt*
        before anything is read or rendered when the fixtures cannot be built."""
        self.fixtures.check()
        StoryCanvasGraph(self.graph, self.ux_map().scope).open_files_drawn()
        ux_map = self.ux_map()
        story_graph = self._scoped_graph(ux_map)
        story_map = story_graph.drawn_on(StoryMap())
        # Taken now: placing the screens draws the map again, and a later drawing knows only its own stories' nodes.
        story_paths = [story_graph.path_of(story) for story in story_map.descendants.stories()]
        screens = self._screens_drawn(ux_map, screens)
        links_lost = self._links_lost()
        version = self._version_with_fixtures(story_paths)
        project = version.folder / "project"
        step_paths = StepPaths.from_map(ux_map)
        kept = self._write_screens(screens, project, ux_map, step_paths)
        self._copy_screenshots(ux_map, project)
        canvas = self.drawn(ux_map, version)
        written = self._write_canvas_files(version, canvas)
        dropped = self._pages_dropped(project, [*kept, *(version.folder / path for path in written)])
        if dropped:
            # Drawn again without them: the first drawing placed a board for each page still in the screens folder.
            canvas = self.drawn(ux_map, version)
            written = self._write_canvas_files(version, canvas)
        beside = {slug: screen.beside.html for slug, screen in screens.items() if screen.beside is not None}
        report = self.walk_type(version).walk(story_map, beside)
        walk_file = report.write(version.folder / WALK_FILE)
        version.record_walk(report)
        version.record_sources(self._drawn_from(canvas))
        return RenderedStoryCanvas(version, written, report, Path(walk_file), ux_map, UxGraphSlice(self.graph).links_of(self._ux_file_in_graph),
                                   self.ux_root, links_lost, canvas.screen_map.unwritten_links, dropped, step_paths.stale_in_pages(kept),
                                   self.classes_read)

    def _drawn_from(self, canvas: ClaudeDesignStoryMap) -> List[Path]:
        """The files canvas was drawn from, which the version records so it can say when one changed after: the UX map,
        as the render wrote it back, and each scenarios file a story or scenario of the canvas is written in."""
        scenario_files = {Path(place.rsplit(":", 1)[0]) for place in canvas.sources.values()}
        return [self._ux_map_file, *sorted(scenario_files)]

    def _scoped_graph(self, ux_map: UxMap) -> StoryCanvasGraph:
        """The story map of the graph drawn only in the increment or epics the UX map's scope links; stops with
        *UxMapScopesNothing* when the scope links neither, since the canvas would draw the whole story map."""
        story_graph = self.story_graph(ux_map.scope)
        if not story_graph.scope_links:
            raise UxMapScopesNothing(
                f"The UX map ({self._ux_map_file}) links no increment and no epic in its scope, so the canvas would draw the "
                f"whole story map: link the increment or the epics this canvas is for by their paths in the map's scope, "
                f"\"[Increment](#increments/increment-name)\" or \"[Epic](#epic-path)\", with ux-map.edit_field (field "
                f"scope), then render again.")
        return story_graph

    def _screens_drawn(self, ux_map: UxMap, screens: Optional[Mapping[str, StoryScreen]]) -> Dict[str, StoryScreen]:
        """The screens handed, else the ones the UX map names, each in the canvas's theme and checked against the UX
        map; stops with *UxMapDrawsNoScreen* when there are none."""
        handed = screens if screens is not None else self._configured(ux_map)
        if not handed:
            raise UxMapDrawsNoScreen(f"The UX map ({self._ux_map_file}) draws no screen, so the canvas is not rendered: "
                                     f"{self._why_no_screen(ux_map)} Then render again.")
        themed = {slug: self._themed(screen, ux_map.theme) for slug, screen in handed.items()}
        self._check_on_ux_map(themed, ux_map)
        return themed

    def _version_with_fixtures(self, story_paths: List[str]) -> CanvasVersion:
        """The working version, with the fixtures bundle of the stories at story_paths built into its project and its
        source recorded. A version this render started is removed when the fixtures cannot be built, since it would
        read as rendered and walked."""
        versions = CanvasVersions.in_practice_root(self.ux_root, self.scope)
        latest = versions.latest
        version = versions.start_next() if self.new_version else versions.working()
        project = version.folder / "project"
        try:
            self._build_fixtures(story_paths, project / FIXTURES_FILE)
        except FixturesNotBuilt:
            if latest is None or version.folder != latest.folder:
                shutil.rmtree(version.folder, ignore_errors=True)
            raise
        ScreenSources(project).record({FIXTURES_FILE: self.stories_root}, self.project_root, FIXTURES)
        return version

    def _write_canvas_files(self, version: CanvasVersion, canvas: ClaudeDesignStoryMap) -> List[str]:
        """Write each file of the drawn canvas into the version's folder at its path; the paths, sorted."""
        written = canvas.files()
        for path, text in written.items():
            CanvasFile(version.folder / path).write_text(text)
        return sorted(written)

    def story_screens(self, screen: StoryScreen) -> StoryScreens:
        """A StoryScreen, by slug, for each screen of the UX map (``ux.json`` in the UX root, as the graph reads it) that
        keeps a state: screen, as the project configures every one (its markup and root class), titled from its slug,
        showing the first story the screen shows, opening at the screen's own state (``story_position``), with its own
        artboard, and at each scenario's positions (``positions_on``). Each screen that keeps none is left out, with the
        reason (*StoryScreens*)."""
        return self._placed(self.ux_map(), screen)

    def configured_screens(self) -> Dict[str, StoryScreen]:
        """The screens the UX map names every story is drawn with (*CanvasConfiguration*), by slug: the prototype screen
        placed at each screen's positions, or the production view a screen names, in the map's theme."""
        ux_map = self.ux_map()
        return {slug: self._themed(screen, ux_map.theme) for slug, screen in self._configured(ux_map).items()}

    def _configured(self, ux_map: UxMap) -> Dict[str, StoryScreen]:
        configuration = CanvasConfiguration(self.project_root, ux_map)
        base = configuration.prototype_screen or configuration.unconfigured_screen
        return configuration.screens(self._placed(ux_map, base))

    def _placed(self, ux_map: UxMap, screen: StoryScreen) -> StoryScreens:
        canvas = self.drawn(ux_map)
        found: Dict[str, StoryScreen] = {}
        left_out: Dict[str, str] = {}
        for node in self._ux_map_screens():
            placed = _ScreenPositions(ShownPlaces(self.graph), canvas, node)
            positions = placed.of_scenarios()
            own = ShownPlaces.state_of_screen(node)
            slug = str(node.get_fact("slug") or node.name)
            if not positions and not own:
                left_out[slug] = self._left_out_because(node)
                continue
            stories = [edge.child for edge in self.graph.edges.from_parent("shows", node)]
            found[slug] = dataclasses.replace(
                screen, title=slug.replace("-", " ").title(), story=stories[0].name if stories else slug,
                story_path=stories[0].path if stories else "",
                positions=positions, story_position=own, step_group_states=placed.states_of_scenarios,
                artboard=f"/{SCREENS_FOLDER}/{slug}.dc.html")
        return StoryScreens(found, left_out)

    def _left_out_because(self, screen: Node) -> str:
        """Why screen, which nothing places, is left out: it keeps no state, and no pair of its interactions joins a
        drawn step, with how many of their links to steps the last read of the UX map kept stale, by the interactions'
        own ids."""
        reason = "it keeps no state of its own, and no interaction on it pairs a step of a scenario the canvas draws"
        interactions = {interaction.node_id for interaction in ShownPlaces(self.graph).interactions_on(screen)}
        stale = [edge for edge in SliceLinks.of_file(self.graph, self._ux_file_in_graph).stale_edges if edge.get("parent") in interactions]
        if not stale:
            return reason
        return (f"{reason}; {len(stale)} links of its interactions to steps are stale, naming ids and paths no step has now, "
                f"such as {stale[0].get('child')}: link each to the step it shows (screen.set_interaction_pair), or, for a "
                f"project CDD wrote before 2026-12-07, take the identity marks out of its markdown and ux.json with "
                f"scripts/drop_identity_marks.py")

    def positions_on(self, canvas: ClaudeDesignStoryMap, screen: Node) -> Dict[str, List[dict]]:
        """For each scenario that keeps a state on screen at one of its steps, one position per step group the explorer
        lists (``ClaudeDesignStoryMap.step_groups_of``): the state the edge between screen and a step of the group keeps
        (``ShownPlaces.state_at``), the group's last such step; a group with none keeps the state of the group before
        it, the first such group the screen's own state. Each is kept by the scenario's path, and an outline's
        example row whose states differ from the outline's by the outline's path and the row's place among its
        examples, "<path>/<place>"."""
        return _ScreenPositions(ShownPlaces(self.graph), canvas, screen).of_scenarios()

    def _ux_map_screens(self) -> List[Node]:
        """The screens of the graph read from ux.json in the UX root."""
        ux = self.graph.practices.named("ux").reading.in_graph
        root = Path(ux.source_root) if ux.source_root else self.ux_root
        target = self._ux_map_file.resolve()
        return [node for node in ux.nodes("Screen")
                if node.source is not None and node.source.file and (root / node.source.file).resolve() == target]

    def story_graph(self, scope: str) -> StoryCanvasGraph:
        """The story map of the knowledge graph this canvas draws, drawing only the increment or epics scope (the UX
        map's) links, with the screens, class cards and examples its parts open, read once for every drawing of this
        render."""
        if scope not in self._story_graphs:
            self._story_graphs[scope] = StoryCanvasGraph(self.graph, scope)
        return self._story_graphs[scope]

    def _themed(self, screen: StoryScreen, map_theme: str) -> StoryScreen:
        """screen, and the prototype it stands beside, in the canvas's theme: the one it was made with, else the one
        the UX map names."""
        theme = self.theme or map_theme
        if not theme:
            return screen
        beside = dataclasses.replace(screen.beside, theme=theme) if screen.beside is not None else None
        return dataclasses.replace(screen, theme=theme, beside=beside)

    def drawn(self, ux_map: UxMap, version: Optional[CanvasVersion] = None) -> ClaudeDesignStoryMap:
        """The story canvas of the graph's story map with the screens of ux_map, drawn into version when one is given,
        with each story's and scenario's place for the explorer's open request (``sources``)."""
        setup = StoryCanvasSetup(self.story_graph(ux_map.scope), workspace=str(version.folder) if version is not None else None, ux_map=ux_map,
                                 title=version.title if version is not None else "", ux_file=self._ux_file_in_graph,
                                 classes_read=self.classes_read)
        canvas = ClaudeDesignStoryMap(setup).drawn_from_graph()
        canvas.sources = self.sources(canvas)
        return canvas

    def sources(self, canvas: ClaudeDesignStoryMap) -> Dict[str, str]:
        """Where each story (``Story``) and scenario (``source_key``) of canvas, drawn from the graph, starts in its
        scenario file, as an absolute ``path:line``, each from its node (``StoryCanvasGraph.place_of``): a scenario at its
        own heading or call, a story at the heading or story call that names it."""
        found: Dict[str, str] = {}
        for story in canvas.descendants.stories():
            for scenario in story.scenarios:
                place = canvas.story_graph.place_of(scenario)
                if place:
                    found[source_key(story, scenario)] = place
            place = canvas.story_graph.place_of(story)
            if place:
                found[story.name] = place
        return found

    def _build_fixtures(self, story_paths: List[str], out_file: Path) -> None:
        try:
            self.fixtures.build(story_paths, out_file)
        except FixturesNotBuilt:
            raise
        except Exception as failed:
            detail = getattr(failed, "stderr", None) or str(failed)
            raise FixturesNotBuilt(
                f"The canvas fixtures bundle ({out_file}) could not be built, so the story canvas is not rendered:\n"
                f"{type(failed).__name__}: {str(detail).strip()}") from failed

    @property
    def _ux_map_file(self) -> Path:
        return self.ux_root / UX_MAP_FILE

    @property
    def _ux_file_in_graph(self) -> str:
        """ux.json as the graph names its file: from the UX practice's root."""
        ux = self.graph.practices.named("ux").reading.in_graph
        root = Path(ux.source_root) if ux.source_root else self.ux_root
        try:
            return self._ux_map_file.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return self._ux_map_file.name

    def ux_map(self) -> UxMap:
        """The UX map ux.json in the UX root holds, as the session's graph reads it: the map the UX reading keeps of the
        file, read again once it was written since (``UxReading.maps``), or, for a map kept as the graph's slice, which
        no format reads as a map, the map followed from its nodes on the graph. Stops with *UxMapNotFound* when there
        is no ux.json and *UxMapUnreadable* when it is not a UX map's JSON, each naming the file."""
        file = self._ux_map_file
        if not file.is_file():
            raise UxMapNotFound(f"{file} is not there: the story canvas draws each story's screen from the UX map. Generate the UX "
                                "practice's map first, then render again.")
        reading = self.graph.practices.named("ux").reading
        try:
            held = reading.maps.of(self._ux_file_in_graph)
        except reading.not_a_map_failures as unreadable:
            raise UxMapUnreadable(f"{file} is not a UX map's JSON ({unreadable}); mend it, then render again.") from unreadable
        return held if held is not None else UxGraphSlice(self.graph).ux_map_of(self._ux_file_in_graph)

    def _why_no_screen(self, ux_map: UxMap) -> str:
        """What the UX map lacks to draw a screen: screens, something to draw them with, or a state to place them at."""
        if not ux_map.screens:
            return "it holds no screen. Generate the UX map's screens, each linked to the stories it shows."
        if not ux_map.prototype_screen and not any(screen.view for screen in ux_map.screens):
            return ("it names no prototype_screen to draw a story's screen with, and no screen names a view of its "
                    "production_views to mount. Name them on the map as templates/claude_artifact/mockup.json does.")
        return "no screen keeps a state its stories' steps place it at. Give each screen its state, or an interaction's pair its state."

    def _check_on_ux_map(self, screens: Mapping[str, StoryScreen], ux_map: UxMap) -> None:
        slugs = {screen.slug for screen in ux_map.screens}
        missing = [slug for slug in screens if slug not in slugs]
        if missing:
            raise ScreenNotOnUxMap(f"The UX map holds no screen for {', '.join(missing)}; add the screen to ux.json first.")

    def _write_screens(self, screens: Mapping[str, StoryScreen], project: Path, ux_map: UxMap, step_paths: StepPaths) -> List[Path]:
        """Copy the files each screen's markup needs, once for each markup, with the brand's tokens line of each copied
        page written from the theme's tokens file (``_brand``), its step paths line from the UX map's interactions
        (step_paths), and the options of each enum prop a ported component declares written from what its screens hand
        it (``_enums_written``), then write each screen into the version and name it as its UX-map screen's prototype
        (``_name_prototypes``); the files written."""
        if not screens:
            return []
        copied = []
        written: List[Path] = []
        brand = self._brand(ux_map)
        script_lines = [line for line in (brand, step_paths) if line is not None]
        markups = [markup for screen in screens.values() for markup in (screen.markup, *([screen.beside.markup] if screen.beside else []))]
        for markup in markups:
            if markup not in copied:
                copies = markup.copy_files(project)
                for line in script_lines:
                    line.write_into(copies)
                written += copies
                self._enums_written(markup, screens, project)
                ScreenSources(project).record(markup.sources(), self.project_root, bundled=markup.bundled())
                copied.append(markup)
        folder = project / SCREENS_FOLDER
        for slug, screen in screens.items():
            written.append(CanvasFile(folder / f"{slug}.dc.html").write_text(screen.html))
        self._name_prototypes(screens, ux_map)
        return written

    def _brand(self, ux_map: UxMap) -> Optional[BrandTokens]:
        """The brand's named colours each copied page's tokens line is written from: the tokens file the UX map names
        (its ``theme_tokens``, from the map's folder) and the practices' colours; none when the map names no tokens file
        or names one that is not there, which the ``colours-from-the-theme`` rule reports."""
        stylesheet = self.ux_root / ux_map.theme_tokens if ux_map.theme_tokens else None
        if stylesheet is None or not stylesheet.is_file():
            return None
        return BrandTokens.from_theme(stylesheet)

    @staticmethod
    def _enums_written(markup: object, screens: Mapping[str, StoryScreen], project: Path) -> None:
        """Write, in the copy of markup's component, the options of each enum prop it declares from the positions and
        step group states of the screens drawn with it (*EnumProps*), so its act list never goes stale; nothing for
        markup that is no ported component."""
        if not isinstance(markup, PortedCanvasMarkup):
            return
        copy = project / SCREENS_FOLDER / f"{markup.component}.dc.html"
        if not copy.is_file():
            return
        drawn = [screen for screen in screens.values() if markup in (screen.markup, *([screen.beside.markup] if screen.beside else []))]
        given = [state for screen in drawn for states in (*screen.positions.values(), *screen.step_group_states.values()) for state in states]
        text = copy.read_text(encoding="utf-8")
        filled = EnumProps(text).filled(given)
        if filled != text:
            CanvasFile(copy).write_text(filled)

    @staticmethod
    def _pages_dropped(project: Path, kept: Sequence[Path]) -> List[str]:
        """Take out each page of the version's screens and context folders this render did not write, such as the page
        of a screen taken off the UX map, which would otherwise stay on the canvas as it was last drawn; the paths taken
        out, from the project folder, sorted. A page is kept when this render wrote it, or wrote a folder holding it."""
        written = {path.resolve() for path in kept}
        dropped = []
        for folder in (SCREENS_FOLDER, ClaudeDesignStoryMap.context_folder):
            for page in sorted((project / folder).glob("*.dc.html")) if (project / folder).is_dir() else []:
                held = page.resolve()
                if held not in written and not written.intersection(held.parents):
                    page.unlink()
                    dropped.append(f"{folder}/{page.name}")
        return sorted(dropped)

    def _copy_screenshots(self, ux_map: UxMap, project: Path) -> None:
        """Copy each screenshot the UX map names that is kept beside ux.json, under the path the map gives it, into the
        version at that path, so the version carries the image its thumbnail shows (``each-version-carries-its-files``)."""
        root = self.ux_root.resolve()
        for screen in ux_map.screens:
            source = (root / screen.image).resolve() if screen.image else None
            if source is not None and source.is_file() and root in source.parents:
                CanvasFile(project / screen.image).copy_from(source)

    def _links_lost(self) -> List[str]:
        """What writing ux.json back as the graph's slice would lose, said before anything is written
        (``UxGraphSlice.links_lost``); none for a nested map, which its own format writes keeping every field it holds."""
        if self.graph.practices.named("ux").reading.maps.of(self._ux_file_in_graph) is not None:
            return []
        return UxGraphSlice(self.graph).links_lost(self._ux_file_in_graph, text_at(self._ux_map_file))

    def _name_prototypes(self, screens: Mapping[str, StoryScreen], ux_map: UxMap) -> None:
        """Name each screen written as its UX-map screen's prototype, on ux_map and in ux.json: a map kept as the
        graph's slice on the screen's node, written back as the slice; a nested map written by its own format, keeping
        every other field it holds."""
        for screen in ux_map.screens:
            if screen.slug in screens:
                screen.prototype = f"{SCREENS_FOLDER}/{screen.slug}.dc.html"
        if self.graph.practices.named("ux").reading.maps.of(self._ux_file_in_graph) is not None:
            CanvasFile(self._ux_map_file).write_text(ux_map.save())
            return
        for node in self._ux_map_screens():
            slug = str(node.get_fact("slug") or node.name)
            if slug in screens:
                node.set_fact("prototype", f"{SCREENS_FOLDER}/{slug}.dc.html")
        CanvasFile(self._ux_map_file).write_text(UxGraphSlice(self.graph).text_of(self._ux_file_in_graph))


@dataclass
class _ScreenPositions:
    """The positions one screen keeps on a drawn story canvas, for each scenario that keeps a state on it
    (``ProjectStoryCanvas.positions_on``): places reads the state each step keeps on the screen."""

    places: ShownPlaces
    canvas: ClaudeDesignStoryMap
    screen: Node

    @cached_property
    def own(self) -> dict:
        """The screen's own state, which the first group without a state of its own keeps."""
        return self.places.state_of_screen(self.screen)

    def of_scenarios(self) -> Dict[str, List[dict]]:
        """Each scenario's positions, one per step group, each group without a state of its own at the state of the
        group before it (``_filled``), kept as *states_of_scenarios* keeps them."""
        return {key: self._filled(kept) for key, kept in self.states_of_scenarios.items()}

    @cached_property
    def states_of_scenarios(self) -> Dict[str, List[Optional[dict]]]:
        """Each step group's own state, none for a group that keeps none of its own, such as a group of Givens alone,
        for each scenario of which a group keeps one: by the scenario's path, then for each example row whose states
        differ from the outline's, by the outline's path and the row's place among its examples. A screen hands its
        markup the states the scenario's groups reach, in order (``states``)."""
        found: Dict[str, List[Optional[dict]]] = {}
        for story in self.canvas.descendants.stories():
            for scenario in story.scenarios:
                found.update(self._of_scenario(story, scenario))
        return found

    def _of_scenario(self, story: Story, scenario: Scenario) -> Dict[str, List[Optional[dict]]]:
        groups = self.canvas.step_groups_of(story, scenario)
        path = self.canvas.story_graph.path_of(scenario)
        outline = [self._state_of_group(group) for group in groups]
        found = {path: outline} if any(state is not None for state in outline) else {}
        for place, row in enumerate(scenario.examples.values()):
            node = self.canvas.story_graph.node_of(row)
            kept = [self._state_of_group(group, node) for group in groups]
            if any(state is not None for state in kept) and (path not in found or self._filled(kept) != self._filled(outline)):
                found[f"{path}/{place}"] = kept
        return found

    def _filled(self, kept: List[Optional[dict]]) -> List[dict]:
        """kept, each group without a state of its own at the state of the group before it, the first at the screen's
        own."""
        filled: List[dict] = []
        for state in kept:
            filled.append(state if state is not None else (filled[-1] if filled else self.own))
        return filled

    def _state_of_group(self, group: list, example: Optional[Node] = None) -> Optional[dict]:
        """The state the group's last step that keeps one keeps on the screen, for example when one is given."""
        for node in reversed(self.canvas.story_graph.nodes_of(group)):
            state = self.places.state_at(node, self.screen, example)
            if state is not None:
                return state
        return None
