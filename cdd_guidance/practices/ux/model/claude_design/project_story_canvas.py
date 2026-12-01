"""One project's story canvas, rendered in one call: what the UX practice's mockup fidelity runs in the claude_design
format.

``ProjectStoryCanvas(project_root, ux_root, stories_root, graph, fixtures, scope).render(screens)``:

1. reads the story map from the session's knowledge graph (*StoryCanvasGraph*), its Stories nodes with the screens each
   is shown on, the classes its steps name and invoke and the examples they observe, and the UX map
   (``<ux root>/ux.json``), stopping with *UxMapNotFound* or *UxMapUnreadable*, naming the file, when it is missing
   or is not a JSON object;
2. takes the working version of the UX root's design canvas (``CanvasVersions.working()``), the latest while it is
   unpublished, else a new one copied from it, or the latest itself when ``versions.json`` keeps one canvas
   (``"keep_one": true``);
3. builds the active pattern's fixtures bundle into ``project/fixtures/canvas-fixtures.js``, and stops with
   *FixturesNotBuilt*, rendering nothing, when it cannot be built (``stop-when-fixtures-fail``);
4. copies the files each screen's markup source names (*ScreenFiles*: a ported canvas's component and the scripts
   and stylesheets it loads) into ``project/``, recording where each comes from (*ScreenSources*,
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
import json
import sys
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Protocol, Sequence, TextIO

from cdd_guidance.practices.stories.model.story_map import StoryMap
from cdd_guidance.practices.stories.model.story_map_files import story_line
from cdd_guidance.practices.ux.model.claude_design.screen_sources import FIXTURES, ScreenSources
from cdd_guidance.practices.ux.model.claude_design.screen_walk import StoryCanvasWalk
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap, StoryCanvasSetup, source_key
from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import StoryCanvasGraph
from cdd_guidance.practices.ux.model.claude_design.story_screen import StoryScreen
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.design_canvas.versions import CanvasVersion, CanvasVersions
from harness.graph.graph import Graph

FIXTURES_FILE = "fixtures/canvas-fixtures.js"
SCREENS_FOLDER = "screens"
UX_MAP_FILE = "ux.json"
WALK_FILE = "walk.md"


def _story_place(files: List[Path], name: str) -> str:
    """``path:line`` of the first line of files that names the story called name, else the first file's first line."""
    for file in dict.fromkeys(files):
        line = story_line(file.read_text(encoding="utf-8"), name)
        if line:
            return f"{file.as_posix()}:{line}"
    return f"{files[0].as_posix()}:1"


class CanvasFixtures(Protocol):
    """What builds a pattern's fixtures bundle: every story's scenarios, run through the real domain, in one script."""

    def check(self) -> None:
        """Stop with *FixturesNotBuilt*, saying what is missing, when the bundle cannot be built; nothing otherwise. It
        reads no story and no graph, so a render that is going to stop stops before it reads them."""

    def build(self, story_names: Sequence[str], out_file: Path) -> Path: ...


class FixturesNotBuilt(RuntimeError):
    """The fixtures bundle could not be built, so the canvas is not rendered: screens drawn without it would show
    whatever an agent typed in, not what the stories hold (``stop-when-fixtures-fail``)."""


class ScreenNotOnUxMap(ValueError):
    """A prototype screen was handed for a slug the UX map holds no screen for, so no story would show it."""


class ProjectRootNotAbsolute(ValueError):
    """The project's root is a relative path: the pattern's fixtures builder, made from the same root, starts its build
    in that folder with paths relative to the caller's, and would look for its script at a doubled path."""


class UxMapNotFound(FileNotFoundError):
    """The UX practice's root holds no ux.json, the UX map that names each story's screen."""


class UxMapUnreadable(ValueError):
    """The UX practice's ux.json is there but is not a UX map's JSON."""


class NoCanvasFixtures:
    """The fixtures builder of a session that overlays no pattern able to build canvas fixtures: building stops."""

    def __init__(self, overlays: Sequence[str]) -> None:
        self.overlays = list(overlays)

    def check(self) -> None:
        chosen = ", ".join(self.overlays) or "none"
        raise FixturesNotBuilt(
            f"No pattern the session overlays builds canvas fixtures (overlays: {chosen}). Overlay the project's stack "
            "pattern, such as lern_domain_driven, so the screens draw each scenario's fixture through the real domain.")

    def build(self, story_names: Sequence[str], out_file: Path) -> Path:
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
    screens, saved at ``walk_file``, and the UX map it drew the screens from."""

    version: CanvasVersion
    files: list
    walk: WalkReport
    walk_file: Path
    ux_map: UxMap

    @property
    def changed(self) -> List[str]:
        """The files of the version's project folder that differ from its last publish, the ones to publish."""
        return self.version.changed_files()

    def summary(self) -> str:
        """The render in a few lines: where it went, the walk's misses and the warnings its screens gave, and how to publish it: a version published
        before gets exactly the files that changed since, after its live canvas.json is read for people's edits; a new
        one is published whole under the version's own title (``CanvasVersion.title``, such as
        ``ux-mockup.version-7``)."""
        lines = [f"Rendered {len(self.files)} canvas files into {self.version.folder}.",
                 f"Walk: {self.walk_file} ({len(self.walk.misses)} value(s) the screens leave out or action(s) that leave the screen as it was)."]
        lines += [f"  - {miss}" for miss in self.walk.misses]
        if not self.ux_map.screens:
            lines.append("The UX map links no screen to a story, so the story map shows no thumbnails and the explorer plays no "
                         "screens: generate the UX map's screens, or link each story to its screen in ux.json, then render again.")
        if self.walk.warnings:
            lines.append(f"The screens gave {len(self.walk.warnings)} warning(s) while the walk rendered them, which often name why a screen "
                         "draws no data, such as a story the fixtures bundle could not load because it has no shared story:")
            lines += [f"  - {warning}" for warning in self.walk.warnings]
        if self.walk.differences:
            lines.append(f"Production views beside their prototypes: {len(self.walk.differences)} step(s) where the text differs (see {self.walk_file}).")
            lines += [f"  - {difference.line}" for difference in self.walk.differences]
        if self.version.link is not None:
            changed = self.changed
            lines.append(f"Publish the {len(changed)} file(s) that changed since the last publish to {self.version.link}, the canvas this "
                         f"project keeps updating in place: first read that canvas's live canvas.json for edits people made there, "
                         f"then publish exactly these and record the link again with version.publish_at:")
            lines += [f"  - project/{path}" for path in changed]
        else:
            lines.append(f"Publish it as a new canvas titled exactly {self.version.title!r} and keep its link with version.publish_at.")
        return "\n".join(lines)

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

    def __post_init__(self) -> None:
        if not self.project_root.is_absolute():
            raise ProjectRootNotAbsolute(
                f"The project's root {self.project_root} is relative; give the story canvas and the pattern's fixtures builder the "
                f"absolute root ({self.project_root.resolve()}), such as Path(...).resolve().")

    def render(self, screens: Optional[Mapping[str, StoryScreen]] = None) -> RenderedStoryCanvas:
        """Render the canvas into the working version, with screens, by UX-map slug, written beside the screens already
        there. Stops with *FixturesNotBuilt* before anything is read or rendered when the fixtures cannot be built."""
        self.fixtures.check()
        screens = {slug: self._themed(screen) for slug, screen in (screens or {}).items()}
        story_map = self.story_graph.drawn_on(StoryMap())
        ux_document = self._ux_document()
        self._check_on_ux_map(screens, ux_document)
        version = CanvasVersions.in_practice_root(self.ux_root, self.scope).working()
        project = version.folder / "project"
        self._build_fixtures(story_map, project / FIXTURES_FILE)
        ScreenSources(project).record({FIXTURES_FILE: self.stories_root}, self.project_root, FIXTURES)
        self._write_screens(screens, project, ux_document)
        ux_map = JsonUxMap().parse(ux_document)
        written = self.drawn(ux_map, version).files()
        for path, text in written.items():
            target = version.folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        beside = {slug: screen.beside.html for slug, screen in screens.items() if screen.beside is not None}
        report = self.walk_type(version).walk(story_map, beside)
        walk_file = report.write(version.folder / WALK_FILE)
        return RenderedStoryCanvas(version, sorted(written), report, Path(walk_file), ux_map)

    @cached_property
    def story_graph(self) -> StoryCanvasGraph:
        """The story map of the knowledge graph this canvas draws, with the screens, class cards and examples its parts
        open, read once for every drawing of this render."""
        return StoryCanvasGraph(self.graph)

    def _themed(self, screen: StoryScreen) -> StoryScreen:
        """screen, and the prototype it stands beside, in the canvas's theme."""
        if not self.theme:
            return screen
        beside = dataclasses.replace(screen.beside, theme=self.theme) if screen.beside is not None else None
        return dataclasses.replace(screen, theme=self.theme, beside=beside)

    def drawn(self, ux_map: UxMap, version: Optional[CanvasVersion] = None) -> ClaudeDesignStoryMap:
        """The story canvas of the graph's story map with the screens of ux_map, drawn into version when one is given,
        with each story's and scenario's place for the explorer's open request (``sources``)."""
        setup = StoryCanvasSetup(self.story_graph, workspace=str(version.folder) if version is not None else None, ux_map=ux_map,
                                 title=version.title if version is not None else "")
        canvas = ClaudeDesignStoryMap(setup).drawn_from_graph()
        canvas.sources = self.sources(canvas)
        return canvas

    def sources(self, canvas: ClaudeDesignStoryMap) -> Dict[str, str]:
        """Where each story (``Story``) and scenario (``source_key``) of canvas, drawn from the graph, starts in its
        scenario file, as an absolute ``path:line``: a scenario where its node is written, at its own heading or call; a
        story at the line that names it in the first of its scenarios' files that names it, else at the first line of its
        first scenario's file."""
        found: Dict[str, str] = {}
        for story in canvas.descendants.stories():
            files = []
            for scenario in story.scenarios:
                place = canvas.story_graph.place_of(scenario)
                if not place:
                    continue
                found[source_key(story, scenario)] = place
                files.append(Path(place.rsplit(":", 1)[0]))
            if files:
                found[story.name] = _story_place(files, story.name)
        return found

    def _build_fixtures(self, story_map: StoryMap, out_file: Path) -> None:
        stories = [story.name for story in story_map.descendants.stories()]
        try:
            self.fixtures.build(stories, out_file)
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

    def _ux_document(self) -> dict:
        """The UX map as ux.json holds it. Stops with *UxMapNotFound* when there is none and *UxMapUnreadable* when it is
        not a JSON object, each naming the file."""
        file = self._ux_map_file
        if not file.is_file():
            raise UxMapNotFound(f"{file} is not there: the story canvas draws each story's screen from the UX map. Generate the UX "
                                "practice's map first, or write a ux.json holding {} to draw the story map with no screens.")
        try:
            document = json.loads(file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as unreadable:
            raise UxMapUnreadable(f"{file} is not a UX map's JSON ({unreadable}); mend it, then render again.") from unreadable
        if not isinstance(document, dict):
            raise UxMapUnreadable(f"{file} holds no UX map: its JSON is not an object; mend it, then render again.")
        return document

    @staticmethod
    def _check_on_ux_map(screens: Mapping[str, StoryScreen], ux_document: dict) -> None:
        slugs = {record.get("slug") or record.get("name") for record in ux_document.get("screens", [])}
        missing = [slug for slug in screens if slug not in slugs]
        if missing:
            raise ScreenNotOnUxMap(f"The UX map holds no screen for {', '.join(missing)}; add the screen to ux.json first.")

    def _write_screens(self, screens: Mapping[str, StoryScreen], project: Path, ux_document: dict) -> None:
        """Copy the files each screen's markup needs, once for each markup, then write each screen into the version
        and name it as its UX-map screen's prototype, keeping every other field ux.json holds."""
        if not screens:
            return
        copied = []
        markups = [markup for screen in screens.values() for markup in (screen.markup, *([screen.beside.markup] if screen.beside else []))]
        for markup in markups:
            if markup not in copied:
                markup.copy_files(project)
                ScreenSources(project).record(markup.sources(), self.project_root)
                copied.append(markup)
        folder = project / SCREENS_FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        for slug, screen in screens.items():
            (folder / f"{slug}.dc.html").write_text(screen.html, encoding="utf-8")
        for record in ux_document.get("screens", []):
            slug = record.get("slug") or record.get("name")
            if slug in screens:
                record["prototype"] = f"{SCREENS_FOLDER}/{slug}.dc.html"
        self._ux_map_file.write_text(json.dumps(ux_document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
