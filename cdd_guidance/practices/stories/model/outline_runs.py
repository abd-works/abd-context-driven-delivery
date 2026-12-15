"""OutlineRuns. The scenarios a story test in code writes a Scenario Outline as when it writes each row of the outline's
Examples table as a scenario of its own, called by the outline's name and the row's cells: ``Open a board by its kind |
drawing | its cells``. A row's edit is written on the scenario that runs it, found by the path that name gives it."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.graph.change_log import RemovalPlaces

from cdd_guidance.practices.stories.model.moved_in_graph import MovedInGraph
from cdd_guidance.practices.stories.model.story_names_in_code import StoryNamesInCode

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph, Node

    from cdd_guidance.practices.stories.model.story_map import Example, Scenario

_PARTED = " | "
# A column of its row a step of an outline names, ``{kind}`` or ``<kind>``.
_COLUMN_NAMED = re.compile(r"\$?\{([^}]*)\}|<([^>]*)>")


class RunNotFound(LookupError):
    """A story test writes the rows of an outline as scenarios of their own, and none of them is called by the row an
    edit changed, as when a person worded one otherwise: its file is left as it was."""

    def __init__(self, run: str, files: list[str]) -> None:
        super().__init__(f"no scenario of {', '.join(files)} is called '{run}', though others of its outline are: give the one that runs that row this name, then synch")
        self.run, self.files = run, files


class OutlineRuns:
    """*OutlineRuns* is the scenarios the story tests of one code format write the rows of the outlines of the story at
    path as, in a practice's graph."""

    def __init__(self, graph: Graph, practice: str, format: str, story: str) -> None:
        self._graph = graph
        self._practice = practice
        self._format = format
        self._story = story

    @staticmethod
    def called(example: Example) -> str:
        """What a story test calls the scenario that runs example, a row of an outline: the outline's name and each of
        the row's cells, in its columns' order, as a reader says it, the marks around its words left out."""
        return _PARTED.join([example.scope.name, *OutlineRuns._cells_said(example).values()])

    @staticmethod
    def _cells_said(example: Example) -> dict[str, str]:
        """Each cell of example as a reader says it, by its column."""
        # The markdown of a story map imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.markup import plain_words

        return {column: plain_words(str(cell)) for column, cell in example.cells().items() if column != "group"}

    def scenario_of(self, example: Example) -> Scenario:
        """The scenario that runs example: its outline's steps, each column they name said as the row's cell."""
        cells = self._cells_said(example)
        run = example.scope.clone()
        run.name, run.is_outline, run.read_path = self.called(example), False, self._path(self.called(example))
        run.examples.clear()
        for step in [each for step in run.steps for each in (step, *step.ands)]:
            step.text = _COLUMN_NAMED.sub(lambda named: cells.get((named.group(1) or named.group(2) or "").strip(), named.group(0)), step.text)
        return run

    def lacking(self, outline: Scenario) -> list[Example]:
        """Each row of outline that no scenario runs, where a story test writes others of its rows so; none where none
        does, as when a story test carries the rows on a comment line."""
        written = {node.path for node in self.of(outline.name)}
        return [example for example in outline.examples.values() if written and example.outline_row and self._path(self.called(example)) not in written]

    def of(self, outline: str) -> list[Node]:
        """The node of each scenario a story test writes a row of the outline called outline as."""
        return [node for node in self._in_graph.nodes("Scenario") if node.path.rpartition("/")[0] == self._story and node.name.startswith(f"{outline}{_PARTED}") and self._format in node.places]

    def renamed(self, run: str, now: str) -> None:
        """Call the scenario run now, in each story test that writes it, in each list that names it there, and on the
        graph; nothing once one is called now, as when a later edit of the row was written first. Refused
        (*RunNotFound*) when the story tests call none of its outline's scenarios run."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        if run == now or any(node.path == self._path(now) for node in self.of(now.partition(_PARTED)[0])):
            return
        held = self._held(run)
        for node in held:
            self._names.replayed_as(node.places[self._format].file, run, now)
            Scenario(node.name).rendered_on(node, node.places[self._format], "rename", {"name": now})
        if held:
            MovedInGraph(self._in_graph, held[0].places[self._format].file).renamed({held[0].path: now})

    def taken_out(self, run: str, change: NodeChange) -> bool:
        """Take the scenario run out of each story test that writes it, for change, the removal of its row, as a
        scenario's own removal is written there (``Scenario.removed_from_code``); whether each still held it. Refused
        (*RunNotFound*) as ``renamed`` is."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        held = self._held(run)
        files = {self._format: [node.places[self._format].file for node in held]}
        removal = replace(change, node_path=self._path(run), node_name=run, written_at=RemovalPlaces(code=files))
        return Scenario.removed_from_code(self._graph, removal, self._format)

    def _held(self, run: str) -> list[Node]:
        """The node of the scenario run in each story test; refused (*RunNotFound*) when others of its outline are
        written and it is not."""
        path = self._path(run)
        others = self.of(run.partition(_PARTED)[0])
        held = [node for node in others if node.path == path]
        if others and not held:
            raise RunNotFound(run, sorted({node.places[self._format].file for node in others}))
        return held

    def _path(self, run: str) -> str:
        return f"{self._story}/{Name(run).kebab}"

    @property
    def _names(self) -> StoryNamesInCode:
        return StoryNamesInCode(self._graph, self._graph.practices.named(self._practice), self._format)

    @property
    def _in_graph(self) -> Any:
        return self._graph.practices.named(self._practice).reading.in_graph
