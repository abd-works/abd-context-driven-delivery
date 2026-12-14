"""ReshapedStoryFile. The scenarios a render brings, written onto the story file that is already there, losing nothing.

A story file holds what its scenarios do not: the body of each step, imports, helpers, comments, and whatever a
person wrote between scenarios. So a render never replaces it. The file is edited where it stands, matching each part
by its path on the knowledge graph: story to story and scenario to scenario by the name that is their path, and step to
step by its place in its scenario, as the Stories schema names a step (``named_by: place``), never by its words. A
step's place counts the steps chained onto each step after it, as a scenario reads each step's code from its file, so
a step one language chains (``.and(...)``) and another writes as a statement of its own stands at one place:

- A step, scenario or story both hold stays exactly as the file has it. A step whose words the scenarios write
  otherwise, reworded, is still the step at that place: the file keeps its line and its code, and the render names it
  with the line the scenarios now write (``changed``), for a person or an agent to bring the two in line. An example a
  step links by its path in the scenarios, and the story test names in words and reads in the step's body, is the same
  words (``then-observes-an-example``).
- A step the scenarios gained is written into its scenario, empty, after the step at the place before it; a scenario
  they gained after the scenarios its story had; a story they gained at the end of the file.
- A step, scenario or story the scenarios lost stays where it is, with its code, under a line that says it is no
  longer in the model, for a person or an agent to move its code and then delete it.

Every line of the file stays where it was, and only lines are added, so the same scenarios written onto the result
change nothing. A file whose stories this language does not find as blocks, such as a step library, an examples
module, a Python shared story file or a screen spec, is left as it is.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Sequence

from harness.guidance.practice_formats import KEPT_MARK, Reshaped

from cdd_guidance.practices.stories.model.example_links import EXAMPLE_LINK
from cdd_guidance.practices.stories.model.story_file import StoryBlock, flat_steps
from cdd_guidance.practices.stories.model.story_writing import StepClause

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.code_story_map import CodeStoryMap
    from cdd_guidance.practices.stories.model.story_map import Scenario, Step, Story


class ReshapedStoryFile:
    """One story file's text edited into the shape a render brings: the lines to add, each before the line of the
    file it is written above, the members kept and added, named as story, scenario and step
    (``Pack Order.Pack a paid order.the Shop Clerk packs the Order``), and the steps whose words the scenarios write
    otherwise, each with the line they now write for it."""

    def __init__(self, model: "CodeStoryMap", rendered: str, existing: str) -> None:
        self._model = model
        self._writing = model.writing
        self._language = model.language
        self._existing = existing
        self._lines = existing.split("\n")
        self._rendered_stories: List["Story"] = model.story_file("", rendered).stories
        # Lines to write above a line of the file, by that line's index: the new members, and under them the line
        # that marks the member on that line, so a marking line stays directly above what it marks.
        self._above: dict[int, List[str]] = {}
        self._markings: dict[int, List[str]] = {}
        self._kept: List[str] = []
        self._added: List[str] = []
        self._changed: Dict[str, str] = {}

    def reshaped(self) -> Reshaped:
        """The file's text with the render's new members written in and its lost members marked."""
        blocks = self._story_blocks()
        if not blocks:
            return Reshaped(self._existing, [], [])
        by_name = {block.name: block for block in blocks}
        rendered = {story.name: story for story in self._rendered_stories}
        for block in blocks:
            if block.name in rendered:
                self._reshape_story(block, rendered[block.name])
            else:
                self._mark(block, f"story {block.name}", block.name)
        for story in self._rendered_stories:
            if story.name not in by_name:
                self._added.append(story.name)
                self._write_above(len(self._lines), ["", *self._writing.story_lines(story)])
        return Reshaped(self._text(), self._kept, self._added, self._changed)

    def _story_blocks(self) -> List[StoryBlock]:
        """The story blocks the language finds in the file; none for a file it reads no block of."""
        return self._model.story_file("", self._existing).story_blocks() or []

    def _reshape_story(self, block: StoryBlock, story: "Story") -> None:
        scenarios = block.scenarios()
        by_name = {scenario.name: scenario for scenario in scenarios}
        rendered = {scenario.name: scenario for scenario in story.scenarios}
        for scenario in scenarios:
            name = f"{story.name}.{scenario.name}"
            if scenario.name in rendered:
                self._reshape_scenario(scenario, rendered[scenario.name], name)
            else:
                self._mark(scenario, f"scenario {scenario.name} of story {story.name}", name)
        indent = self._indent_of(scenarios[0]) if scenarios else self._writing.scenario_indent
        for scenario in story.scenarios:
            if scenario.name not in by_name:
                self._added.append(f"{story.name}.{scenario.name}")
                self._write_above(self._end_of(block), [*self._writing.scenario_gap, *self._writing._scenario_lines(scenario, indent)])

    def _reshape_scenario(self, block: StoryBlock, scenario: "Scenario", name: str) -> None:
        """Write scenario's steps onto the scenario's block, each step joined to the step block at its place: its place
        in the scenario's steps, the steps chained onto each counted after it, as a scenario reads each step's code
        from the file (``read_step_code``), so a step one language chains and another writes alone is at one place."""
        steps = block.steps(block.backgrounds([]))
        held = dict(enumerate(steps))
        rendered = dict(enumerate(flat_steps(scenario.steps)))
        for place, step in held.items():
            if place not in rendered:
                self._mark(step, f"step {step.name} of scenario {scenario.name}", f"{name}.{step.name}")
        indent = next((self._indent_of(step) for step in steps if not step.is_chained), self._indent_of(block) + self._language.indent)
        for place, step in rendered.items():
            found = held.get(place)
            if found is None:
                self._added.append(f"{name}.{step.text}")
                self._write_above(self._line_after(steps, place, block), self._empty_step(step, indent))
            elif _as_code_reads(found.name) != _as_code_reads(step.text):
                self._changed[f"{name}.{found.name}"] = self._empty_step(step, "")[0]

    def _line_after(self, steps: Sequence[StoryBlock], place: int, scenario: StoryBlock) -> int:
        """The line a new step at place is written above: the one after the statement of the step the file holds at
        the nearest place before it, else the end of the scenario. A step chained onto another ends with the last step
        of its chain."""
        last = min(place, len(steps)) - 1
        if last < 0:
            return self._end_of(scenario)
        while last + 1 < len(steps) and steps[last + 1].is_chained:
            last += 1
        return steps[last].line_span[1] + 1

    def _empty_step(self, step: "Step", indent: str) -> List[str]:
        """The step written by itself with no body yet: under its own verb where the language has one for it, else
        under the verb of its phase, so a step the scenarios chain with And stands as a statement of its own."""
        alone = type(step)(step.text, step.step_type, step.sequential_order)
        alone.keyword = step.keyword
        return self._writing._step_lines(StepClause(alone, self._writing.verb_alone(alone)), indent)

    def _mark(self, block: StoryBlock, member: str, name: str) -> None:
        """Say above block that its member is no longer in the model, once: a member an earlier render marked keeps
        its line."""
        self._kept.append(name)
        line = block.opening_line
        indent = self._indent_of(block)
        if block.is_chained:
            # The line above a chained step's call closes the step before it, so the mark goes first in the dropped
            # step's own body, on the line after its call.
            line += 1
            indent += self._language.indent
            if KEPT_MARK.marks(self._lines[line]):
                return
        elif line > 0 and KEPT_MARK.marks(self._lines[line - 1]):
            return
        marking = KEPT_MARK.line_for(member, "Move its code into the member that replaced it, then delete it.")
        self._markings.setdefault(line, []).append(f"{indent}{self._language.comment(marking)}")

    def _indent_of(self, block: StoryBlock) -> str:
        line = self._lines[block.opening_line]
        return line[: len(line) - len(line.lstrip())]

    def _end_of(self, block: StoryBlock) -> int:
        """The line new members of block are written above: its closing line when the language closes a block with
        one, else the line after its last."""
        last = block.line_span[1]
        return last if self._writing.story_closing else last + 1

    def _write_above(self, line: int, lines: Optional[List[str]]) -> None:
        self._above.setdefault(line, []).extend(lines or [])

    def _text(self) -> str:
        """The file's lines with each write above its line. A write at the end of a file that ends with a newline goes
        above the empty last line the split leaves, so the file still ends with one."""
        end = len(self._lines) - 1 if self._lines and not self._lines[-1] else len(self._lines)
        above: dict[int, List[str]] = {}
        for written_above in (self._above, self._markings):
            for line, written in sorted(written_above.items()):
                above.setdefault(min(line, end), []).extend(written)
        lines: List[str] = []
        for index in range(len(self._lines) + 1):
            lines.extend(above.get(index, []))
            lines.extend(self._lines[index : index + 1])
        return "\n".join(lines)


def _as_code_reads(words: str) -> str:
    """A step's words with each example it links by path written as its name: a story test names the example in words
    and reads it in the step's body, so the link and the name are the same words."""
    return EXAMPLE_LINK.sub(lambda link: link.group("name"), words)
