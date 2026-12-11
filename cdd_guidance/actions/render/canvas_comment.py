"""CanvasComment. A comment a person left on a published design canvas, answered through the knowledge graph: the row of
the canvas's story explorer the comment is anchored to names a story, scenario, step or outline example on the graph;
the graph says which file holds it and which screens and interactions show it."""

from __future__ import annotations

import json
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional, Sequence

from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.row_anchor import RowAnchor
from cdd_guidance.practices.stories.model.story_tree import EPIC_TYPES, EXAMPLE_TYPE, STEP_TYPES, StepId, StoryTree
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import GRAPH_SCRIPT, PATH_FACT
from cdd_guidance.practices.ux.model.shown_places import ShownPlaces
from harness.design_canvas.versions import DESIGN_CANVAS_FOLDER, CanvasVersion, CanvasVersions
from harness.graph.graph import MARKDOWN_SUFFIXES
from harness.graph.saved_graph import SavedNode, SavedPractice

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.location import Location

# The record each design canvas keeps of the links its versions were published at.
VERSIONS_FILE = "versions.json"
# The fidelity of Stories that writes each kind of node: the story map writes epics and stories, scenarios the rest.
STORY_MAP = "story_map"
SCENARIOS = "scenarios"


class CanvasCommentNeedsAnchor(ValueError):
    """A comment came from a design canvas with no anchor: without the row of the story explorer it sits on, nothing says
    which story, scenario or step it is about."""

    def __init__(self, board: str) -> None:
        super().__init__(
            f"{board} is a design canvas: pass anchor, the text of the story explorer row the comment sits on, with the id: it ends with, and its "
            "location, so the graph can find the story, scenario or step at that path")
        self.board = board


class AnchorCarriesNoPath(LookupError):
    """The anchor of a comment on a design canvas writes no path: each row of the story explorer ends with the path of
    what it shows (``id:sell-books/fill-cart/add-book-to-cart``), and a row's words alone never say which node it is."""

    def __init__(self, board: str, anchor: str) -> None:
        super().__init__(
            f"The anchor {anchor!r} of the comment on {board} carries no path: pass the row's text as the comment shows "
            "it, with the id: the row ends with; a canvas published before its rows carried paths is rendered again "
            "first, and published again only when the person says so in chat")
        self.board = board
        self.anchor = anchor


class AnchorNamesNoStory(LookupError):
    """The anchor of a comment on a design canvas names no story, scenario, step or example the knowledge graph holds."""

    def __init__(self, board: str, anchor: str) -> None:
        super().__init__(
            f"The anchor {anchor!r} of the comment on {board} names no story, scenario, step or example on the knowledge "
            "graph: no node is at its path; refresh the graph with the story files, or answer the comment as an "
            "ordinary request")
        self.board = board
        self.anchor = anchor


def canvas_published_at(work_root: Path, folders: List[Path], board: str) -> Optional[CanvasVersion]:
    """The version of a design canvas under work_root published at board: a canvas kept in one of folders, the UX
    practice's roots, else any ``design-canvas`` folder under work_root."""
    kept = [folder / DESIGN_CANVAS_FOLDER for folder in folders]
    found = [path.parent for path in work_root.glob(f"**/{DESIGN_CANVAS_FOLDER}/{VERSIONS_FILE}") if "node_modules" not in path.parts]
    for canvas in dict.fromkeys([*kept, *found]):
        if (canvas / VERSIONS_FILE).is_file():
            version = CanvasVersions(canvas).published_at(board)
            if version is not None:
                return version
    return None


class PublishedSteps:
    """The steps a published design canvas version was drawn with, as the knowledge graph it carries in its own folder
    (``project/graph.js``) keeps them: each step's id, words and place among its scenario's steps when the canvas was
    rendered, each with its path then (``path``), which the story files may have changed since. The canvas goes on showing those words, so a comment's
    anchor carries them."""

    def __init__(self, version: CanvasVersion) -> None:
        self.version = version

    @cached_property
    def steps(self) -> List[SavedNode]:
        """Every step the version's graph holds; none when the version carries no graph. A published version is never
        drawn again, so its steps are read from each practice it saved, whatever shape the code that drew it saved the
        graph in: a newer shape makes a working copy's graph.json be read again, which a published version cannot be."""
        script = self.version.folder / "project" / GRAPH_SCRIPT
        if not script.is_file():
            return []
        # The script sets the page's global to the graph's JSON document: the document is what follows the ``=``.
        document = json.loads(script.read_text(encoding="utf-8").partition("=")[2].strip().rstrip(";"))
        practices = [SavedPractice.from_record(name, record) for name, record in (document.get("practices") or {}).items()]
        return [node for practice in practices for node in practice.nodes if StepId.parse(node.node_id) is not None]

    def named_by(self, anchor: RowAnchor) -> List[SavedNode]:
        """The published steps that were at a path the anchor's row writes."""
        return [step for path in anchor.paths for step in self.steps if step.facts.get(PATH_FACT) == path]


class CanvasComment:
    """A comment anchored to a row of a published canvas version's story explorer, read against the graph: the Stories
    nodes at the paths the anchor's row writes (*RowAnchor*), the file of each to change, with the story test that holds it in
    code, and the places on the UX map that show it (*ShownPlaces*)."""

    def __init__(self, version: CanvasVersion, anchor: str, graph: "Graph", work_root: Path, stories: Sequence = ()) -> None:
        self.version = version
        self.anchor = anchor
        self._graph = graph
        self._work_root = work_root.resolve()
        self._tree = StoryTree.of_graph(graph)
        self._stories = list(stories)

    @cached_property
    def named(self) -> List["Node"]:
        """The Stories nodes at the paths the anchor's row writes, as the graph holds them now; refused when the anchor
        writes no path, or no node is at one it writes."""
        board = self.version.link or self.version.title
        row = RowAnchor(self.anchor)
        if not row.paths:
            raise AnchorCarriesNoPath(board, self.anchor)
        named = row.nodes_on(self._tree) if self._tree is not None else []
        if not named:
            raise AnchorNamesNoStory(board, self.anchor)
        return named

    @cached_property
    def reworded(self) -> dict["Node", str]:
        """Each step the anchor names whose words differ from those the canvas was published with, which the canvas still
        shows, matched as the anchor's row is (*RowAnchor*: by its path, never by its words), with the words the canvas
        shows and how it was matched."""
        if self._tree is None:
            return {}
        found: dict["Node", str] = {}
        for step in PublishedSteps(self.version).named_by(RowAnchor(self.anchor)):
            path = str(step.facts.get(PATH_FACT))
            now = self._tree.stories.in_graph.node_at_path(path)
            matched_by = f"its path {path}"
            shown_words = plain_words(str(step.facts.get("text") or step.name))
            if now is not None and now not in found and plain_words(self._tree.step_text(now)) != shown_words:
                shown = f"{step.facts.get('keyword') or step.type} {shown_words}"
                found[now] = f"The canvas shows {shown!r}, the words {self.version.title} was published with; the step is reworded since, matched by {matched_by}"
        return found

    @property
    def fidelity(self) -> str:
        """The fidelity of Stories that writes what the anchor names: the story map for epics, scenarios for a story,
        whose heading and everything inside it its scenarios file writes, and for a scenario, a step or an example."""
        return STORY_MAP if all(node.type in EPIC_TYPES for node in self.named) else SCENARIOS

    @property
    def names_a_story(self) -> bool:
        """Whether the anchor names a story, whose name the story map writes too: a rename changes both files, each under
        the rules of the fidelity that writes it."""
        return any(node.type == "Story" for node in self.named)

    @property
    def answer(self) -> str:
        """What the anchor names, each with the file to change and where it is shown, then which of them to change."""
        folder = self._from_root(self.version.folder)
        lines = [f"The comment is on {self.version.title}, the design canvas in {folder}, drawn from the story map, its "
                 f"scenarios and the UX map, so change the file the graph says holds what the comment names, never the canvas alone."]
        reworded = self.reworded
        lines.extend(f"- {reworded[node] + ': ' if node in reworded else ''}{self._described(node)}" for node in self.named)
        if len(self.named) > 1:
            lines.append(f"The anchor names {len(self.named)} nodes; the comment's row is one of them: read the comment to tell "
                         "which, and ask the person when it does not say.")
        return "\n".join(lines)

    def _described(self, node: "Node") -> str:
        """node, where it sits on the story map, the file to change at the line that holds it, the story test that holds it
        in code, and each place that shows it."""
        parts = [f"{self._kind_of(node)} {self._label_of(node)!r}{self._under(node)}"]
        if node.type == "Story":
            written, changes = self._story_changes(node)
            parts.append(changes)
        else:
            written = self._written_in(node)
            parts.append(f"change {written}" if written else "no markdown story file holds it")
        code = self._code_file(node)
        if code and code != written.split("#", 1)[0]:
            parts.append(f"the story test {code}#L{node.source.start_line} holds it in code: keep it in step")
        places = ShownPlaces(self._graph).of(node)
        if places:
            through = places[0].through
            reached = "" if through is node else f", through its {through.type.lower()} {through.name!r}"
            parts.append("shown on " + " and ".join(place.described for place in places) + reached)
        else:
            parts.append("no screen of the UX map shows it")
        return "; ".join(parts) + "."

    def _story_changes(self, story: "Node") -> tuple[str, str]:
        """The scenarios file a change inside story is made in, or else its story map line, and the files to change for
        each kind of change: a change inside the story in its scenarios file under the scenarios rules, a rename in both
        its story map line under the story map's rules and its scenarios file's heading under the scenarios rules."""
        headings, map_lines = self._story_places(story)
        map_rules, scenario_rules = f"under the {self._slug(STORY_MAP)} rules", f"under the {self._slug(SCENARIOS)} rules"
        if not headings:
            on_map = " and ".join(map_lines)
            return on_map, (f"to rename it, change {on_map} {map_rules}; no scenarios file holds it yet: a change inside "
                            f"it writes one {scenario_rules}")
        in_scenarios = " and ".join(headings)
        inside = f"to change something inside it, change {in_scenarios} {scenario_rules}"
        if not map_lines:
            return headings[0], f"{inside}; to rename it, change {in_scenarios} {scenario_rules}; no story map line holds it"
        on_map = " and ".join(map_lines)
        return headings[0], f"{inside}; to rename it, change both {on_map} {map_rules} and {in_scenarios} {scenario_rules}"

    def _story_places(self, story: "Node") -> tuple[List[str], List[str]]:
        """The markdown lines that write story, split by the graph's edges from it to its scenarios: its headings in a
        file that holds one of its scenarios, and the rest, its line on the story map."""
        holding = {place.file for scenario in self._tree.scenarios(story) for place in self._places_of(scenario)}
        written = [place for place in dict.fromkeys(self._places_of(story)) if Path(place.file).suffix.lower() in MARKDOWN_SUFFIXES]
        headings = [self._written_at(story, place) for place in written if place.file in holding]
        on_map = [self._written_at(story, place) for place in written if place.file not in holding]
        return list(dict.fromkeys(headings)), list(dict.fromkeys(on_map))

    def _slug(self, name: str) -> str:
        """The slug of the Stories fidelity called name, as the session's Stories practice names it."""
        return next((fidelity.slug for fidelity in self._stories if fidelity.name == name), name)

    def _kind_of(self, node: "Node") -> str:
        if node.type in STEP_TYPES:
            return "Step"
        if node.type == EXAMPLE_TYPE:
            return "Outline example"
        return node.type_label

    def _label_of(self, node: "Node") -> str:
        if node.type in STEP_TYPES:
            keyword = str(node.get_fact("keyword") or node.type)
            return f"{keyword} {plain_words(self._tree.step_text(node))}"
        return node.name

    def _under(self, node: "Node") -> str:
        scenario = self._tree.scenario_of(node) if node.type != EXAMPLE_TYPE else self._graph.edges.direct_parent(node)
        story = self._tree.story_of(node)
        parts = []
        if scenario is not None and scenario is not node and scenario.type in ("Scenario", "Background"):
            parts.append(f"scenario {scenario.name!r}")
        if story is not None and story is not node:
            parts.append(f"story {story.name!r}")
        return f" of {' in '.join(parts)}" if parts else ""

    def _written_in(self, node: "Node") -> str:
        """The markdown file that writes node, from the work root, with the line it is written on, as the graph keeps
        them: the heading a story or sub-epic is written under in its scenarios file, else the markdown place node was
        read from or is written again in, such as a scenario's heading or a step's line, else the story map's line for
        an epic or a story with no scenarios file; empty when no markdown file writes it."""
        place = next((place for place in self._places_of(node) if Path(place.file).suffix.lower() in MARKDOWN_SUFFIXES), None)
        return self._written_at(node, place) if place is not None else ""

    def _written_at(self, node: "Node", place: "Location") -> str:
        """place, where node is written, from the work root, with its line."""
        root = node.source.root if node.source is not None and node.source.root else self._source_root
        written = self._from_root(Path(root) / place.file)
        return f"{written}#L{place.line}" if place.line else written

    def _places_of(self, node: "Node") -> List["Location"]:
        """Where node is written, its headings in other files first: its practice's headings (``headings_of``), then
        its own file and each other format it is written in (``Node.places``)."""
        headings = node.practice.reading.headings_of(node) if node.practice is not None else []
        return [*headings, *node.places.values()] if node.source is not None else list(headings)

    @property
    def _source_root(self) -> Path:
        """The folder the graph names Stories' files from."""
        return Path(self._tree.stories.in_graph.source_root)

    def _code_file(self, node: "Node") -> str:
        """The file the graph read node from, from the work root, when it is not markdown: the story test in code."""
        if node.source is None or not node.source.file or node.source.file.endswith(".md"):
            return ""
        return self._from_root(self._source_root / node.source.file)

    def _from_root(self, path: Path) -> str:
        resolved = path.resolve()
        try:
            return resolved.relative_to(self._work_root).as_posix()
        except ValueError:
            return resolved.as_posix()

