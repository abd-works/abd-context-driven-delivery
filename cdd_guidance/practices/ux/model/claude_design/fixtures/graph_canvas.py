"""A story canvas drawn from a knowledge graph, as a session draws it, for a spec that builds its story map and UX map in
memory: the story map is written as a markdown story map linking a scenarios file for each story, and the UX map as
``ux.json``, in a folder of their own; the Stories and UX practices read them into a graph, so each screen links the
stories, scenarios and steps it shows by its ``shownOn`` edges; and the folder goes once the graph is read."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Dict, Optional

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.story_map import StoryMap
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap, StoryCanvasSetup
from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import StoryCanvasGraph
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.graph.graph import Graph
from harness.guidance.practice_formats import Written

STORY_MAP_FILE = "story-map.md"
STORY_TESTS_FOLDER = "story_tests"
UX_MAP_FILE = "ux/ux.json"
PRACTICES = ("stories", "ux")


class GraphCanvas:
    """A knowledge graph and the UX map whose screens a story canvas drawn from it shows."""

    def __init__(self, graph: Graph, ux_map: UxMap) -> None:
        self.graph = graph
        self.ux_map = ux_map

    @classmethod
    def of(cls, story_map: StoryMap, ux_map: Optional[UxMap] = None) -> "GraphCanvas":
        """The graph a session reads from story_map and ux_map (none: a UX map with no screens), written as files."""
        ux_map = ux_map if ux_map is not None else UxMap.create()
        with tempfile.TemporaryDirectory(prefix="cdd-graph-canvas-") as folder:
            root = Path(folder).resolve()
            markdown = MarkdownStoryMap().copy_of(story_map)
            # Each part carries an identity, as give_identities writes it, so the map and its scenarios files name one node.
            markdown.mint_identities()
            for file, text in markdown.scenarios_files(STORY_TESTS_FOLDER).items():
                _write(root / file, text)
            # The map links each story's scenarios file and lists none of its scenarios, which that file holds.
            for story in markdown.descendants.stories():
                story.scenarios = []
            _write(root / STORY_MAP_FILE, markdown.render(markdown, Written(folder=root)))
            _write(root / UX_MAP_FILE, JsonUxMap().render(ux_map))
            graph = Graph()
            graph.load_working_copy(str(root), {key: str(root) for key in PRACTICES}, force=True)
        return cls.of_graph(graph)

    @classmethod
    def of_graph(cls, graph: Graph) -> "GraphCanvas":
        """graph and the UX map it read from ``ux/ux.json``: the canvas draws the map the graph read, as a render does,
        so each screen is the graph's own node."""
        return cls(graph, graph.practices.named("ux").reading.maps.of(UX_MAP_FILE))

    def canvas(self, workspace: Optional[Path] = None, sources: Optional[Dict[str, str]] = None, title: str = "") -> ClaudeDesignStoryMap:
        """The story canvas of the graph's story map with the UX map's screens, drawn into workspace when one is given."""
        setup = StoryCanvasSetup(StoryCanvasGraph(self.graph), workspace=str(workspace) if workspace is not None else None,
                                 ux_map=self.ux_map, sources=sources, title=title)
        return ClaudeDesignStoryMap(setup).drawn_from_graph()

    def files(self, workspace: Optional[Path] = None, sources: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """The canvas's files, ``{"project/<path>": "<file text>"}``."""
        return self.canvas(workspace, sources).files()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
