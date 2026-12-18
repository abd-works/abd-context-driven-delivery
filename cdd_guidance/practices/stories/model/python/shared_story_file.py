"""SharedStoryFile. A Python shared story file (``*.story.shared.py``) read as the code of its stories' scenarios.

A shared story file holds the scenarios the Python tiers replay: ``@shared_stories.scenario("Story", "Scenario")`` is one
scenario of one story, and each ``@s.given(...)``, ``@s.when(...)``, ``@s.then(...)``, ``@s.and_(...)``, or
``@s.but_(...)`` function inside it is one step, written in the story test's words, whose body is the step's code. A step
also runs the helper functions of the file it calls, so its code is its own function and theirs. The examples are the
fixtures the file imports from its examples module (``from space.kanban.session_board_examples import CHECKOUT_FLOW``):
each one a scenario names is one of its examples, with the fields its fixture is built with, and with the names and
reads the statements that use it hold, which link it to the classes it shows and the properties it is read through. A
scenario that is an outline carries its own Examples rows on comment lines first in its function
(``# outline-examples: {...}``), as a ``with scenario(...)`` block of a story test carries them.
"""

from __future__ import annotations

import ast
import re
import sys
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cdd_guidance.practices.source_code import PYTHON, CodeBody
from cdd_guidance.practices.stories.model.python.shared_story_moved import SharedScenarioMoved
from cdd_guidance.practices.stories.model.story_file import StoryFile
from cdd_guidance.practices.stories.model.story_map import FIXTURE_FACT, Example, ExampleValue, Scenario, StepType, Story
from cdd_guidance.practices.stories.model.story_map_files import source_at
from harness.graph.file_lines import text_at

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_recording import StoryRecording
    from harness.graph.graph import Source

SHARED_SUFFIX = ".story.shared.py"
_SHARED_MARK = re.compile(r"@\w+\.scenario\(")
_SCENARIO = "scenario"
_PHASES = {"given": StepType.GIVEN, "when": StepType.WHEN, "then": StepType.THEN}
_CONTINUATIONS = {"and_": "And", "but_": "But"}
_EXAMPLES_MODULE = re.compile(r"examples$")
# The identities a scenario's decorator carries: the story's then the scenario's, or the scenario's alone.


class FixtureExample(Example):
    """An example a shared story file takes from its examples module: its fixture's fields as its value, and the facts
    the statements that use it give, which it records with in place of the facts a story file's own example reads."""

    is_fixture = True

    def __init__(self, name: str, fixture: Fixture, facts: dict | None = None) -> None:
        super().__init__(name, fixture.cells)
        self.fixture_facts = dict(facts or {})
        self._fixture = fixture

    def recorded_facts(self, recording: "StoryRecording", file: str) -> dict:
        return {**self.fixture_facts, FIXTURE_FACT: True}

    @property
    def declaration(self) -> tuple | None:
        """The examples module the fixture is defined in, and its definition's first and last line."""
        return (self._fixture.module, *self._fixture.lines)

    def clone(self) -> "FixtureExample":
        cells = dict(self.value) if isinstance(self.value, dict) else self.value
        cloned = type(self)(self.name, replace(self._fixture, cells=cells), self.fixture_facts)
        cloned.sequential_order, cloned.scope = self.sequential_order, self.scope
        return cloned


@dataclass(frozen=True)
class StepCode:
    """One step function of a scenario: the kind its decorator names (``when``, ``and_``), the words it is written in,
    and the function."""

    kind: str
    words: str
    function: ast.FunctionDef


@dataclass(frozen=True)
class Fixture:
    """One fixture of an examples module: the fields it is built with, the first and last line of its definition, and
    the module it is defined in, once a shared story file has found it."""

    cells: dict
    lines: tuple[int, int] = (0, 0)
    module: Path | None = None


class FixtureModule:
    """An examples module's fixtures, by the name each is bound to, read from its source without running it: a fixture
    built by a dataclass of the module has a field for each argument, named as the class declares them; a text or a
    number is one value."""

    def __init__(self, text: str) -> None:
        self._tree = ast.parse(text) if text else ast.Module(body=[], type_ignores=[])
        self._text = text

    @cached_property
    def fixtures(self) -> dict[str, Fixture]:
        found: dict[str, Fixture] = {}
        for node in self._tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                found[node.targets[0].id] = Fixture(self._cells(node.value), (node.lineno, node.end_lineno or node.lineno))
        return found

    @cached_property
    def _fields(self) -> dict[str, list[str]]:
        """Each class of the module with its annotated fields, in the order it declares them."""
        return {
            node.name: [item.target.id for item in node.body if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)]
            for node in self._tree.body
            if isinstance(node, ast.ClassDef)
        }

    def _cells(self, built: ast.expr) -> dict:
        """The fields of a fixture built by calling a class of the module; one value for anything else."""
        if isinstance(built, ast.Call) and isinstance(built.func, ast.Name) and built.func.id in self._fields:
            fields = self._fields[built.func.id]
            cells = {"group": built.func.id}
            cells.update({name: self._shown(arg) for name, arg in zip(fields, built.args)})
            cells.update({keyword.arg: self._shown(keyword.value) for keyword in built.keywords if keyword.arg})
            return cells
        return {"value": self._shown(built)}

    def _shown(self, expression: ast.expr) -> str:
        if isinstance(expression, ast.Constant):
            return str(expression.value)
        return ast.get_source_segment(self._text, expression) or ""


class SharedStoryFile(StoryFile):
    """One shared story file, read once: its stories, each with its scenarios in the order the file writes them. Its
    examples module is looked for in the project first, then in the folders Python imports from. Its own code is not
    kept."""

    @cached_property
    def _read(self) -> tuple[list, None]:
        return self._stories(), None

    @cached_property
    def _tree(self) -> ast.Module:
        return ast.parse(self.text)

    @cached_property
    def _lines(self) -> list[str]:
        return self.text.splitlines()

    @cached_property
    def _search(self) -> list[Path]:
        return [*([Path(self.project)] if self.project is not None else []), Path.cwd(), *map(Path, sys.path)]

    def _stories(self) -> list:
        """The stories of the file, each with its scenarios in the order the file writes them."""
        story_class = self.model.story_class
        stories: dict[str, Any] = {}
        for function in self._tree.body:
            named = self._decorated_with(function, frozenset({_SCENARIO}))
            if named is None or len(named) < 2:
                continue
            story = stories.setdefault(named[0], story_class(named[0], len(stories) + 1))
            story.scenarios.append(self._scenario(story, named[1], function))
        return list(stories.values())

    def _scenario(self, story: Story, name: str, function: ast.FunctionDef) -> Scenario:
        scenario = story.scenario_class(name=name, sequential_order=len(story.scenarios) + 1)
        scenario.source = self._lines_of(function)
        for step in self._steps_of(function):
            self._add_step(scenario, step)
        read = _names_read(function)
        for name_used, example in self._examples.items():
            if name_used in read:
                scenario.examples[name_used] = example.clone()
        scenario.take_example_rows("\n".join(self._lines[function.lineno - 1 : function.end_lineno]))
        return scenario

    def _add_step(self, scenario: Scenario, code: StepCode) -> None:
        """Put the step code writes on scenario, as the kind its decorator names, its body the code it runs; an And or
        But continues the step before it, in that step's phase."""
        continued = scenario.steps[-1] if code.kind in _CONTINUATIONS and scenario.steps else None
        phase = _PHASES.get(code.kind) or (continued.step_type if continued is not None else StepType.GIVEN)
        order = len(continued.ands if continued is not None else scenario.steps) + 1
        made = scenario.step_class(code.words, phase, order)
        made.keyword = _CONTINUATIONS.get(code.kind, code.kind.capitalize())
        made.body = CodeBody(self._code_of(code.function), PYTHON)
        made.source = self._lines_of(code.function)
        if continued is not None:
            continued.ands = [*continued.ands, made]
        else:
            scenario.steps.append(made)

    def _lines_of(self, function: ast.FunctionDef) -> Source:
        """The lines a scenario or a step is written on: its first decorator through the last line of its function. A step
        is never placed by its words, which its scenario's name can hold too."""
        first = min([function.lineno, *(decorator.lineno for decorator in function.decorator_list)])
        return source_at(self.path, first, function.end_lineno or first)

    def _steps_of(self, function: ast.FunctionDef) -> list[StepCode]:
        """The step functions of a scenario's function, in order."""
        steps = []
        for item in function.body:
            words = self._decorated_with(item, frozenset({*_PHASES, *_CONTINUATIONS}))
            if words:
                steps.append(StepCode(self._decorator_name(item), words[0], item))
        return steps

    def _code_of(self, function: ast.FunctionDef) -> str:
        """The function's lines, comments included, then those of each helper function of the file it calls, once."""
        seen: list[str] = []
        texts: list[str] = []
        pending = [function]
        while pending:
            current = pending.pop(0)
            texts.append("\n".join(self._lines[current.lineno - 1 : current.end_lineno]))
            for called in sorted({self._called(node) for node in ast.walk(current) if isinstance(node, ast.Call)}):
                if called in self._helpers and called not in seen:
                    seen.append(called)
                    pending.append(self._helpers[called])
        return "\n".join(texts)

    @cached_property
    def _helpers(self) -> dict[str, ast.FunctionDef]:
        """The file's own module-level functions, which its steps call, by name."""
        return {node.name: node for node in self._tree.body if isinstance(node, ast.FunctionDef) and self._decorated_with(node, frozenset({_SCENARIO})) is None}

    @cached_property
    def _examples(self) -> dict[str, FixtureExample]:
        """Each fixture the file imports from its examples module, as an example with the facts its uses give; a
        function the module offers is no fixture."""
        found: dict[str, FixtureExample] = {}
        for module, names in self._imports():
            path = self._module_path(module)
            fixtures = FixtureModule(text_at(path) if path is not None else "").fixtures
            for name in (imported for imported in names if imported in fixtures):
                found[name] = FixtureExample(name, replace(fixtures[name], module=path), facts=self._facts_of(name))
        return found

    def _imports(self) -> list[tuple[str, list[str]]]:
        return [
            (node.module, [alias.asname or alias.name for alias in node.names])
            for node in self._tree.body
            if isinstance(node, ast.ImportFrom) and node.module and _EXAMPLES_MODULE.search(node.module)
        ]

    def _module_path(self, module: str) -> Path | None:
        """The examples module's file, in the first folder searched that holds it; none when none does."""
        relative = Path(*module.split(".")).with_suffix(".py")
        return next((folder / relative for folder in self._search if (folder / relative).is_file()), None)

    def _facts_of(self, name: str) -> dict:
        """The members read off an example: each ``NAME.member`` the file reads."""
        reads = {node.attr for node in ast.walk(self._tree)
                 if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == name}
        return {"source_reads": sorted(reads)}

    def _decorated_with(self, node: ast.AST, names: frozenset[str]) -> list[str] | None:
        """The string arguments of node's decorator called one of names; none for any other node."""
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return None
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and self._called(decorator) in names:
                return [arg.value for arg in decorator.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str)]
        return None

    def _decorator_name(self, node: ast.FunctionDef) -> str:
        return next(self._called(decorator) for decorator in node.decorator_list if isinstance(decorator, ast.Call))

    def _called(self, call: ast.Call) -> str:
        """The name a call ends in: ``when`` for ``s.when(...)``, ``board_of`` for ``board_of(world)``."""
        func = call.func
        if isinstance(func, ast.Attribute):
            return func.attr
        return func.id if isinstance(func, ast.Name) else ""

    def scenario_moved_under(self, line: int, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with the scenario whose statement opens on line, counted from 1, registered under story, whose
        scenarios the knowledge graph holds on story_lines of this file: just before the one that opens on before_line,
        else after its last (*SharedScenarioMoved*)."""
        return SharedScenarioMoved(self.text).under(line, story, story_lines, before_line)

    def scenario_taken_out(self, line: int) -> tuple[str, str]:
        """The text without the scenario whose statement opens on line, counted from 1, and that statement, to be put in
        the shared story file of another sub-epic (*SharedScenarioMoved* ``taken_out``)."""
        return SharedScenarioMoved(self.text).taken_out(line)

    def scenario_put_in(self, block: str, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with block, a scenario's statement taken out of another shared story file, registered under story,
        whose scenarios the knowledge graph holds on story_lines of this file: just before the one that opens on
        before_line, else after its last (*SharedScenarioMoved* ``put_in``)."""
        return SharedScenarioMoved(self.text).put_in(block, story, story_lines, before_line)


def is_shared_story_file(text: str) -> bool:
    """True for the text of a shared story file: it declares its scenarios with ``@<stories>.scenario(...)``."""
    return bool(_SHARED_MARK.search(text))


def _names_read(function: ast.FunctionDef) -> set[str]:
    """Every name the function's code reads, its steps' functions included: the identifiers its syntax tree loads, never
    a word of a comment, a string or a step's words."""
    return {node.id for node in ast.walk(function) if isinstance(node, ast.Name)}
