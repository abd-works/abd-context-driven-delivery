"""The stories and test runs the end-to-end reports are drawn from, read from the knowledge graph: each sub-epic whose
browser story tests sit in a folder under `story_tests/`, its stories (those with no scenario or no run too), their
scenarios, and each scenario's steps, every one with its path and the file and line it is written at, and what a
step's relationship edges reach, such as the screen it is shown on or the operation it invokes; then the sub-epic's test
runs, which the graph loads only when asked for, each with its report and each result with the path of the step it
tested.

The reports (`report/`) read it from `story-tree.json` beside the runs, and pair a run's steps by the path of the
step each tested, so a step renamed since the accepted run keeps its baseline."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.location import Location

TREE_FILE = "story-tree.json"
STORY_TESTS = "story_tests"
BROWSER_TEST_ENDING = ".story.ui.spec.ts"
# The node types of the story map the tree is drawn from, as the Stories practice reads them.
SUB_EPIC_TYPE = "SubEpic"
STORY_TYPE = "Story"
SCENARIO_TYPE = "Scenario"
STEP_TYPES = ("Given", "When", "Then", "And", "But")
# The test runs the graph loads only when asked for, each holding its results, and what a run and a result keep.
TEST_RUN_TYPE = "TestRun"
RESULTS_EDGE = "results"
DIRECT = "direct"


class Link(TypedDict):
    """What one relationship edge of a step reaches: its kind, the node's type and name, the class an operation belongs
    to, and where the node is written."""

    kind: str
    type: str
    name: str
    owner: str
    place: str


class TreeStep(TypedDict):
    path: str
    keyword: str
    text: str
    place: str
    links: list[Link]


class TreeResult(TypedDict):
    """One step a run took: its key as the run wrote it, and the path of the step it tested, empty for none."""

    key: str
    step: str


class TreeRun(TypedDict):
    name: str
    report: str
    accepted: bool
    results: list[TreeResult]


class TreeScenario(TypedDict):
    path: str
    name: str
    place: str
    steps: list[TreeStep]


class TreeStory(TypedDict):
    path: str
    name: str
    place: str
    scenarios: list[TreeScenario]


class TreeEpic(TypedDict):
    path: str
    name: str


class TreeSubEpic(TypedDict):
    folder: str
    path: str
    name: str
    epic: TreeEpic
    place: str
    stories: list[TreeStory]
    runs: list[TreeRun]


class E2eStoryTree:
    """The story tree of every sub-epic with browser story tests, read from graph, its places written from project."""

    def __init__(self, graph: Graph, project: Path) -> None:
        self._graph = graph
        self._project = Path(project).resolve()
        self._runs: list[Node] = []

    def write(self, results_root: Path) -> Path:
        """Write the tree to `story-tree.json` in results_root, the folder the runs are kept under; answer the file."""
        results_root.mkdir(parents=True, exist_ok=True)
        file = results_root / TREE_FILE
        shown = self._files_shown
        self._graph.reads.open_files(shown)
        self._graph.reads.open_files([linked for practice in self._graph.practices.opened.values() for linked in practice.reading.files_linked_in(shown)])
        self._runs = self._graph.practices.load_on_demand(TEST_RUN_TYPE)
        file.write_text(json.dumps({"sub_epics": self.sub_epics}, indent=2) + "\n", encoding="utf-8")
        return file

    @property
    def _files_shown(self) -> list[Path]:
        """Each file of the sub-epics' folders that hold a browser story test: a graph opened by names holds none of
        their scenarios and steps until they are read, and the tree would show no sub-epic. Then the documents those
        files link are read, whose classes the steps show (``PracticeReading.files_linked_in``)."""
        tests = self._project / STORY_TESTS
        folders = {tests.joinpath(*test.relative_to(tests).parts[:2]) for test in tests.glob(f"*/*/**/*{BROWSER_TEST_ENDING}")}
        return [file for folder in sorted(folders) for file in sorted(folder.rglob("*")) if file.is_file()]

    @property
    def sub_epics(self) -> list[TreeSubEpic]:
        """Each sub-epic a scenario under `story_tests/<epic>/<sub-epic>/` belongs to, by that folder, in folder order."""
        folders: dict[str, Node] = {}
        for practice in self._graph.practices.opened.values():
            for scenario in practice.reading.in_graph.nodes(SCENARIO_TYPE):
                folder = self._folder_of(scenario)
                sub_epic = self._graph.edges.nearest_of_type(scenario, SUB_EPIC_TYPE)
                if folder and sub_epic is not None:
                    folders.setdefault(folder, sub_epic)
        return [self._sub_epic(folder, node) for folder, node in sorted(folders.items())]

    def _sub_epic(self, folder: str, node: Node) -> TreeSubEpic:
        epic = self._graph.edges.direct_parent(node)
        return {"folder": folder, "path": node.path, "name": node.name,
                "epic": {"path": epic.path if epic else "", "name": epic.name if epic else ""},
                "place": self._place(node), "stories": [self._story(story) for story in self._children(node, (STORY_TYPE,))],
                "runs": [self._run(run) for run in self._runs if run.get_fact("sub_epic_folder") == folder]}

    def _run(self, node: Node) -> TreeRun:
        results = self._graph.edges.from_parent(RESULTS_EDGE, node)
        return {"name": node.name, "report": str(node.get_fact("report", "")), "accepted": bool(node.get_fact("accepted", False)),
                "results": [{"key": str(edge.child.get_fact("key", "")), "step": str(edge.child.get_fact("step", "") or "")} for edge in results]}

    def _story(self, node: Node) -> TreeStory:
        return {"path": node.path, "name": node.name, "place": self._place(node),
                "scenarios": [self._scenario(scenario) for scenario in self._children(node, (SCENARIO_TYPE,))]}

    def _scenario(self, node: Node) -> TreeScenario:
        return {"path": node.path, "name": node.name, "place": self._place(node),
                "steps": [self._step(step) for step in self._children(node, STEP_TYPES)]}

    def _step(self, node: Node) -> TreeStep:
        return {"path": node.path, "keyword": node.type, "text": node.name, "place": self._place(node), "links": self._links(node)}

    def _links(self, node: Node) -> list[Link]:
        """What each relationship edge leaving node reaches."""
        edges = self._graph.practices.part_of(node.practice).edge_index
        return [{"kind": edge.kind, "type": edge.child.type, "name": edge.child.name, "owner": str(edge.child.get_fact("owner", "") or ""),
                 "place": self._place(edge.child)}
                for kind, edge_type in edges.types.items() if edge_type.display != DIRECT for edge in edges.from_parent(kind, node)]

    def _children(self, node: Node, types: tuple[str, ...]) -> list[Node]:
        """The nodes of types that direct edges hang under node, in the order they were recorded."""
        edges = self._graph.practices.part_of(node.practice).edge_index
        return [edge.child for kind, edge_type in edges.types.items() if edge_type.display == DIRECT
                for edge in edges.from_parent(kind, node) if edge.child.type in types]

    def _folder_of(self, node: Node) -> str:
        """`<epic>/<sub-epic>` of the folder under `story_tests/` node is written in, or nothing outside it."""
        for place in node.places.values():
            parts = self._written(node, place).split("/")
            if len(parts) > 3 and parts[0] == STORY_TESTS:
                return "/".join(parts[1:3])
        return ""

    def _place(self, node: Node) -> str:
        """`<file>:<line>` of where node is written, its file from the project; nothing for a node written nowhere."""
        return self._written(node, node.places[next(iter(node.places))]) if node.source is not None else ""

    def _written(self, node: Node, place: Location) -> str:
        root = Path(node.practice.reading.in_graph.source_root or self._project)
        file = (root / place.file).resolve()
        named = file.relative_to(self._project).as_posix() if file.is_relative_to(self._project) else file.as_posix()
        return f"{named}:{place.line}" if place.line else named
