"""OutlineRuns. The scenarios a story test in code writes a Scenario Outline as when it writes each row of the outline's
Examples table as a scenario of its own, called by the outline's name and the row's cells: ``Open a board by its kind |
drawing | its cells``. A row's edit is written on the scenario that runs it, found by the path that name gives it."""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.graph.change_log import RemovalPlaces

from cdd_guidance.practices.stories.model.moved_in_graph import MovedInGraph
from cdd_guidance.practices.stories.model.said_otherwise import StepInCode, is_said
from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, every_call, story_calls
from cdd_guidance.practices.stories.model.story_names_in_code import StoryNamesInCode
from cdd_guidance.practices.stories.model.written_in_every import written_in_every

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph, Node

    from cdd_guidance.practices.stories.model.story_map import Background, Example, Scenario, Step
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

_PARTED = " | "
# The place of a step under its scenario, at the end of its path: ``step-2``, or ``step-2/step-1`` for one chained.
_STEP_PLACE = re.compile(r"step-\d+(?:/step-\d+)?$")
# A column of its row a step of an outline names, ``{kind}`` or ``<kind>``.
_COLUMN_NAMED = re.compile(r"\$?\{([^}]*)\}|<([^>]*)>")


class RunNotFound(LookupError):
    """A story test writes the rows of an outline as scenarios of their own, none of them called by the row an edit
    changed and one, stray, called by no row, as when a person worded the row's otherwise: its file is left as it was."""

    def __init__(self, run: str, stray: str, file: str) -> None:
        super().__init__(
            f"{file} holds no scenario called '{run}', and one, '{stray}', that no row of its outline names: "
            "if it runs the row changed, rename it to the first; if it runs no row, give it a name of its own, not opening with the outline's; then synch"
        )
        self.run, self.stray, self.file = run, stray, file


class RunOfNoExample(LookupError):
    """A story test writes the rows of an outline as scenarios of their own, one of them called by no row the outline
    holds, so what an edit of the outline's steps makes it say is not known: no scenario of the outline is written."""

    def __init__(self, run: str, file: str) -> None:
        super().__init__(f"the scenario '{run}' of {file} is called by no example its outline holds: give it the name of the example it runs, or, if it runs none, a name of its own, not opening with the outline's; then synch")
        self.run, self.file = run, file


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

    @staticmethod
    def said_by(example: Example, words: str) -> str:
        """words of a step or a given of example's outline, each column they name said as the row's cell."""
        return OutlineRuns._filled(words, OutlineRuns._cells_said(example))

    @staticmethod
    def said_in(run: str, example: Example, words: str) -> str:
        """words, as ``said_by`` says them, with the cells example had when the scenario that runs it was called run."""
        cells = run[len(example.scope.name) + len(_PARTED):].split(_PARTED)
        return OutlineRuns._filled(words, dict(zip(OutlineRuns._cells_said(example), cells)))

    @staticmethod
    def _filled(words: str, cells: dict[str, str]) -> str:
        return _COLUMN_NAMED.sub(lambda named: cells.get((named.group(1) or named.group(2) or "").strip(), named.group(0)), words)

    @staticmethod
    def background_of(example: Example, background: Background) -> Background:
        """background, of example's outline, as the scenario that runs example starts from it."""
        said = background.clone()
        for step in said.steps:
            for each in (step, *step.ands):
                each.text = OutlineRuns.said_by(example, each.text)
        return said

    def scenario_of(self, example: Example) -> Scenario:
        """The scenario that runs example: its outline's steps and the givens of its own Background, each column they
        name said as the row's cell, at the path its name gives it under the outline's story, and each step at its place
        there."""
        run = example.scope.clone()
        run.name, run.is_outline, run.read_path, run.parent = self.called(example), False, self._path(self.called(example)), example.scope.parent
        run.examples.clear()
        for place, step in enumerate(run.steps, start=1):
            step.read_path = f"{run.read_path}/step-{place}"
            for chained, each in enumerate(step.ands, start=1):
                each.read_path = f"{step.read_path}/step-{chained}"
            for each in (step, *step.ands):
                each.text = self.said_by(example, each.text)
        own = example.scope.own_backgrounds()
        run.backgrounds = [self.background_of(example, each) if each in own else copied for each, copied in zip(example.scope.backgrounds, run.backgrounds)]
        return run

    def scenarios_of(self, outline: Scenario) -> list[Scenario]:
        """The scenario of each row of outline a story test writes so (``scenario_of``, ``rows_run``)."""
        return [self.scenario_of(row) for row in self.rows_run(outline).values()]

    def rows_run(self, outline: Scenario) -> dict[str, Example]:
        """Each row of outline a story test writes as a scenario, by that scenario's path. Refused (*RunOfNoExample*)
        when a story test writes one no row gives its name."""
        if (stray := self._stray(outline)) is not None:
            raise RunOfNoExample(stray.name, stray.places[self._format].file)
        return self.rows_written(outline)

    def rows_written(self, outline: Scenario) -> dict[str, Example]:
        """Each row of outline a story test writes as a scenario, by that scenario's path, one no row gives its name
        left out."""
        written = {node.path for node in self.of(outline.name)}
        return {path: row for path, row in self._rows(outline).items() if path in written}

    def _rows(self, outline: Scenario) -> dict[str, Example]:
        """Each row of outline, by the path of the scenario that runs it."""
        return {self._path(self.called(example)): example for example in outline.examples.values() if example.outline_row}

    def _stray(self, outline: Scenario) -> Node | None:
        """The first scenario a story test writes as a row of outline that no row gives its name; none when each is."""
        return self._called_by_none(outline, set(self._rows(outline)))

    def _called_by_none(self, outline: Scenario, known: set[str]) -> Node | None:
        """The first scenario a story test writes as a row of outline at none of the paths known. The story test that
        writes one is read again before it is answered, since a person told of it may have given it its name there."""
        stray = self._first_not_at(outline, known)
        if stray is None:
            return None
        outline.story_map.opened.story_tests_read_again({stray.places[self._format].file})
        return self._first_not_at(outline, known)

    def _first_not_at(self, outline: Scenario, known: set[str]) -> Node | None:
        return next((node for node in self.of(outline.name) if node.path not in known), None)

    def outline_renamed(self, old: str, new: str) -> None:
        """Call the scenario of each row of the outline called old by its new name, the row's cells as they were."""
        for run in dict.fromkeys(self._written(old).values()):
            self.renamed(run, f"{new}{run[len(old):]}")

    def outline_taken_out(self, change: NodeChange) -> bool:
        """Take the scenario of each row out of each story test that writes it, for change, the removal of their
        outline; whether each still held it."""
        return all([self.taken_out(run, change) for run in dict.fromkeys(node.name for node in self.of(change.node_name))])

    def blocks_of(self, outline: Scenario, step: Step) -> list[StoryTestBlock]:
        """The block of step, and of each step chained onto it, in the scenario a story test writes for each row of
        outline."""
        place, opened = step.read_path[len(outline.read_path):], outline.story_map.opened
        places = [place, *(f"{place}/step-{at}" for at in range(1, len(step.ands) + 1))]
        alone = {(file, line) for file, lines in self.said_otherwise(outline, [step, *step.ands]) for line, _ in lines}
        blocks = [block for run in dict.fromkeys(node.path for node in self.of(outline.name)) for each in places for block in opened.story_test_blocks(f"{run}{each}", self._format)]
        return [block for block in blocks if (block.file, block.line) not in alone]

    def said_otherwise(self, outline: Scenario, steps: list[Step]) -> list[tuple[str, list[tuple[int, str]]]]:
        """Each story test beside the line it writes at the place of one of steps in the scenario of a row of
        outline, where that says another step (``_says_at``), so an edit of the step leaves it alone."""
        found: dict[str, dict[int, str]] = {}
        opened = outline.story_map.opened
        for run in (self.scenario_of(row) for row in self.rows_written(outline).values()):
            for file in dict.fromkeys(place.file for _, place in opened.code_places_of(run.read_path, self._format)):
                for each in steps:
                    place = _step_place(each.read_path)
                    held = self._step_at(run, file, place)
                    if held is not None and not self._says_at(run, file, place, each.text):
                        found.setdefault(file, {})[held.line] = held.words
        return [(file, sorted(lines.items())) for file, lines in found.items()]

    def _says_at(self, run: Scenario, file: str, place: str, words: str, taken: int = 0) -> bool:
        """Whether the step file writes at place in run, the scenario of a row, is the one that says words on its
        outline: where file writes as many steps as run has, and taken, those an edit just took out of it, whatever file
        calls it, else only where it says them, since another step stands there otherwise."""
        written = sum(len(chain) for chain in run.steps_written_in_code(self._format, file))
        held = self._step_at(run, file, place)
        return written == taken + sum(1 + len(step.ands) for step in run.steps) or (held is not None and is_said(words, held.words))

    def _step_at(self, run: Scenario, file: str, place: str) -> StepInCode | None:
        """The step file writes at place, ``step-2`` or ``step-2/step-1``, in run; none when it writes none there."""
        first, _, chained = place.partition("/")
        chains = run.steps_written_in_code(self._format, file)
        at, under = int(first.rpartition("-")[2]), int(chained.rpartition("-")[2]) if chained else 0
        return chains[at - 1][under] if at <= len(chains) and under < len(chains[at - 1]) else None

    def lacking(self, outline: Scenario) -> list[Example]:
        """Each row of outline that no scenario runs, where a story test writes others of its rows so; none where none
        does, as when a story test carries the rows on a comment line."""
        written = {node.path for node in self.of(outline.name)}
        return [example for example in outline.examples.values() if written and example.outline_row and self._path(self.called(example)) not in written]

    def of(self, outline: str) -> list[Node]:
        """The node of each scenario a story test writes a row of the outline called outline as."""
        return [node for node in self._of_story if node.name.startswith(f"{outline}{_PARTED}")]

    @property
    def _of_story(self) -> list[Node]:
        """The node of each scenario of the story a story test of the format writes."""
        return [node for node in self._in_graph.nodes("Scenario") if node.path.rpartition("/")[0] == self._story and self._format in node.places]

    def renamed(self, run: str, now: str, outline: Scenario | None = None) -> None:
        """Call the scenario run now, in each story test that writes it, in each list that names it there, and on the
        graph; nothing once one is called now, as when a later edit of the row was written first, or where no story test
        writes the row. Which a story test calls it is read there, not on the graph, whose one node of a scenario written
        in several languages has the new name once the first of them is written. Refused (*RunNotFound*) as ``_held`` is, for outline, the one that holds the row."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        if run == now or now in self._written(now.partition(_PARTED)[0]).values():
            return
        held = self._held(run, outline)
        for node in held:
            self._names.replayed_as(node.places[self._format].file, node.path, f"{node.path.rpartition('/')[0]}/{Name(now).title_slug}")
            Scenario(node.name).rendered_on(node, node.places[self._format], "rename", {"name": now})
        former = {node.path: now for node in held if node.name != now}
        if former and not MovedInGraph(self._in_graph, held[0].places[self._format].file).renamed(former):
            # A scenario another language's story test is already read with the new name of takes these places too.
            self._graph.reads.refresh([str(Path(self._in_graph.source_root) / node.places[self._format].file) for node in held], checks=False)

    @staticmethod
    def called_by_row(outline: Scenario) -> dict[str, str]:
        """What a story test calls the scenario that runs each row of outline, by the row's name."""
        return {example.name: OutlineRuns.called(example) for example in outline.examples.values() if example.outline_row}

    def columns_written(self, before: dict[str, str], outline: Scenario) -> bool:
        """Call the scenario of each row of outline by its cells as they now stand, before saying what each was called,
        by the row's name, before an edit of the columns of its table. Refused (*RunOfNoExample*), with none of them
        renamed, when a story test writes one no row gives its name, before the edit or after it."""
        now = self.called_by_row(outline)
        known = {self._path(called) for called in (*before.values(), *now.values())}
        stray = self._called_by_none(outline, known)
        if stray is not None:
            raise RunOfNoExample(stray.name, stray.places[self._format].file)
        left = {before[row]: called for row, called in now.items() if before.get(row, called) != called}
        while left:
            # One called as another is to be called waits for that one; where each waits, one steps aside.
            run = next((run for run, called in left.items() if called not in left), None)
            if run is None:
                run, called = left.popitem()
                self.renamed(run, aside := f"{called}{_PARTED}moved aside")
                left[aside] = called
                continue
            self.renamed(run, left.pop(run))
        return True

    def steps_saying(self, example: Example, column: str) -> list[Step]:
        """Each step of the scenario that runs example whose words name column, saying the cells as they are now."""
        return [step for _, step in self._said_with(self.scenario_of(example), example, column)]

    @staticmethod
    def _said_with(run: Scenario, example: Example, column: str) -> list[tuple[Step, Step]]:
        """Each step of example's outline whose words name column, beside that step of run, the scenario of example."""
        templates = [each for step in example.scope.steps for each in (step, *step.ands)]
        said = [each for step in run.steps for each in (step, *step.ands)]
        return [(template, step) for template, step in zip(templates, said) if column in columns_named(template.text)]

    def cell_written(self, run: str, example: Example, column: str) -> bool:
        """Write the cell of example under column in the scenario run, which ran example before the edit: its name
        (``renamed``), each step that says the cell and each given of its own Background that does (*BackgroundInCode*
        ``cell_written``), the code in each left as it was; whether each was written."""
        # The module of a Background in code imports this one.
        from cdd_guidance.practices.stories.model.background_in_code import BackgroundInCode

        self.renamed(run, self.called(example), example.scope)
        opened = example.story_map.opened
        now = self.scenario_of(example)
        steps = []
        for template, step in self._said_with(now, example, column):
            held, before = {place.file for _, place in opened.code_places_of(step.read_path, self._format)}, self.said_in(run, example, template.text)
            # A line that says another step is left as it is.
            if all(self._says_at(now, file, _step_place(step.read_path), before) for file in held):
                steps.append(step)
        files = {place.file for step in steps for _, place in opened.code_places_of(step.read_path, self._format)}
        written = all([step.rendered_in_code(step.read_path, self._format, "step_said", {"keyword": step.keyword, "text": step.words_in_code}) for step in steps])
        if files:
            opened.story_tests_read_again(files)
        return BackgroundInCode(example.scope).cell_written(self._format, run, example, column) and written

    def taken_out(self, run: str, change: NodeChange, outline: Scenario | None = None) -> bool:
        """Take the scenario run out of each story test that writes it, for change, the removal of its row, as a
        scenario's own removal is written there (``Scenario.removed_from_code``); whether each still held it, which is
        so where none writes it, as once a person took it out. Refused (*RunNotFound*) as ``_held`` is, for outline, the
        one that held the row."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        held = self._held(run, outline)
        if not held:
            return True
        files = {self._format: [node.places[self._format].file for node in held]}
        removal = replace(change, node_path=self._path(run), node_name=run, written_at=RemovalPlaces(code=files))
        return Scenario.removed_from_code(self._graph, removal, self._format)

    def step_edited(self, outline: Scenario, change: NodeChange, step: Step | None = None) -> bool:
        """Write change, an edit of outline's steps, in the scenario of each of its rows: step, as it now says, with the
        row's cells in it; a step added; or the step at the place change names taken out or moved. Whether each was
        written: all of them are, or none (*WrittenInEvery*), and the first story test that could not be is kept as the
        one the edit waits for. The story tests are then read again, since no scenarios file holds those scenarios.
        Refused as ``scenarios_of`` is, before any is written."""
        runs = self.scenarios_of(outline)
        if not runs:
            return True
        opened = outline.story_map.opened
        files = {run.read_path: sorted({place.file for _, place in opened.code_places_of(run.read_path, self._format)}) for run in runs}
        left = []

        def write() -> bool:
            left.extend(file for run in runs for file in files[run.read_path] if not self._step_edited_in(run, file, change, step))
            return not left

        if not written_in_every(self._graph, write):
            (step or outline).left_unwritten_in(self._format, left[0])
            return False
        opened.story_tests_read_again({file for held in files.values() for file in held})
        return True

    def _step_edited_in(self, run: Scenario, file: str, change: NodeChange, step: Step | None) -> bool:
        """Write change in run, the scenario of one row, in file, as ``step_edited`` does."""
        if change.operation in ("new_step", "new_continuation"):
            return run.steps_put_in_code(self._format, change.arguments["text"])
        place = _step_place(change.node_path)
        taken = 1 + len(step.ands if step is not None else ()) if change.operation == "remove" else 0
        if self._step_at(run, file, place) is not None and not self._says_at(run, file, place, change.node_name, taken):
            return True
        if change.operation == "remove":
            return run.step_gone_from_code(self._format, file, place) or run.step_taken_out_in_code(self._format, file, place)
        if change.operation == "move_before":
            return run.step_moved_in_code(self._format, file, place, _step_place(change.arguments["other"]))
        said = next((each for first in run.steps for each in (first, *first.ands) if each.read_path == f"{run.read_path}/{place}"), None)
        return said is not None and step is not None and step.rendered_in_code(said.read_path, self._format, "step_said", {"keyword": said.keyword, "text": said.words_in_code})

    def _held(self, run: str, outline: Scenario | None) -> list[Node]:
        """The node of the scenario run in each story test; none where no story test writes it. Refused (*RunNotFound*)
        when none does and one is written as a row of outline that no row gives its name, since that is most likely run,
        worded otherwise; outline is none where it has left the scenarios file too, and then nothing tells which is."""
        path = self._path(run)
        held = [node for node, called in self._written(run.partition(_PARTED)[0]).items() if self._path(called) == path]
        if not held and outline is not None and (stray := self._stray(outline)) is not None:
            raise RunNotFound(run, stray.name, stray.places[self._format].file)
        return held

    def _written(self, outline: str) -> dict[Node, str]:
        """What a story test of the format calls each scenario it writes a row of the outline called outline as."""
        written = {node: self._called_in_code(node) for node in self._of_story if _PARTED in node.name}
        return {node: called for node, called in written.items() if called.startswith(f"{outline}{_PARTED}")}

    def _called_in_code(self, node: Node) -> str:
        """What the story test of the format calls the scenario node; its name on the graph where the call does not say
        it in one piece."""
        place = node.places[self._format]
        lines = self._graph.file_texts.of(Path(self._in_graph.source_root) / place.file)
        opened, text = sum(len(line) for line in lines[: place.line - 1]), "".join(lines)
        try:
            calls = story_calls(text, place.file.endswith(".py"))
        except CodeNotRead:
            return node.name
        called = next((call.said for call in every_call(calls) if call.verb == "scenario" and call.start <= opened + len(lines[place.line - 1]) and call.start >= opened), None)
        return called or node.name

    def _path(self, run: str) -> str:
        return f"{self._story}/{Name(run).kebab}"

    @property
    def _names(self) -> StoryNamesInCode:
        return StoryNamesInCode(self._graph, self._graph.practices.named(self._practice), self._format)

    @property
    def _in_graph(self) -> Any:
        return self._graph.practices.named(self._practice).reading.in_graph


def columns_named(text: str) -> set[str]:
    """Each column of its examples text, the words of an outline's step, names."""
    return {(named.group(1) or named.group(2) or "").strip() for named in _COLUMN_NAMED.finditer(text)}


def column_renamed_in(text: str, column: str, name: str) -> str:
    """text, a step of an outline, with each place it names column naming name instead, in the marks it is written in."""
    return _COLUMN_NAMED.sub(lambda named: named.group(0).replace(column, name, 1) if (named.group(1) or named.group(2) or "").strip() == column else named.group(0), text)


def _step_place(path: str) -> str:
    """The place of the step at path under its scenario, ``step-2``; empty for the path of no step."""
    found = _STEP_PLACE.search(path)
    return found.group(0) if found else ""


def scenario_path_of(path: str) -> str:
    """The path of the scenario that holds the step at path."""
    return _STEP_PLACE.sub("", path).rstrip("/")
