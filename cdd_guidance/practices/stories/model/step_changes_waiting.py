"""StepChangesWaiting: the changes of one scenario's steps a story test in code has not written yet, each written on the
step it was made on. A step's path is its place among its scenario's steps, and the scenarios file, read as it is now,
gives the place a step has after every change; the story test still writes the steps as they stood before the first
change waiting. So a step is found in the story test by its place then, and what it says in the scenarios file by the
place the changes waiting bring it to, never by what it says (card d8a4494eed73)."""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.markdown.format import Format

from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.written_in_every import written_in_every

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph, Node

    from cdd_guidance.practices.stories.model.story_map import Scenario, Step

_PLACES = re.compile(r"/step-(\d+)(?:/step-(\d+))?$")
# The kind of a line chained onto a step, And or But.
_CONTINUED = "and"
# The changes of what a step says, which write its opening line again.
_SAID = ("rename", "edit_keyword", "change_actor", "link", "unlink", "relink")


@dataclass(eq=False)
class _StepHeld:
    """A step of the story test as the changes waiting move it: the kind it opens as, given, when, then, or ``and`` for a
    line chained onto a step, and the first line of its block; none for a step a change waiting adds."""

    kind: str
    line: int | None = None


class _StepsInTest:
    """The steps one story test writes a scenario as, each with the lines chained onto it, which each change waiting is
    made on in turn."""

    def __init__(self, scenario: Scenario, node: Node, at: Location, format: str) -> None:
        self.scenario = scenario
        self.node = node
        self.at = at
        # Whether a step added of the last step's type is chained onto it as an And (*StepChangesWaiting* ``_lines_up_in``).
        self.chains_same_kind = True
        self.chains =[[_StepHeld(_CONTINUED if chained else kind, line) for chained, (line, kind, _) in enumerate(chain)] for chain in scenario.steps_written_in_code(format, at.file)]

    @property
    def are_as_on_map(self) -> bool:
        """Whether they are as many and of the same kinds, in the same order, as the scenarios file writes now."""
        on_map = [[step.phase, *(_CONTINUED for _ in step.ands)] for step in self.scenario.steps]
        return [[step.kind for step in chain] for chain in self.chains] == on_map

    def chain_of(self, path: str) -> tuple[list[_StepHeld], int]:
        """The step at path with the lines chained onto it, and which of them path names, 0 for the step itself; no
        steps when they hold none there."""
        found = _PLACES.search(path)
        first, chained = (int(found.group(1)), int(found.group(2) or 0)) if found else (0, 0)
        chain = self.chains[first - 1] if 1 <= first <= len(self.chains) else []
        return (chain, chained) if chained < len(chain) else ([], 0)

    def on_map(self, step: _StepHeld) -> Step | None:
        """The scenarios file's step at the place step stands at; none once a change removed step."""
        for chain, own in zip(self.chains, self.scenario.steps):
            for held, each in zip(chain, (own, *own.ands)):
                if held is step:
                    return each
        return None

    def made(self, change: NodeChange) -> _StepHeld | None:
        """Make change, one of a step or a step added, on them, and answer the step it was made on or added; none when
        they hold no step where it was made."""
        if change.operation == "new_step":
            kind = str(change.arguments["step_type"]).strip().lower()
            if self.chains_same_kind and self.chains and self.chains[-1][0].kind == kind:
                # A step of the last step's type is chained onto it as an And (*Scenario* ``new_step``); one logged
                # before new_step chained it (card 27a56b0a00bc) is a step of its own, as its scenarios file holds it.
                self.chains[-1].append(_StepHeld(_CONTINUED))
                return self.chains[-1][-1]
            self.chains.append([_StepHeld(kind)])
            return self.chains[-1][0]
        chain, at = self.chain_of(change.node_path)
        if not chain:
            return None
        step = chain[at]
        if change.operation == "new_continuation":
            chain.append(_StepHeld(_CONTINUED))
            return chain[-1]
        if change.operation == "remove":
            self._taken_out(chain, at)
        elif change.operation == "move_before":
            return step if self._moved(chain, at, str(change.arguments["other"])) else None
        elif change.operation == "edit_keyword" and not at:
            step.kind = str(change.arguments["keyword"]).strip().lower()
        return step

    def _taken_out(self, chain: list[_StepHeld], at: int) -> None:
        if at:
            del chain[at]
        else:
            self.chains.remove(chain)

    def _moved(self, chain: list[_StepHeld], at: int, before: str) -> bool:
        """Move chain before the step at before; whether both are steps of the scenario itself. A line chained onto a
        step, moved among those of its step, is not followed."""
        other, below = self.chain_of(before)
        if at or below or not other or other is chain:
            return False
        self.chains.remove(chain)
        self.chains.insert(self.chains.index(other), chain)
        return True


class StepChangesWaiting:
    """*StepChangesWaiting* writes change, a change of a scenario's step or a step added to it, in each story test of a
    code format that graph's change log found behind on it."""

    def __init__(self, graph: Graph, change: NodeChange, format: str, call: ToolCall) -> None:
        self._graph = graph
        self._change = change
        self._format = format
        self._call = call
        self._chains_same_kind = True

    def written(self) -> list[str]:
        """Write the change in each story test that writes its scenario, on the step it was made on there, and answer the
        story tests, read again. None is written, and none answered, where a story test does not write the steps the
        scenarios file held before the changes waiting, as one a person wrote on meanwhile: the change is then written
        as any other. A format that is not code writes no story test, so it writes the change as any other too, as the
        map's markdown passes a step renamed by hand in its scenarios file (*HandEdits*)."""
        if not Format(self._format).is_code or self._change.operation not in (*_SAID, "remove", "move_before", "new_step", "new_continuation"):
            return []
        scenario = self._scenario()
        if scenario is None:
            return []
        holders = [scenario, *(scenario.runs_in(self._format).scenarios_of(scenario) if scenario.is_outline else [])]
        places = [(holder, file) for holder in holders for file in self._files_of(holder)]
        if not places or not self._lines_up_in(places):
            return []
        left = []

        def write() -> bool:
            # Each read from its file as the one before left it, since a file may write several of an outline's examples.
            left.extend(file for holder, file in places if not self._is_taken(self._steps_in(holder, file)))
            return not left

        if not written_in_every(self._graph, write):
            raise StepChangeNotWritten(self._change, self._format, left[0])
        files = sorted({file for _, file in places})
        root = Path(self._graph.practices.named(self._change.practice).reading.in_graph.source_root)
        self._graph.reads.refresh([str(root / file) for file in files], checks=False)
        return files

    def _scenario(self) -> Scenario | None:
        """The scenario the change was made in, as its scenarios file writes it now, called by its name and its story's
        in each story test; none once a later change removed it, or for a step of a background."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, StoryMap

        path, renames = _scenario_path(self._change), []
        for later in self._graph.changes.after(self._change.position):
            if later.operation == "rename" and later.node_path == path and not self._is_written(later):
                renames.append(later)
            path = later.path_after(path) or path
        now = self._graph.where_since(_scenario_path(self._change), self._change.file, self._change.position)
        if now is None:
            return None
        scenario = StoryMap.load(now[1], call=self._call).part_with(now[0])
        if not isinstance(scenario, Scenario):
            return None
        scenario.story_map.opened.story_names_in(self._format).left_over_written(scenario)
        for rename in renames:
            scenario.name_written_in_code(self._format, rename)
        return scenario

    def _files_of(self, scenario: Scenario) -> list[str]:
        return list(dict.fromkeys(place.file for _, place in scenario.story_map.opened.code_places_of(scenario.read_path, self._format)))

    def _steps_in(self, scenario: Scenario, file: str) -> _StepsInTest:
        node, at = next(each for each in scenario.story_map.opened.code_places_of(scenario.read_path, self._format) if each[1].file == file)
        steps = _StepsInTest(scenario, node, at, self._format)
        steps.chains_same_kind = self._chains_same_kind
        return steps

    def _lines_up_in(self, places: list[tuple[Scenario, str]]) -> bool:
        """Whether the changes waiting line up in the story test of each place, a step added of its scenario's last
        step's type chained onto it as an And, as ``new_step`` adds it now; or else each such step as one of its own, as
        ``new_step`` added it before card 27a56b0a00bc and its scenarios file still holds it. The way that lines up is
        the one the changes are written by."""
        for chains_same_kind in (True, False):
            self._chains_same_kind = chains_same_kind
            if all(self._lined_up(self._steps_in(*each)) for each in places):
                return True
        self._chains_same_kind = True
        return False

    def _lined_up(self, steps: _StepsInTest) -> bool:
        """Make every change waiting on steps; whether each found its step, and they are then as the scenarios file
        writes them, so each stands at the place of the step it is."""
        return all([steps.made(each) is not None for each in self._waiting]) and steps.are_as_on_map

    @functools.cached_property
    def _waiting(self) -> list[NodeChange]:
        """The change and each later one of the same scenario's steps the story tests have not written, in order."""
        path, waiting = _scenario_path(self._change), [self._change]
        for later in self._graph.changes.after(self._change.position):
            if later.practice != self._change.practice:
                continue
            if _is_step_change(later) and _scenario_path(later) == path and not self._is_written(later):
                waiting.append(later)
            path = later.path_after(path) or path
        return waiting

    def _is_written(self, change: NodeChange) -> bool:
        """Whether a fidelity's format of this format wrote change in its story tests: it holds the change, and was owed
        it, the change made after the place the log follows it from (``ChangeLog.follows_after``), as
        ``PersistentNode._wrote_in_files`` has it. The python of a story's scenarios, chosen again after a step was
        renamed and a step before it removed, held both with nothing written; the rename was then written alone, at a
        place the removal had not yet moved, did not line up, and was passed as written (issue 288)."""
        log = self._graph.changes
        return any(log.holds(each, change.position) and change.position > (log.follows_after(each) or 0) for each in self._graph.active_fidelity_formats if each.practice == change.practice and each.format == self._format)

    def _is_taken(self, steps: _StepsInTest) -> bool:
        """Write the change on steps; whether their story test took it. One that says why it did not (*StoryTestLeft*)
        is told in its own words."""
        try:
            return self._write(steps)
        except StoryTestLeft:
            raise
        except OwnLinesNotWritten:
            return False

    def _write(self, steps: _StepsInTest) -> bool:
        """Write the change on the lines of the step it was made on; whether it was. A step a later change removed
        needs nothing it says written."""
        change, scenario, file = self._change, steps.scenario, steps.at.file
        chain, at = steps.chain_of(change.node_path)
        lines = [each.line for each in (chain[at:at + 1] if at else chain)]
        before = steps.chain_of(str(change.arguments.get("other", "")))[0]
        last = lines[-1] if lines else max((each.line for held in steps.chains for each in held), default=None)
        step = steps.made(change)
        for later in self._waiting[1:]:
            steps.made(later)
        now = steps.on_map(step)
        if change.operation == "remove":
            return scenario.parts_taken_out_in_code(self._format, file, (lines[0], lines[-1]))
        if change.operation == "move_before":
            return scenario.parts_moved_in_code(self._format, file, (lines[0], lines[-1]), before[0].line)
        if change.operation in ("new_step", "new_continuation"):
            return scenario.rendered_on(steps.node, steps.at, "step_put", {"step": (now or self._step_added(scenario, step)).said_in_code(), "after": None if last is None else last - steps.at.line})
        return now is None or now.rendered_on(steps.node, Location(file, lines[0], lines[0]), "step_said", {"keyword": now.keyword, "text": now.words_in_code})

    def _step_added(self, scenario: Scenario, held: _StepHeld | None) -> Step:
        """The step the change added, held, as it was added, for one a later change removed: an And where it was
        chained onto the step before it."""
        added = self._change.arguments
        word = "And" if held is not None and held.kind == _CONTINUED else str(added.get("step_type") or added.get("keyword")).strip().capitalize()
        step = type(scenario).step_class(str(added["text"]), scenario.steps[-1].step_type if scenario.steps else None)
        step.keyword = word
        return step


class StepChangeNotWritten(OwnLinesNotWritten):
    """A change of a step, or a step added, which file, a story test that writes the scenario, did not take."""

    def __init__(self, change: NodeChange, format: str, file: str) -> None:
        Exception.__init__(self, f"{format} cannot write the {change.operation} at {change.node_path} on the lines of {file}; write it there yourself, then call graph.synch")
        self.file = file


def _is_step_change(change: NodeChange) -> bool:
    return change.operation == "new_step" or _PLACES.search(change.node_path) is not None


def _scenario_path(change: NodeChange) -> str:
    """The path of the scenario whose step change was made on, or which it added a step to."""
    return _PLACES.sub("", change.node_path)
