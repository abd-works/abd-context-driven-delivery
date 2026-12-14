"""Claude Design story map: a canvas with the story map on one page and the screens on another.

The story map page holds one artboard: epic and sub-epic bars, actors, stories, and under each
story the thumbnail of its main screen. The screens page holds the story explorer and the
prototype screens. The canvas itself (pages, boards, canvas.json) is ``harness.design_canvas``;
render returns its files as JSON: ``{"project/<path>": "<file text>"}``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, Iterable, List, Optional
from urllib.parse import quote, urlencode

from harness.design_canvas.canvas import Artboard, DesignCanvas, Place, artboard_stem, text_on_canvas
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import GRAPH_SCRIPT, CanvasGraph
from cdd_guidance.practices.ux.model.claude_design.example_tables import ExampleTables
from cdd_guidance.practices.ux.model.claude_design.look import ACCENT_SOFT, BACKGROUND, BORDER, DIM, FONTS, LOOK, MUTED, SURFACE, TEXT
from cdd_guidance.practices.ux.model.claude_design.nodes import ClaudeDesignUxMap
from cdd_guidance.practices.ux.model.claude_design.screen_artboard import ScreenArtboard
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.annotations.name import Name
from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR, StoryTree

from cdd_guidance.practices.stories.model.diagram_story_map import (
    DiagramEpic,
    DiagramStory,
    DiagramStoryMap,
)
from cdd_guidance.practices.stories.model.story_map import Background, Scenario, Step, Story, StoryNode
from cdd_guidance.practices.ux.model.nodes import Screen

if TYPE_CHECKING:
    from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import StoryCanvasGraph
    from harness.graph.graph import Node

_EXPLORER_TEMPLATE = Path(__file__).with_name("explorer.dc.html")
# What the explorer says under its buttons while the graph holds only Stories and UX, so a reader knows why no step opens
# a class: the canvas is rendered again with them once the rest of the graph is read.
EXPLORER_CLASSES_STILL_READ = "Classes are still being read: this canvas is rendered again with them shortly."
_CLASSES_NOTICE = (f'<div class="sm-reading" style="padding: 6px 12px; border-bottom: 1px solid {BORDER}; color: {MUTED}; '
                   f'font-size: 12px">{EXPLORER_CLASSES_STILL_READ}</div>')
_FNV_OFFSET = 0xCBF29CE484222325
_FNV_PRIME = 0x100000001B3
_SIXTY_FOUR_BITS = (1 << 64) - 1
_BASE_36 = "0123456789abcdefghijklmnopqrstuvwxyz"


@dataclass(frozen=True)
class NodeLink:
    """A link from outside a story canvas, such as a decision on the prompt queue, to one node of its story explorer:
    a story, a scenario or a step, by its path. Claude Design passes a name of at most 128 characters on to the canvas,
    and a step's path often runs longer, so the link names the node by its key: the 64-bit FNV-1a hash of its path's
    UTF-8 bytes in base 36, which the explorer works out for each of its nodes too (``nodeKey`` in explorer.dc.html)."""
    path: str

    @property
    def name(self) -> str:
        """The address's name, ``node~`` and the node's key."""
        key = _FNV_OFFSET
        for byte in self.path.encode("utf-8"):
            key = ((key ^ byte) * _FNV_PRIME) & _SIXTY_FOUR_BITS
        digits = ""
        while key:
            key, digit = divmod(key, 36)
            digits = _BASE_36[digit] + digits
        return f"node~{digits or '0'}"

    def on(self, canvas_url: str) -> str:
        """The link to the node on the canvas at canvas_url."""
        return f"{canvas_url}#{self.name}"
# How far the context panel sets a sub-epic in for each level it is nested, in pixels.
_SUB_EPIC_INDENT = 12
_CONTEXT_PANEL_STYLE = (
    f"body{{margin:0;background:{BACKGROUND}}}"
    f".cx-epic,.cx-sub{{font:600 11px/1.6 'JetBrains Mono',ui-monospace,monospace;text-transform:uppercase;letter-spacing:.08em;color:{DIM};padding:4px 0}}"
    ".cx-sub{padding-left:12px}"
    f".cx-story{{font:500 13px/1.6 'Inter',system-ui,sans-serif;color:{DIM};padding:2px 0 2px 24px}}"
    f".cx-story.cx-on{{color:{TEXT};font-weight:600;box-shadow:inset 3px 0 0 {LOOK['epic']['color']};margin-top:6px}}"
    f".cx-scenario{{font:600 13px/1.6 'Inter',system-ui,sans-serif;color:{ACCENT_SOFT};padding:6px 0 0 36px}}"
    f".cx-steps{{font:400 12px/1.5 'JetBrains Mono',ui-monospace,monospace;color:{MUTED};white-space:pre-wrap;padding:2px 0 4px 48px}}"
)
"""The context panel's look: the hierarchy greyed, and the stories the screen serves picked out."""


class ClaudeDesignStory(DiagramStory):
    """A story column: its actor and card in the header, then one thumbnail per screen its steps show."""

    width_px = 160
    gap_px = 20
    actor_px = 40
    actor_gap_px = 10
    card_px = 70
    thumb_px = 112
    thumb_gap_px = 16

    def header_cells(self, left: int, top: int, href: str = "") -> List[str]:
        actor = (self.actors or ["Customer"])[0]
        person = (f'<svg width="10" height="14" viewBox="0 0 14 20" aria-hidden="true" style="fill: none; stroke: {MUTED}; '
                  'stroke-width: 1.5"><circle cx="7" cy="3.5" r="2.5"></circle><path d="M7 6v7M1 9h12M7 13l-5 6M7 13l5 6"></path></svg>')
        story = Place(left, top + self.actor_px + self.actor_gap_px, self.width_px, self.card_px)
        return [
            Place(left, top, self.width_px, self.actor_px).card(LOOK["actor"], actor, icon=person),
            story.linked_card(LOOK["story"], self.name, href) if href else story.card(LOOK["story"], self.name),
        ]

    def shown_screens(self, screens: List) -> List[tuple]:
        """Each (scenario, step, screen) this story's steps are shown on, in scenario order, then each screen that
        shows one of its scenarios as (scenario, its first step, screen), then each screen that shows the story itself
        as (None, None, screen); once per screen image."""
        seen: set = set()
        found: List[tuple] = []
        for scenario, step, screen in self._served_screens(screens):
            marker = screen.image or screen.name
            if marker not in seen:
                seen.add(marker)
                found.append((scenario, step, screen))
        return found

    def is_shown_on(self, screen: Screen, screens: List) -> bool:
        """True when screen, one of screens, shows this story, one of its scenarios, or one of their steps."""
        return any(found is screen for _, _, found in self._served_screens(screens))

    def _served_screens(self, screens: List) -> Iterable[tuple]:
        canvas = self.story_map
        yield from self._step_screens(canvas)
        for scenario in [*self.backgrounds, *self.scenarios]:
            steps = _steps_of(scenario)
            for screen in canvas.shown_on(scenario):
                yield scenario, (steps[0] if steps else None), screen
        for screen in canvas.shown_on(self):
            yield None, None, screen

    def _step_screens(self, canvas: "ClaudeDesignStoryMap") -> Iterable[tuple]:
        for scenario in [*self.backgrounds, *self.scenarios]:
            for step in _steps_of(scenario):
                for screen in canvas.shown_on(step):
                    yield scenario, step, screen


class ClaudeDesignEpic(DiagramEpic):
    """An epic or sub-epic: its bars over its stories' columns, at the drawio's own scale."""

    story_class = ClaudeDesignStory
    bar_height = 60
    sub_bar_height = 70
    bar_gap = 20

    def column_width(self) -> int:
        count = max(len(self.stories), 1)
        return count * ClaudeDesignStory.width_px + (count - 1) * ClaudeDesignStory.gap_px

    def header_parts(self, left: int, opens: Callable[["ClaudeDesignStory"], str]) -> List[str]:
        """The sub-epic bar and each story's actor and card, from *left* on the story map, each card linking where *opens*
        says its story opens. The epic bar spans its sub-epics; the map draws it."""
        width = self.column_width()
        top = self.top_epic
        parts: List[str] = []
        if self is not top:
            parts.append(Place(left, self.bar_height + self.bar_gap, width, self.sub_bar_height).card(LOOK["sub_epic"], self.name))
        for index, story in enumerate(self.stories):
            parts.extend(story.header_cells(left + index * (ClaudeDesignStory.width_px + ClaudeDesignStory.gap_px), self.story_top, opens(story)))
        return parts

    story_top = bar_height + bar_gap + sub_bar_height + bar_gap
    """Where the story actors and cards start: under the epic bar and the sub-epic bar."""
    header_height = story_top + ClaudeDesignStory.actor_px + ClaudeDesignStory.actor_gap_px + ClaudeDesignStory.card_px
    """Where the bars, actors, and cards end and the thumbnails begin."""


def source_key(story: "Story", scenario: "Scenario | Background") -> str:
    """The key a canvas's ``sources`` hold scenario's location under: ``Story › Scenario``, and for each later scenario
    of story with the same name, such as one a shared story file and its screen spec both write, that key with its
    place among them (``#2``), so each is opened in the file that writes it."""
    same_named = [own for own in story.scenarios if own.name == scenario.name]
    place = next((at for at, own in enumerate(same_named, start=1) if own is scenario), 1)
    key = StoryTree.key_of(scenario)
    return key if place == 1 else f"{key} #{place}"


@dataclass
class StoryCanvasSetup:
    """What a story canvas is drawn with: *story_graph*, the knowledge graph's story map the canvas is drawn from
    (*StoryCanvasGraph*), which says which screens show each story, scenario and step, and which class cards and example
    tables its steps open; the canvas root (``workspace``), whose ``project`` folder holds what people already made on
    the canvas; the UX map whose screens it shows, the one the caller holds; where each story (``Story``) and scenario
    (``Story › Scenario``) sits in the story code (``sources``, its ``path:line``), which the explorer offers to copy as
    an "open in the file viewer" request; and the canvas's *title*, the name its version is published under
    (``ux-mockup``), so the canvas names itself as its file does."""

    story_graph: "StoryCanvasGraph"
    workspace: Optional[str] = None
    ux_map: Optional[UxMap] = None
    sources: Optional[Dict[str, str]] = None
    title: str = ""
    # The file the UX map was read from, named from the UX practice's root, whose nodes the canvas's graph carries;
    # none carries every UX map the graph holds.
    ux_file: Optional[str] = None
    # Whether the graph held the classes the steps name; the explorer says they are still being read when it did not.
    classes_read: bool = True

    def __post_init__(self) -> None:
        self.sources = dict(self.sources or {})

    @property
    def project(self) -> Optional[Path]:
        """The workspace's ``project`` folder, which holds what people already made on the canvas; none without one."""
        return Path(self.workspace) / "project" if self.workspace else None


class ClaudeDesignStoryMap(DiagramStoryMap):
    """Claude Design canvas I/O. IS the format-typed tree root, drawn from the knowledge graph; files writes the canvas."""

    epic_class = ClaudeDesignEpic
    story_map_page = "story-map"
    screens_page = ClaudeDesignUxMap.page
    screens_folder = ClaudeDesignUxMap.folder
    sub_epic_gap = 40
    thumbs_gap = 24
    margin = 24
    screens_per_story = 1
    blank_image_bytes = 10000
    explorer_width = 1880
    explorer_height = 948

    def __init__(self, setup: StoryCanvasSetup) -> None:
        """A canvas drawn with what setup gives it; the canvas keeps setup's UX map as a Claude Design map, which places
        the screens."""
        super().__init__()
        self.story_graph = setup.story_graph
        self.screen_map = self._screen_map(setup.ux_map)
        self.sources = dict(setup.sources)
        self.ux_file = setup.ux_file
        self.classes_read = setup.classes_read
        self.canvas = DesignCanvas(setup.title or "Story Map", setup.project)

    def drawn_from_graph(self) -> "ClaudeDesignStoryMap":
        """This canvas holding the story map of the knowledge graph its setup names (``StoryCanvasSetup.story_graph``), drawn
        from the graph's Stories nodes, so every screen, class card and example it shows comes from the graph's edges."""
        return self.story_graph.drawn_on(self)

    def pair_ends_on(self, step: StoryNode) -> List[Screen]:
        """The screens of the canvas's UX map with an interaction whose When→Then pair ends on step."""
        return self.story_graph.pair_ends_on(step, self.screen_map.screens)

    def shown_on(self, node: StoryNode) -> List[Screen]:
        """The screens of the canvas's UX map a step, scenario or story is shown on: its ``shownOn`` edges on the
        knowledge graph the canvas is drawn from."""
        return self.story_graph.shown_on(node, self.screen_map.screens)

    # -- canvas ---------------------------------------------------------------------------

    def files(self) -> Dict[str, str]:
        """Every file of the canvas, and the knowledge graph it carries (``canvas_graph.py``), which the explorer reads
        each class's card and examples from."""
        return {**self.drawn.files(), f"project/{GRAPH_SCRIPT}": self.canvas_graph.script()}

    @cached_property
    def canvas_graph(self) -> CanvasGraph:
        """The graph this canvas carries in its folder, with each class's card and examples table on its node."""
        story_graph = self.story_graph
        return CanvasGraph(story_graph.graph, self.ux_file, story_graph.class_cards.shown(), story_graph.example_tables.shown(), story_graph.stories_in_scope)

    @cached_property
    def drawn(self) -> DesignCanvas:
        """The canvas with this map drawn on it, drawn once. One story-map artboard holds every bar, card and
        thumbnail: one Play, one live page to draw."""
        canvas = self.canvas
        canvas.add_page(self.story_map_page, "Story map")
        canvas.add_page(self.screens_page, "Story explorer")
        for page in self.screen_map.pages(self._screen_files(), reserved=2):
            canvas.add_page(page["id"], page["name"])
        story_map = self._story_map()
        canvas.add(story_map, {"x": 0, "y": 0, "w": story_map.width, "h": story_map.height, "page": self.story_map_page,
                               "title": "Story map", "is_interactive": True, "expand": "fill"})
        canvas.place(f"{self.screens_folder}/explorer.dc.html", {"x": 0, "y": 0, "w": self.explorer_width, "h": self.explorer_height, "page": self.screens_page,
                                                                 "title": "Story explorer", "is_interactive": True, "expand": "fill"}, self._explorer())
        canvas.launch_in_play(f"{self.screens_folder}/explorer.dc.html")
        for name, board in self.screen_map.boards(self._screen_files(), reserved=2, sizes=self._screen_sizes()).items():
            canvas.place(name, board)
            self._add_context_panel(name)
        return canvas

    context_folder = "context"
    context_width = 560
    context_gap = 80
    """The space between a screen and the story panel beside it."""

    def _add_context_panel(self, name: str) -> None:
        """Beside the screen artboard name, on its page, the panel of the stories it serves; none when it serves none."""
        focus = self._stories_shown_on(name)
        if not focus:
            return
        board = self.canvas.placed(name)
        self.canvas.add(self._context_panel(focus, board["h"], f"{self.context_folder}/{artboard_stem(name)}.dc.html"),
                        {"x": board["x"] + board["w"] + self.context_gap, "y": board["y"], "w": self.context_width, "h": board["h"], "page": board["page"], "title": "Stories"})

    def _stories_shown_on(self, name: str) -> List[ClaudeDesignStory]:
        """The stories whose screen is this artboard: each story that a screen prototyping it shows, whether the screen
        names the story, one of its scenarios, or one of their steps."""
        screens = self.screen_map.screens
        prototyping = [screen for screen in screens if screen.prototype and self.screen_map.artboard_of(screen) == name]
        return [story for story in self.descendants.stories() if any(story.is_shown_on(screen, screens) for screen in prototyping)]

    def _context_panel(self, focus: List[ClaudeDesignStory], height: int, name: str) -> Artboard:
        """A read-only story panel for a screen's page: the whole hierarchy greyed and collapsed, except the stories
        the screen serves, opened to their scenarios and steps. Nothing in it navigates or edits."""
        lines: List[str] = []
        for epic in self.epics:
            lines.extend(self._context_epic_lines(epic, focus, 0))
        style = _CONTEXT_PANEL_STYLE
        body = ('<div style="position: absolute; inset: 0; overflow: auto; box-sizing: border-box; padding: 20px 20px 40px; '
                f'background: {SURFACE}; border-left: 1px solid {BORDER}">\n' + "\n".join(lines) + "\n</div>")
        return Artboard("Stories", self.context_width, height, body, style=style, root_style=f"background: {BACKGROUND}", head=FONTS, name=name)

    def _context_epic_lines(self, epic: ClaudeDesignEpic, focus: List[ClaudeDesignStory], depth: int) -> List[str]:
        """An epic in the context panel at depth (0 for an epic of the map), then its sub-epics, as deep as the map
        nests them, then its stories."""
        if depth:
            lines = [f'<div class="cx-sub" style="padding-left: {_SUB_EPIC_INDENT * depth}px">{text_on_canvas(epic.name)}</div>']
        else:
            lines = [f'<div class="cx-epic">{text_on_canvas(epic.name)}</div>']
        for sub in epic.epics:
            lines.extend(self._context_epic_lines(sub, focus, depth + 1))
        lines.extend(line for story in epic.stories for line in self._context_story_lines(story, focus))
        return lines

    def _context_story_lines(self, story: ClaudeDesignStory, focus: List[ClaudeDesignStory]) -> List[str]:
        """A story in the context panel: greyed and collapsed, or, when the screen serves it (in focus), opened to its
        scenarios and their steps."""
        if not any(story is shown for shown in focus):
            return [f'<div class="cx-story">{text_on_canvas(story.name)}</div>']
        lines = [f'<div class="cx-story cx-on">{text_on_canvas(story.name)}</div>']
        for scenario in self._story_entry(story)["c"]:
            lines.append(f'<div class="cx-scenario">{text_on_canvas(scenario["n"])}</div>')
            steps = "\n".join(group["x"] for group in scenario["t"])
            lines.append(f'<div class="cx-steps">{text_on_canvas(steps)}</div>')
        return lines

    def _story_map(self) -> Artboard:
        """The story map artboard, ``Main.dc.html``."""
        parts: List[str] = []
        x = 0
        bottom = ClaudeDesignEpic.header_height
        spans: Dict[int, list] = {}
        for epic in (leaf for top_epic in self.epics for leaf in top_epic.leaf_epics()):
            top = epic.top_epic
            span = spans.setdefault(id(top), [top.name, x, x])
            span[2] = x + epic.column_width()
            parts.extend(epic.header_parts(x, self._story_href))
            bottom = max(bottom, self._add_epic_thumbnails(epic, x, parts))
            x += epic.column_width() + self.sub_epic_gap
        parts = [Place(left, 0, right - left, ClaudeDesignEpic.bar_height).card(LOOK["epic"], name) for name, left, right in spans.values()] + parts
        width = max(x - self.sub_epic_gap, self.min_map_width) + 2 * self.margin
        height = bottom + 2 * self.margin
        body = f'<div style="position: absolute; left: {self.margin}px; top: {self.margin}px">' + "\n".join(parts) + "</div>"
        return Artboard("Story map", width, height, body, style=f"body{{margin:0;background:{BACKGROUND}}}",
                        root_style=f"background: {BACKGROUND}", head=FONTS, zoomable=True, name="Main.dc.html")

    min_map_width = 40
    """The narrowest story map, drawn when it holds no epic."""

    @property
    def thumbs_top(self) -> int:
        """Where the story thumbnails start, under the story cards."""
        return ClaudeDesignEpic.header_height + self.thumbs_gap

    @property
    def explorer_href(self) -> str:
        """Where a story card or a thumbnail opens the story explorer on the canvas."""
        return f"/{self.screens_folder}/explorer.dc.html"

    def _story_href(self, story: ClaudeDesignStory) -> str:
        """Where a story's card opens the story explorer: at that story, by its path on the story map."""
        return f"{self.explorer_href}#{urlencode({'story': self.story_graph.path_of(story)}, quote_via=quote)}"

    def _add_epic_thumbnails(self, epic: ClaudeDesignEpic, left: int, parts: List[str]) -> int:
        """Under each of epic's story columns from left, its thumbnails, added to parts; returns the lowest bottom they
        reach, or the header's when they draw none."""
        bottom = ClaudeDesignEpic.header_height
        for column, story in enumerate(epic.stories):
            cells = self._thumbnails(story, left + column * (ClaudeDesignStory.width_px + ClaudeDesignStory.gap_px))
            parts.extend(cells)
            if cells:
                bottom = max(bottom, self.thumbs_top + len(cells) * (ClaudeDesignStory.thumb_px + ClaudeDesignStory.thumb_gap_px))
        return bottom

    def _thumbnails(self, story: ClaudeDesignStory, left: int) -> List[str]:
        """Under each story, its main screens, up to ``screens_per_story``, in the order the UX map lists them: the UX map
        names each story's main page first. Each opens the story explorer at the step it was captured on."""
        shown = story.shown_screens(self.screen_map.screens)
        listed = {id(screen): index for index, screen in enumerate(self.screen_map.screens)}
        shown.sort(key=lambda found: listed.get(id(found[2]), len(listed)))
        cells = []
        for row, (scenario, step, screen) in enumerate(shown[: self.screens_per_story]):
            place = {"story": self.story_graph.path_of(story)}
            if scenario is not None and scenario in story.scenarios:
                place.update({"scenario": self.story_graph.path_of(scenario), **({"step": _place_of(step, scenario)} if step is not None else {})})
            caption = KEY_SEPARATOR.join(part for part in (scenario.name, step.text if step is not None else "") if part) if scenario is not None else story.name
            top = self.thumbs_top + row * (ClaudeDesignStory.thumb_px + ClaudeDesignStory.thumb_gap_px)
            href = f"{self.explorer_href}#{urlencode(place, quote_via=quote)}"
            cells.append(Place(left, top, ClaudeDesignStory.width_px, ClaudeDesignStory.thumb_px).thumbnail(caption, self._screenshot(screen), href))
        return cells

    def _prototypes(self) -> List[str]:
        return self.screen_map.prototype_names()

    # -- explorer -------------------------------------------------------------------------

    def _explorer(self) -> str:
        tree = [entry for entry in (self._epic_entry(epic) for epic in self.epics) if _holds_a_story(entry)]
        template = _EXPLORER_TEMPLATE.read_text(encoding="utf-8")
        heads = [f'<link rel="stylesheet" href="{href}">' for href in self._stylesheets()]
        heads += [f'<script src="{src}"></script>' for src in self._screen_scripts()]
        heads += [f'<script src="../{GRAPH_SCRIPT}"></script>']
        heads += [f'<script src="../{script}"></script>' for script in self._fixture_scripts()]
        return (template.replace("__STYLESHEETS__", "\n".join(heads))
                .replace("__IMPORTS__", "\n".join(self._imports()))
                .replace("__TESTS_SCRIPT__", json.dumps(self.tests_script))
                .replace("__CLASSES_NOTICE__", "" if self.classes_read else _CLASSES_NOTICE)
                .replace("__DATA__", json.dumps(tree, ensure_ascii=False)))

    def _epic_entry(self, epic: ClaudeDesignEpic) -> dict:
        """An epic as the explorer lists it: its sub-epics (``e``), each listed the same way, as deep as the story map
        nests them, and the stories directly under it (``s``); a sub-epic with no story under it is left out."""
        subs = [entry for entry in (self._epic_entry(sub) for sub in epic.epics) if _holds_a_story(entry)]
        return {"n": epic.name, "a": self.story_graph.path_of(epic), "e": subs, "s": [self._story_entry(story) for story in epic.stories]}

    def _story_entry(self, story: ClaudeDesignStory) -> dict:
        """A story as the explorer lists it: its scenarios (``c``), and the prototype of the screen it is shown on
        (``sp``), which the explorer shows while the story has no scenario of its own to show."""
        scenarios = [self._scenario_entry(story, scenario) for scenario in [*story.backgrounds, *story.scenarios]]
        prototype = next((artboard_stem(screen.prototype) for screen in self.shown_on(story) if screen.prototype), "")
        return {"n": story.name, "a": self.story_graph.path_of(story), "f": self.sources.get(story.name, ""), "c": scenarios,
                "sp": prototype}

    def _scenario_entry(self, story: ClaudeDesignStory, scenario: "Scenario | Background") -> dict:
        """A scenario as the explorer lists it: its steps grouped by the screen each group ends on, and the prototype
        it plays, else its own or its story's screen. An outline's rows join the examples of each class a group that
        fills their placeholders links, and that group names them."""
        groups, prototype = self._step_groups(story, scenario)
        if not prototype:
            prototype, image = self._screen_of(scenario, story)
            if image and not any(group["i"] for group in groups):
                groups[0]["i"] = [f"../{image}"]
        background = scenario in story.backgrounds
        entry = {"n": "Background" if background else scenario.name, "id": scenario.node_id, "a": self.story_graph.path_of(scenario), "b": background, "p": prototype, "t": groups,
                 "f": self.sources.get(source_key(story, scenario), "")}
        rows = _outline_rows(scenario, groups)
        if rows:
            entry["r"] = rows
            entry["ri"] = {plain_words(example.name): self.story_graph.path_of(example) for example in scenario.examples.values()}
            places = _name_outline_rows(groups, {plain_words(example.name): self.story_graph.node_of(example) for example in scenario.examples.values()},
                                        self.story_graph.example_tables)
            if places:
                entry["o"] = places
        return entry

    def _step_groups(self, story: ClaudeDesignStory, scenario: "Scenario | Background") -> tuple[List[dict], str]:
        """The scenario's step groups as the explorer's tree holds them (``_grouped``), and the first prototype the
        screens they end on name."""
        groups, prototype = self._grouped(story, scenario)
        return [self._group_entry(group) for group in groups], prototype

    def step_groups_of(self, story: ClaudeDesignStory, scenario: "Scenario | Background") -> List[List[Step]]:
        """The steps of each group the explorer lists for scenario, in order: the groups a screen's ``stepIndex``
        counts, so the state a screen keeps at a step is the state of the group that holds it."""
        return [list(group.steps) for group in self._grouped(story, scenario)[0]]

    def _grouped(self, story: ClaudeDesignStory, scenario: "Scenario | Background") -> tuple[List["_StepGroup"], str]:
        """The scenario's steps, grouped from the scenario alone (``one-group-per-action``): the Givens first, alone, so
        they show where the scenario starts with no action applied, then each When with the Thens that answer it, each
        group ending on the last of those Thens, whichever screens carry the pairs. Each group has the images of the
        screens it shows and its kind (``k``); the first prototype those screens name comes with the groups. A group's
        kind is ``when`` when the Customer acts in it (it holds a When step), else the phase of its last step, so a
        screen knows on which group to type in what the Customer enters."""
        groups: List[_StepGroup] = []
        waiting = _StepGroup()
        ends = _group_ends(scenario)
        for step, phase in _phased_steps(scenario):
            waiting.take(step, phase)
            if any(step is end for end in ends):
                groups.append(waiting)
                waiting = _StepGroup()
        unnamed = self._screens_naming_no_steps(story, scenario)
        shown = [self._shown_in(group, unnamed) for group in groups]
        for place in range(len(shown) - 2, -1, -1):
            shown[place] = shown[place] or shown[place + 1]
        for group, screens in zip(groups, shown):
            group.images = [f"../{screen.image}" for screen in screens if self._screenshot(screen)]
        prototype = next((artboard_stem(screen.prototype) for screens in shown for screen in screens if screen.prototype), "")
        return groups, prototype

    def _shown_in(self, group: "_StepGroup", unnamed: List[Screen]) -> List[Screen]:
        """The screens a group shows, blank ones left out: each screen with an interaction whose When→Then pair ends on a
        step of the group, then each screen of unnamed, which carries out none of the scenario's pairs. A group that
        shows none, such as the Givens before a pair, shows the screens of the group after it."""
        named: List[Screen] = []
        for step in group.steps:
            named += [screen for screen in self.pair_ends_on(step) if not any(screen is held for held in named)]
        derived = [screen for screen in unnamed if not any(screen is held for held in named)]
        return [screen for screen in [*named, *derived] if not self._blank(screen)]

    def _group_entry(self, group: "_StepGroup") -> dict:
        """The group as the explorer's tree holds it, with the path of each of its steps (``a``), with the terms each of its lines links to a class, each with the
        key of the card its own edge names (``l``, line for line), the example rows its steps observe, by the key of
        their class and their places among its rows (``e``), and the node ids of the members its steps invoke or read
        (``u``), when it has any."""
        entry = group.entry()
        entry["a"] = [self.story_graph.path_of(step) for step in group.steps]
        links = [self._links_of(step) for step in group.steps]
        if any(links):
            entry["l"] = links
        nodes = self.story_graph.nodes_of(group.steps)
        named = self.story_graph.example_tables.named_by(nodes)
        if named:
            entry["e"] = named
        used = list(dict.fromkeys(member for node in nodes for member in self.story_graph.class_cards.used_by(node)))
        if used:
            entry["u"] = used
        return entry

    def _links_of(self, step: Step) -> List[List[str]]:
        """The terms step links to a class, each with the key of its class card; none for a step the graph did not read."""
        node = self.story_graph.node_of(step)
        return self.story_graph.class_cards.links_of(node) if node is not None else []

    def _screens_naming_no_steps(self, story: ClaudeDesignStory, scenario: "Scenario | Background") -> List[Screen]:
        """The screens that show the scenario or its story and carry out none of the scenario's pairs, so CDD derives the
        scenario's groups for them; a screen that carries out pairs of other scenarios still has this one's derived."""
        named = [screen for step, _ in _phased_steps(scenario) for screen in self.shown_on(step)]
        found: List[Screen] = []
        for screen in [*self.shown_on(scenario), *self.shown_on(story)]:
            if not any(screen is held for held in named) and screen not in found:
                found.append(screen)
        return found

    def _screen_of(self, scenario: "Scenario | Background", story: ClaudeDesignStory) -> tuple:
        """A scenario whose steps show no screen shows its own ``shownOn`` screen, else its story's:
        that screen's prototype, else its screenshot."""
        own = self.shown_on(scenario) or self.shown_on(story)
        prototype = next((artboard_stem(screen.prototype) for screen in own if screen.prototype), "")
        image = next((screen.image for screen in own if self._screenshot(screen) and not self._blank(screen)), "")
        return prototype, image

    def _imports(self) -> List[str]:
        """Each prototype screen in the explorer's screen pane. The import fills the pane's width and the screen's own
        frame (StoryScreen, at the screen's width) centres itself in it, so it lays out as it does on its own artboard
        and the fixture bar at the pane's left stays clear of it; a screen that states no size fills the pane."""
        lines = []
        sizes = self._screen_sizes()
        for prototype in self._prototypes():
            name = artboard_stem(prototype)
            size = sizes.get(prototype)
            hint, style = (f"{size[0]}px,{size[1]}px", "display: block; width: 100%") if size else \
                ("1280px,900px", "display: block; width: 100%; min-height: 100%")
            lines.append(f'<sc-if value="{{{{live.{Name(name).camel}}}}}" hint-placeholder-val="{{{{ false }}}}">'
                         f'<dc-import name="{name}" story="{{{{storyName}}}}" story-id="{{{{storyId}}}}" scenario="{{{{scenarioName}}}}" scenario-id="{{{{scenarioId}}}}" row="{{{{row}}}}" example="{{{{example}}}}" go="{{{{goToStory}}}}" step="{{{{stepText}}}}" step-index="{{{{stepIndex}}}}" step-kind="{{{{stepKind}}}}" hint-size="{hint}" style="{style}"></dc-import></sc-if>')
        return lines

    def _screen_sizes(self) -> Dict[str, tuple]:
        """Each screen artboard's own width and height, by its name, as the artboard the project holds states them
        (``$preview``); a screen the project does not hold, or that states no size, is left out."""
        sizes = {}
        for name in self.screen_map.names(self._screen_files()):
            size = ScreenArtboard.at(self.canvas.project.folder / name).preview_size if self.canvas.project.holds(name) else None
            if size:
                sizes[name] = size
        return sizes

    def _screen_files(self) -> List[str]:
        """Screen artboards already in the canvas's screens folder: each needs a place on the Screens page."""
        explorer = f"{self.screens_folder}/explorer.dc.html"
        return [name for name in self.canvas.project.artboards_in(self.screens_folder) if name != explorer]

    fixture_scripts = ("fixtures/canvas-fixtures.js",)
    tests_script = "fixtures/canvas-tests.js"
    """The fixtures' test build, beside their bundle, which the explorer's Test button loads to run the scenarios' Thens;
    a pattern's fixtures builder writes it under this name."""

    def _fixture_scripts(self) -> List[str]:
        """A pattern's fixtures bundle, when the canvas has one: a screen inside the explorer loads its fixtures from it."""
        return [script for script in self.fixture_scripts if self.canvas.project.holds(script)]

    def _stylesheets(self) -> List[str]:
        """The stylesheets the prototype screens link, so a screen drawn inside the explorer keeps its own look."""
        return self.canvas.project.stylesheets_linked_by([*self._prototypes(), *self._screen_files()])

    def _screen_scripts(self) -> List[str]:
        """The scripts the prototype screens load, such as a design system's components, so a screen drawn inside the
        explorer finds them; the fixtures bundle is loaded on its own."""
        fixtures = {f"../{script}" for script in self.fixture_scripts}
        return [src for src in self.canvas.project.scripts_linked_by([*self._prototypes(), *self._screen_files()]) if src not in fixtures]

    def _screenshot(self, screen: Screen) -> str:
        """The screen's screenshot (its ``image``) when the canvas's project holds it, else empty: a screenshot the
        version does not carry would draw as a broken image, so its thumbnail reads *No screenshot* instead."""
        return screen.image if screen.image and self.canvas.project.holds(screen.image) else ""

    def _blank(self, screen: Screen) -> bool:
        size = self.canvas.project.size_of(screen.image) if screen.image else None
        return size is not None and size < self.blank_image_bytes

    def _screen_map(self, ux_map: Optional[UxMap]) -> ClaudeDesignUxMap:
        """The Claude Design map this canvas places its screens with: ux_map itself when it is one, else a copy."""
        if isinstance(ux_map, ClaudeDesignUxMap):
            return ux_map
        screens = ClaudeDesignUxMap.create()
        return screens.copy_of(ux_map) if ux_map is not None else screens


# An example's name linked in a step, `[three panes on](#arrange-panes/.../three-panes-on)`, which the step's sentence
# names as a value: quoted, so "the pane layout ‘three panes on’ has the File Explorer off" still reads as a
# sentence; single quotes, since a value in double quotes is one the screen walk looks for on the screen.
_EXAMPLE_NAME = re.compile(r"\[(?P<name>[^\]\n]+)\]\(#[^)\s#]+\)")


def _examples_quoted(text: str) -> str:
    return _EXAMPLE_NAME.sub(lambda found: "‘" + found.group("name") + "’", text)


class _StepGroup:
    """The steps the explorer lists as one group, being gathered: each step, its line in plain words (an And or But set
    in), its phase, the realization its call graph gives (empty for a step with none), and the images of the screen the
    group ends on."""

    def __init__(self) -> None:
        self.steps: List[Step] = []
        self.lines: List[str] = []
        self.phases: List[str] = []
        self.realized: List[str] = []
        self.images: List[str] = []

    def take(self, step: Step, phase: str) -> None:
        line = f"{step.keyword} {plain_words(_examples_quoted(step.text))}"
        self.steps.append(step)
        self.lines.append(("    " if step.keyword in ("And", "But") else "") + line)
        self.phases.append(phase)
        self.realized.append(step.call_graph.block() if step.call_graph else "")

    def entry(self) -> dict:
        """The group as the explorer's tree holds it: its text (``x``), images (``i``) and kind (``k``), and, when a
        step of it is realized, each step's realization line for line (``z``), so each step's row shows its own."""
        entry = {"x": "\n".join(self.lines), "i": self.images, "k": _kind_of(self.phases)}
        if any(self.realized):
            entry["z"] = list(self.realized)
        return entry


def _place_of(step: Step, scenario: "Scenario | Background") -> int:
    """The place of step among scenario's steps, counted from 1, as the explorer's link names it: a step is found by
    its place in its scenario, which every format keeps, never by its words."""
    return next(place for place, one in enumerate(_steps_of(scenario), 1) if one is step)


def _steps_of(scenario: "Scenario | Background") -> List[Step]:
    found: List[Step] = []
    for step in scenario.steps:
        found.append(step)
        found.extend(getattr(step, "ands", []) or [])
    return found


_PLACEHOLDER = re.compile(r"\$?\{[^}]+\}|<[^>]+>")


def _name_outline_rows(groups: List[dict], rows: Dict[str, "Optional[Node]"], tables: ExampleTables) -> Dict[str, Dict[str, int]]:
    """Each of the outline's rows' place among the examples of each class the row demonstrates on the graph (its
    table's class), by the row's name and the key of the class, so the explorer finds the row picked by its place, never
    by its table's title or its name; and each group that fills the outline's placeholders names those rows. A row whose
    table is the outline's own runs, of no class, is no class's example, whatever classes the outline's steps link."""
    places = {name: found for name, found in ((name, tables.places_of(node.node_id)) for name, node in rows.items() if node is not None) if found}
    for group in groups:
        if not places or not _PLACEHOLDER.search(group["x"]):
            continue
        named = group.setdefault("e", {})
        for found in places.values():
            for key, place in found.items():
                if place not in named.get(key, []):
                    named[key] = [*named.get(key, []), place]
    return places


def _outline_rows(scenario: "Scenario | Background", groups: List[dict]) -> Dict[str, Dict[str, str]]:
    """An outline's Examples table as the explorer fills its steps from it: each row, by its name (its ``example``
    column), with every column's value in plain words. A scenario whose steps name no placeholder has none."""
    examples = getattr(scenario, "examples", None) or {}
    if not examples or not any(_PLACEHOLDER.search(group["x"]) for group in groups):
        return {}
    return {plain_words(example.name): {column: plain_words(value) for column, value in example.row.items()}
            for example in examples.values()}


def _phased_steps(scenario: "Scenario | Background") -> List[tuple]:
    """Each step of the scenario, in order, with its phase: given, when or then. An And or But takes the phase of the
    step it continues."""
    phased: List[tuple] = []
    for step in scenario.steps:
        phased.append((step, step.phase))
        phased.extend((extra, extra.phase or step.phase) for extra in getattr(step, "ands", []) or [])
    return phased


def _kind_of(phases: List[str]) -> str:
    """A step group's kind from its steps' phases: ``when`` when it holds a When step, else its last step's phase."""
    return "when" if "when" in phases else next((phase for phase in reversed(phases) if phase), "")


def _holds_a_story(entry: dict) -> bool:
    """Whether an epic's explorer entry holds a story, itself or in a sub-epic, so an epic with nothing to open is
    left off the explorer."""
    return bool(entry["s"]) or any(_holds_a_story(sub) for sub in entry["e"])


def _group_ends(scenario: "Scenario | Background") -> List[Step]:
    """The steps the scenario's groups end on: the last step before each When that is no When itself (the last Given
    before the first When, the last Then answering each When before the next), and the scenario's last step."""
    phased = _phased_steps(scenario)
    ends = [step for (step, phase), (_, after) in zip(phased, phased[1:]) if phase != "when" and after == "when"]
    return [*ends, phased[-1][0]] if phased else []
