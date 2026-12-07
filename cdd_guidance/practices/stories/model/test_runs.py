"""The test runs of the stories, read into the knowledge graph only when asked for: each end-to-end run a Test Run node,
holding a Test Result node for each step it took. A result belongs, by identity, to the step it tested and to that
step's scenario, story, sub-epic and epic, and carries its screen and the rest of what the run recorded of it; the
step's own node carries no screenshot, so one run is compared with another, the accepted one, result by result. A run
names its report, the page drawn from it.

A run is the folder `.sessions/<release>/e2e-test-results/<epic>/<sub-epic>/<run>/` that holds its `results.json`, one
entry per step, as the step capture hook and a walk by hand write it. An entry names the place it ran from (the spec
file and line of its `step(...)` call, or the scenarios file and line a walk names); its step is the step written there,
unless the entry already keeps the identity of the step it ran, which it keeps once its run was reviewed, so a step that
moved in its file since still finds its results."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph import Node, Source
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading

TEST_RUN_TYPE = "TestRun"
TEST_RESULT_TYPE = "TestResult"
TEST_RUN_TYPES = frozenset({TEST_RUN_TYPE, TEST_RESULT_TYPE})
RESULTS_EDGE = "results"
TESTED_EDGE = "tested"
RESULTS_FILE = "results.json"
REPORT_FILE = "report.html"
BASELINE_FILE = "baseline.json"
# `<release>/e2e-test-results/<epic>/<sub-epic>/<run>/results.json` under the sessions folder.
RUN_RESULTS = Path(".sessions") / "*" / "e2e-test-results" / "*" / "*" / "*" / RESULTS_FILE
# The story map's node types a result names its step's place in, from the step up.
TESTED_TYPES = (("scenario", "Scenario"), ("story", "Story"), ("sub_epic", "SubEpic"), ("epic", "Epic"))


class TestRunUnreadable(ValueError):
    """A run's results.json that is not a list of step entries, named by its file."""

    def __init__(self, file: Path, reason: str) -> None:
        super().__init__(f"the test run results at {file} cannot be read: {reason}")
        self.file = file


class TestRuns:  # id:cl-6bfxn0
    """The test runs one Stories reading reads into its graph when asked for (``read``), in place of those read before."""

    def __init__(self, reading: StoriesReading) -> None:
        self._reading = reading
        self._part = reading.in_graph
        self._graph = reading.graph

    def read(self) -> list[Node]:
        """Read every run under the reading's source root; answer the runs."""
        self._forget()
        root = Path(self._part.source_root)
        steps = self._steps_by_place()
        return [self._read_run(results, root, steps) for results in sorted(root.glob(RUN_RESULTS.as_posix()))]

    def _forget(self) -> None:
        """Drop the runs and results read before, with their edges."""
        held = {id(node) for kind in TEST_RUN_TYPES for node in self._part.nodes(kind)}
        if held:
            self._part.edge_index.drop(lambda edge: id(edge.parent) in held or id(edge.child) in held)
            self._part.drop(held)

    def _steps_by_place(self) -> dict[str, Node]:
        """Each step by every `<file>:<line>` it is written at, its file from the source root."""
        found: dict[str, Node] = {}
        for step in self._reading.steps():
            for place in step.places.values():
                found.setdefault(f"{place.file}:{place.line}", step)
        return found

    def _read_run(self, results: Path, root: Path, steps: dict[str, Node]) -> Node:
        folder = results.parent
        relative = results.relative_to(root).as_posix()
        run = self._part.add_file(TEST_RUN_TYPE, relative, folder.name)
        parts = folder.relative_to(root).parts
        run.set_facts({"release": parts[1], "sub_epic_folder": f"{parts[3]}/{parts[4]}",
                       "report": (folder / REPORT_FILE).relative_to(root).as_posix(), "accepted": self._accepted(folder)})
        for number, entry in enumerate(self._entries(results), start=1):
            self._read_result(run, relative, number, entry, steps)
        return run

    def _entries(self, results: Path) -> list[dict]:
        try:
            entries = json.loads(results.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as unreadable:
            raise TestRunUnreadable(results, str(unreadable)) from unreadable
        if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
            raise TestRunUnreadable(results, "it is not a list of step entries")
        return entries

    def _accepted(self, folder: Path) -> bool:
        """Whether the run is the one its sub-epic accepted as its baseline."""
        baseline = folder.parent / BASELINE_FILE
        return baseline.exists() and json.loads(baseline.read_text(encoding="utf-8")).get("run") == folder.name

    def _read_result(self, run: Node, relative: str, number: int, entry: dict, steps: dict[str, Node]) -> None:
        node_id = f"{run.node_id}:{number}"
        source = Source.whole_file(relative, self._part.source_root)
        result = Node(self._reading.practice, NodeIdentity(type=TEST_RESULT_TYPE, node_id=node_id, name=str(entry.get("step") or entry.get("key") or "")), source)
        result = self._part.add(result, node_id, Location(relative))
        folder = Path(relative).parent.as_posix()
        screen = str(entry.get("screenshot") or "")
        result.set_facts({"key": str(entry.get("key") or ""), "screen": f"{folder}/{screen}" if screen else "", "by": str(entry.get("by") or ""),
                          "result": str(entry.get("result") or ""), "verdict": str(entry.get("verdict") or ""), "reason": str(entry.get("reason") or ""),
                          "place": str(entry.get("place") or "")})
        self._graph.edges.link(RESULTS_EDGE, run, result)
        step = self._tested(entry, steps)
        if step is not None:
            self._belongs_to(result, step)

    def _tested(self, entry: dict, steps: dict[str, Node]) -> Node | None:
        """The step entry ran: the one whose identity it keeps, else the one written where it ran from."""
        kept = str(entry.get("identity") or "")
        if kept:
            return self._part.node_with_identity(kept)
        return steps.get(str(entry.get("place") or ""))

    def _belongs_to(self, result: Node, step: Node) -> None:
        """Link result to the step it tested, and name by identity that step and the scenario, story, sub-epic and epic
        above it."""
        self._graph.edges.relate(TESTED_EDGE, result, step)
        identities = {"step": step.identity}
        for fact, node_type in TESTED_TYPES:
            above = self._graph.edges.nearest_of_type(step, node_type)
            identities[fact] = above.identity if above is not None else ""
        result.set_facts(identities)
