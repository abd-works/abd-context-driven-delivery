"""StoryCanvasGraph. The story map a design canvas draws, read from the Stories nodes of a knowledge graph, and what the
canvas asks the graph about each part it draws: the node it was drawn from, the screens it is shown on (``shownOn``),
where each story and scenario is written (the node's *Source*), and the class cards and example tables its steps open
(*ClassCards*, *ExampleTables*), so the canvas reads every link it shows from the graph's edges and never from the files
the graph was read from."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional, Set

from cdd_guidance.practices.stories.model.graph_story_links import GraphStoryLinks
from cdd_guidance.practices.stories.model.graph_story_parts import GraphStoryParts
from cdd_guidance.practices.stories.model.story_map import Story, StoryMap, StoryNode
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.stories.model.term_links import documents_linked_in
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards
from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, THEN_STEPS
from cdd_guidance.practices.ux.model.claude_design.example_tables import ExampleTables

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

    from cdd_guidance.practices.ux.model.nodes import Screen

SHOWN_ON = "shownOn"
"""The edge a story, scenario or step records to each screen or control it is shown on."""
_SCREEN = "Screen"
_ACTORS = "actors"
_MARKDOWN = ".md"
# An epic or increment the UX map's scope links: a markdown link whose target is ``#`` and its path (``Node.path``).
_SCOPE_LINK = re.compile(r"\[[^\]]+\]\(#(?P<path>[^)\s#]+)\)")


class StoryMapNotOnGraph(LookupError):
    """The knowledge graph holds no Stories practice, or no epic of one, to draw the story canvas from."""


class ScopeLinkReachesNothing(LookupError):
    """The UX map's scope links a path that names no epic and no increment on the knowledge graph, so the canvas cannot
    tell which part of the story map to draw."""


class StoryCanvasGraph:
    """The Stories nodes of graph as a design canvas draws them. ``drawn_on(canvas)`` gives the canvas, a story map of
    the canvas's own format, the graph's epics, sub-epics, stories, backgrounds, scenarios, steps and outline rows, each
    from its node's name and saved facts (the scenarios, backgrounds, steps and rows made by *GraphStoryParts*, in the
    canvas's classes), and keeps which node each drawn part came from, so the canvas asks this object, never the part,
    which screens show it and which classes its steps name. With a *scope*, the UX map's ``scope``, that links epics
    and increments by their paths (``[Epic](#epic-path)``, ``[Increment](#increments/increment-name)``), the canvas
    draws only the stories under those epics and the stories those increments deliver, each under its own epics, so the
    stories the UX map is about, and their thumbnails, are what the canvas opens on."""

    def __init__(self, graph: Graph, scope: str = "") -> None:
        self.graph = graph
        self.scope = scope
        tree = StoryTree.of_graph(graph)
        if tree is None:
            raise StoryMapNotOnGraph("The knowledge graph reads no Stories practice to draw the story canvas from: load the "
                                     "project's story map and story tests into the graph, then draw the canvas again.")
        self.tree = tree
        # The parts drawn, each with its node; made again in the canvas's own classes when a canvas is drawn on.
        self._parts = GraphStoryParts(self.tree)
        # Where each story's node links: its scenarios file at the heading or story call that names it, read once.
        self._links = GraphStoryLinks(self.tree)

    def open_files_drawn(self) -> None:
        """Read what the canvas draws of the stories in scope into a graph opened by names, which holds each story with
        none of its scenarios until its files are read, so the canvas would show stories with nothing in them: the
        scenarios files and story tests of each, then the model documents their terms link, whose classes the steps
        open. A graph read again makes new nodes, so a canvas is drawn from a *StoryCanvasGraph* made after this."""
        reads = self.graph.reads
        if not reads.opened_by_names:
            return
        written = self.tree.stories.files_toward_each(story.path for story in self.stories_in_scope)
        reads.open_files(written)
        reads.open_files(list(dict.fromkeys(document for file in written if file.suffix == _MARKDOWN for document in documents_linked_in(file))))

    def drawn_on(self, canvas: StoryMap) -> StoryMap:
        """canvas, holding the graph's story map; stops with *StoryMapNotOnGraph* when the graph holds no epic."""
        epics = [epic for epic in self._top_epics() if self._draws(epic)]
        if not epics:
            raise StoryMapNotOnGraph("The knowledge graph holds no story map to draw the story canvas from: it reads no Stories "
                                     "practice, or the practice's root holds no story map and no story test.")
        self._parts = GraphStoryParts(self.tree, canvas.epic_class.story_class)
        for order, epic in enumerate(epics, start=1):
            canvas.epics.append(self._epic(canvas.epic_class, epic, order))
        return canvas

    def node_of(self, part: StoryNode) -> Optional[Node]:
        """The node part was drawn from; none for a part this object did not draw."""
        return self._parts.node_of(part)

    def path_of(self, part: StoryNode) -> str:
        """The path of the node part was drawn from on the story map (``Node.path``); empty for a part this object did
        not draw."""
        node = self.node_of(part)
        return node.path if node is not None else ""

    def nodes_of(self, parts: List[StoryNode]) -> List[Node]:
        """The node each of parts was drawn from, leaving out a part this object did not draw."""
        return [node for node in (self.node_of(part) for part in parts) if node is not None]

    def shown_on(self, part: StoryNode, screens: List[Screen]) -> List[Screen]:
        """The screens among screens, the canvas's UX map, that part's node is shown on: a story or scenario through its
        ``shownOn`` edges, to a screen it names or the screen that holds a control it names; a step through its
        ``pairedOn`` edges, to the screen of each interaction whose When→Then pair holds it. Each is matched to the UX
        map's screen by the node id of the graph node the screen was read or copied from, never by its name."""
        node = self.node_of(part)
        if node is None:
            return []
        held = [edge.child for kind in (SHOWN_ON, PAIRED_ON) for edge in self.graph.edges.from_parent(kind, node)]
        return self._screens_of(held, screens)

    def pair_ends_on(self, part: StoryNode, screens: List[Screen]) -> List[Screen]:
        """The screens among screens with an interaction whose When→Then pair ends on part's step, its last Then: the
        step a group of the explorer ends on, so each group is one pair and its screen's state is the pair's."""
        node = self.node_of(part)
        if node is None:
            return []
        ending = [edge.child for edge in self.graph.edges.from_parent(PAIRED_ON, node)
                  if (thens := self.graph.edges.from_parent(THEN_STEPS, edge.child)) and thens[-1].child is node]
        return self._screens_of(ending, screens)

    def _screens_of(self, held: list, screens: List[Screen]) -> List[Screen]:
        named = [self.graph.edges.nearest_of_type(node, _SCREEN) for node in held]
        ids = list(dict.fromkeys(screen.node_id for screen in named if screen is not None))
        return [screen for node_id in ids for screen in screens if screen.node_id == node_id]

    def place_of(self, part: StoryNode) -> str:
        """Where part's node is written, as an absolute ``path:line``; for a story, the file its node links it to, at the
        heading or story call that names it (``Story.node_links``); empty for a part with no node or no file."""
        if isinstance(part, Story):
            target = part.node_links.file
            return f"{target.path.resolve().as_posix()}:{target.line}" if target is not None else ""
        node = self.node_of(part)
        if node is None or node.source is None or not node.source.file:
            return ""
        file = (Path(self.tree.stories.in_graph.source_root) / node.source.file).resolve()
        return f"{file.as_posix()}:{node.source.start_line}"

    @cached_property
    def class_cards(self) -> ClassCards:
        """The class card of every class a step the canvas draws names or invokes, read once: a step of a story the scope
        reaches, or of any story when the scope links nothing."""
        return ClassCards(self.graph).read(self._steps_drawn())

    def _steps_drawn(self) -> List[Node]:
        """Each step of a story the scope reaches, by the story's path above the step's; every step when the scope
        links nothing."""
        steps = self.tree.every_step() if self.tree is not None else []
        if self._scoped_stories is None:
            return steps
        stories = {story.path for story in self.stories_in_scope}
        return [step for step in steps if any("/".join(step.path.split("/")[:depth]) in stories for depth in range(1, step.path.count("/") + 1))]

    @cached_property
    def example_tables(self) -> ExampleTables:
        """The examples of every class a card shows, read once."""
        return ExampleTables(self.class_cards)

    def _top_epics(self) -> List[Node]:
        if self.tree is None:
            return []
        epics = self.tree.stories.in_graph.nodes("Epic")
        return [epic for epic in epics if not self._under_an_epic(epic)]

    @property
    def scope_links(self) -> List[str]:
        """The paths the scope links, each epic or increment the canvas draws."""
        return [link.group("path") for link in _SCOPE_LINK.finditer(self.scope)]

    @cached_property
    def stories_in_scope(self) -> List[Node]:
        """The stories the scope reaches, each once, in the order the scope links them; none when the scope links
        nothing. Stops with *ScopeLinkReachesNothing* when a link names no epic and no increment."""
        if not self.scope_links or self.tree is None:
            return []
        reached = {story.node_id: story for path in self.scope_links for story in self._stories_linked_at(path)}
        return list(reached.values())

    @cached_property
    def _scoped_stories(self) -> Optional[Set[str]]:
        """The node ids of the stories the scope reaches; none when the scope links nothing, for the whole map."""
        if not self.scope_links or self.tree is None:
            return None
        return {story.node_id for story in self.stories_in_scope}

    def _stories_linked_at(self, path: str) -> List[Node]:
        """The stories under the epic at path, or in the increment at path; stops with *ScopeLinkReachesNothing* when
        path names neither."""
        node = self.tree.stories.in_graph.node_at_path(path)
        if node is not None and self.tree.is_epic(node):
            return self._stories_within(node)
        if node is not None and node.type == "Increment":
            return [edge.child for edge in self.graph.edges.from_parent("stories", node)]
        raise ScopeLinkReachesNothing(
            f"The UX map's scope links #{path}, which names no epic and no increment of the story map; link the "
            f"increment or each epic the canvas draws by its path: [Epic](#epic-path) or [Increment](#increments/increment-name).")

    def _stories_within(self, epic: Node) -> List[Node]:
        return self.tree.stories_under(epic) + [story for sub in self.tree.sub_epics(epic) for story in self._stories_within(sub)]

    def _draws(self, epic: Node) -> bool:
        """Whether the canvas draws epic: every epic when the scope links nothing, else one holding a story it reaches."""
        kept = self._scoped_stories
        return kept is None or any(story.node_id in kept for story in self._stories_within(epic))

    def _under_an_epic(self, node: Node) -> bool:
        above = self.graph.edges.direct_parent(node)
        return above is not None and self.tree.is_epic(above)

    def _epic(self, epic_class: type, node: Node, order: int):
        epic = self._parts.made(epic_class(node.name, order), node)
        subs = [sub for sub in self.tree.sub_epics(node) if self._draws(sub)]
        for place, sub in enumerate(subs, start=1):
            epic.epics.append(self._epic(epic_class, sub, place))
        kept = self._scoped_stories
        stories = [story for story in self.tree.stories_under(node) if kept is None or story.node_id in kept]
        for place, story in enumerate(stories, start=1):
            epic.stories.append(self._story(epic_class.story_class, story, place))
        return epic

    def _story(self, story_class: type, node: Node, order: int) -> Story:
        story = self._parts.made(story_class(node.name, order), node)
        story.actors = list(node.get_fact(_ACTORS) or [])
        story.node_links = self._links.of(node)
        for edge in self.graph.edges.from_parent("background", node):
            story.backgrounds.append(self._parts.background(edge.child))
        for place, scenario in enumerate(self.tree.scenarios(node), start=1):
            story.scenarios.append(self._parts.scenario(scenario, place))
        return story
