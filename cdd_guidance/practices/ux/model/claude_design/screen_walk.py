"""The walk of a story canvas's screens: before a canvas version is published, each screen the story explorer plays is
rendered at the scenarios it shows, and every value the scenarios' steps name is looked for on it.

For each scenario the explorer lists with a prototype screen, the screen's artboard is rendered once for each step group
the explorer lists for that scenario, with the ``story``, ``scenario``, ``step``, ``stepIndex`` and ``stepKind`` props the explorer
hands it when the reader picks that group. A scenario with one action has two groups, its Givens and When, then its
Thens; a scenario with two actions has three, so the outcome between them is walked too. The values each step names (*StepValues*: quoted text,
dollar amounts, codes written in capitals with digits, phone numbers, numbers of four or more digits, and each example
value an outline's row fills into it) are looked for in the text the screen shows at that render (*ShownText*), read
once the screen has settled and every canvas-route request its mounted views made is answered. The report (*ScreenWalkReport*) says per step what was
found and what is missing, and names each miss as ``Story › Scenario › value``, which is what
``CanvasVersion.publish_at`` refuses to publish over unless the person accepts it.

The screens are rendered whole in Node by ``screen_render.cjs`` beside this file: the scripts each artboard loads, its
DCLogic built with the props and mounted, its x-dc template drawn with the components it imports from the global scope
and the artboards it dc-imports, through a small React that draws each component once. A screen that does not render
is reported as missing at that scenario, with the error.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, List, Mapping, Optional, Sequence

from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR
from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import CanvasExplorer, ExplorerScenario, PlayedScenario
from cdd_guidance.practices.ux.model.claude_design.canvas_file import CanvasFile
from cdd_guidance.practices.ux.model.claude_design.fixture_screen import ScenarioNotLoaded

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import StoryMap
    from harness.design_canvas.versions import CanvasVersion

_RENDERER = Path(__file__).with_name("screen_render.cjs")
# What the miss of a screen that did not render names in place of a value.
UNRENDERED = "(screen did not render)"
# The name a prototype takes beside the screens while the walk draws it next to the production view standing in for it.
BESIDE_SUFFIX = ".beside.dc.html"
# The most lines of text a difference shows for each side.
_DIFFERENCE_LINES = 6
# What the miss of an action that leaves its screen as it was names before the action.
STILL = "(screen stays as it was after)"
# What the miss of a play whose screen is the same at every step names.
UNCHANGING = "(screen is the same at every step)"


class ScreenWalkUnavailable(RuntimeError):
    """The walk renders screens in Node, and Node is not on the PATH or the renderer stopped."""


@dataclass(frozen=True)
class StepValue:
    """One value a step names: as the step writes it (``written``), and the text a screen shows it with (``shown``)."""

    written: str
    kind: str

    @property
    def shown(self) -> str:
        return self.written[1:-1] if self.kind == "quoted" else self.written


# The marks a story map's steps carry around terms and actors, which no screen shows.
_MARKUP = (re.compile(r"\*\*|\+\+|`"), re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])"))
# Each kind of value, in the order they are taken: a value inside another is taken once, as the outer one.
_KINDS = (
    ("quoted", re.compile(r'"[^"\n]+"|“[^”\n]+”')),
    ("amount", re.compile(r"\$\d{1,3}(?:,\d{3})+(?:\.\d+)?|\$\d+(?:\.\d+)?")),
    ("phone", re.compile(r"\+?\(?\d[\d ().-]{5,}\d")),
    ("code", re.compile(r"\b(?=[A-Z0-9]*[A-Z])(?=[A-Z0-9]*\d)[A-Z0-9]{3,}\b")),
    ("number", re.compile(r"(?<![\d$.,])\d{4,}(?![\d])")),
)
_PHONE_DIGITS = 7


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


class StepValues:
    """The values a step's text names, in the order it names them: those it writes in a shape a value has, and each
    example value its Examples row fills into it (*examples*), whatever its shape, such as an address or an activation
    code, so every value the row names is looked for. A value inside a quoted one is taken once, as the quoted one; a
    value inside an example value, as the example."""

    def __init__(self, text: str, examples: Sequence[str] = ()) -> None:
        plain = _MARKUP[1].sub(r"\1", _MARKUP[0].sub("", text))
        self.values = self._taken(plain, examples)

    @staticmethod
    def _taken(text: str, examples: Sequence[str]) -> List[StepValue]:
        found: list[tuple[int, StepValue]] = []
        open_text = text
        named = sorted({example.strip() for example in examples if example.strip()}, key=len, reverse=True)
        kinds = [*_KINDS[:1], *([("example", re.compile("|".join(map(re.escape, named))))] if named else []), *_KINDS[1:]]
        for kind, pattern in kinds:
            for match in pattern.finditer(open_text):
                written = match.group(0).strip()
                if kind == "phone" and len(_digits(written)) < _PHONE_DIGITS:
                    continue
                if kind == "quoted" and written.startswith("“"):
                    written = f'"{written[1:-1]}"'
                found.append((match.start(), StepValue(written, kind)))
                open_text = open_text[:match.start()] + " " * (match.end() - match.start()) + open_text[match.end():]
        unique: dict[str, StepValue] = {}
        for _, value in sorted(found, key=lambda place: place[0]):
            unique.setdefault(value.written, value)
        return list(unique.values())


def _normal(text: str) -> str:
    """text as values are compared in it: lower case, one kind of quote and dash, and single spaces."""
    text = text.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"[−–—]", "-", text)
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    # A screen that draws the currency sign in an element of its own shows "$ 0"; it reads as "$0".
    text = re.sub(r"\$\s+(?=\d)", "$", text)
    return re.sub(r"\s+", " ", text).strip()


def _loose(text: str) -> str:
    """text with its spaces and punctuation left out, so a quoted line the screen draws across several elements, or
    with other separators, still reads as the line the step quotes."""
    return re.sub(r"[\s·,.:;!?()'\"…\-]", "", _normal(text))


class ShownText:
    """The text a screen shows at one render: its words, the values in its fields, and its aria-labels."""

    def __init__(self, text: str) -> None:
        self.text = text
        self._normal = _normal(text)
        self._loose = _loose(text)

    def shows(self, value: StepValue) -> bool:
        if value.kind == "phone":
            return self._shows_phone(_digits(value.shown))
        if value.kind == "amount":
            return re.search(rf"{re.escape(_normal(value.shown))}(?![\d])", self._normal) is not None
        if value.kind == "number":
            return re.search(rf"(?<![\d]){re.escape(value.shown)}(?![\d])", self._normal) is not None
        return _loose(value.shown) in self._loose

    def _shows_phone(self, digits: str) -> bool:
        for match in _KINDS[2][1].finditer(self.text):
            run = _digits(match.group(0))
            if len(run) >= _PHONE_DIGITS and (run == digits or digits.endswith(run) or run.endswith(digits)):
                return True
        return False


@dataclass(frozen=True)
class WalkedStep:
    """One step as the walk checked it: its story and scenario, the screen it was rendered on, the step's line, the
    values the screen showed and the ones it left out, and why the screen did not render when it did not."""

    story: str
    scenario: str
    screen: str
    step: str
    found: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)
    error: str = ""

    @property
    def place(self) -> str:
        return f"{self.story}{KEY_SEPARATOR}{self.scenario}"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


class ScreenWalkReport:
    """What a walk found, step by step, each play whose screen is the same at every step (*unchanging*), each action
    whose screen stays as it was in a play that changes elsewhere (*stills*), each step where a
    production view shows other text than the prototype it stands in for (*differences*), and each warning the
    screens' scripts gave while they rendered (*warnings*, once each), such as a fixtures bundle that could not load a
    story, which names why a screen draws no data. Its ``misses`` are what ``CanvasVersion.publish_at`` refuses to
    publish over; the differences and the warnings are for the person to read."""

    def __init__(self, steps: Sequence[WalkedStep], stills: Sequence["StillAction"] = (), differences: Sequence["ScreenDifference"] = (),
                 warnings: Sequence[str] = (), unchanging: Sequence["UnchangingPlay"] = ()) -> None:
        self.steps = list(steps)
        self.stills = list(stills)
        self.unchanging = list(unchanging)
        self.differences = list(differences)
        self.warnings = list(warnings)

    @property
    def misses(self) -> List[str]:
        """Each value a screen leaves out, once, as ``Story › Scenario › value``; a screen that did not render is one
        miss at its scenario; each play whose screen is the same at every step, as ``Story › Scenario › UNCHANGING``; and
        each action that leaves its screen as it was, as ``Story › Scenario › STILL: When …``."""
        found: dict[str, None] = {}
        for step in self.steps:
            for value in ([UNRENDERED] if step.error else step.missing):
                found.setdefault(f"{step.place}{KEY_SEPARATOR}{value}", None)
        for play in self.unchanging:
            found.setdefault(play.miss, None)
        for still in self.stills:
            found.setdefault(still.miss, None)
        return list(found)

    def markdown(self) -> str:
        """The report as a markdown table: one line for each step walked."""
        lines = ["| Story › Scenario | Screen | Step | Found | Missing |", "| --- | --- | --- | --- | --- |"]
        for step in self.steps:
            missing = f"{UNRENDERED[:-1]}: {step.error})" if step.error else ", ".join(step.missing)
            lines.append(f"| {_cell(step.place)} | {_cell(step.screen)} | {_cell(step.step)} | {_cell(', '.join(step.found))} | {_cell(missing)} |")
        if self.unchanging:
            lines += ["", "Plays whose screen is the same at every step, so a reader who steps through the scenario sees nothing happen:", "",
                      "| Story › Scenario | Screen |", "| --- | --- |"]
            lines += [f"| {_cell(play.place)} | {_cell(play.screen)} |" for play in self.unchanging]
        if self.stills:
            lines += ["", "Actions that leave the screen as it was, so a reader who presses on the screen sees nothing happen:", "",
                      "| Story › Scenario | Screen | Action |", "| --- | --- | --- |"]
            lines += [f"| {_cell(still.place)} | {_cell(still.screen)} | {_cell(still.step)} |" for still in self.stills]
        if self.differences:
            lines += ["", "Production views beside the prototype they stand in for: the text each shows that the other does not "
                          "(the walk draws text, not layout, so layout is not compared):", "",
                      "| Story › Scenario | Screen | Step | Only in production | Only in the prototype |", "| --- | --- | --- | --- | --- |"]
            lines += [f"| {_cell(each.place)} | {_cell(each.screen)} | {_cell(each.step)} | {_cell(each.production_text)} | {_cell(each.prototype_text)} |"
                      for each in self.differences]
        if self.warnings:
            lines += ["", "Warnings the screens gave while they rendered, which often name why a screen draws no data:", ""]
            lines += [f"- {_cell(warning)}" for warning in self.warnings]
        return "\n".join(lines) + "\n"

    def write(self, path: Path) -> Path:
        """Save the report's table at path."""
        return CanvasFile(path).write_text(self.markdown())


@dataclass(frozen=True)
class _Stop:
    """One render of a scenario's screen: the step group at index of the scenario as the screen loads it (*play*, an
    outline's example row by its own name, with that row's values), whose steps' values it shows. *row* is that play's
    place among the scenario's plays, which tells two rows apart when they share a name."""

    play: PlayedScenario
    artboard: Optional[Path]
    index: int
    row: int = 0

    @property
    def scenario(self) -> ExplorerScenario:
        return self.play.listed

    @property
    def name(self) -> str:
        return self.play.name

    @property
    def lines(self) -> List[str]:
        return self.play.groups[self.index].split("\n")

    def values_of(self) -> List["StepValues"]:
        """The values each line of the step group names: what it writes, and the example values its row fills in."""
        examples = self.play.examples_in(self.index)
        return [StepValues(line, examples[place] if place < len(examples) else ()) for place, line in enumerate(self.lines)]

    @property
    def props(self) -> dict:
        """The props the explorer hands the screen when the reader picks this step group, the row's values by column
        among them (*example*), so the screen draws the outline row it plays as the explorer shows it."""
        return {"story": self.scenario.story, "storyId": self.scenario.story_path, "scenario": self.name,
                "scenarioId": self.scenario.path, "row": self.row if self.scenario.rows else -1, "example": dict(self.play.values or {}),
                "step": "\n".join(self.lines), "stepIndex": self.index, "stepKind": self.scenario.kind_of(self.index)}


class StoryCanvasWalk:
    """The walk of one canvas version's screens: what each screen the explorer plays shows at its scenarios' steps."""

    def __init__(self, version: "CanvasVersion") -> None:
        self.version = version
        self.explorer = CanvasExplorer(version.folder / "project")

    def walk(self, story_map: "StoryMap", beside: Optional[Mapping[str, str]] = None) -> ScreenWalkReport:
        """Render each scenario's screen at every step group the explorer lists for it, as the reader picks them, and
        report the values its steps name that each render shows and leaves out. *beside* holds, by screen slug, the
        artboard of the prototype a production view stands in for; each such screen is drawn as both at every step,
        and the text they show differently is reported."""
        drawn = {part.node_id for story in story_map.descendants.stories() for part in [*story.backgrounds, *story.scenarios] if part.node_id}
        stops: list[_Stop] = []
        unmatched: list[WalkedStep] = []
        for scenario in self.explorer.scenarios():
            artboard = self.explorer.artboard_of(scenario)
            if artboard is None:
                continue
            if scenario.node_id not in drawn:
                unmatched.append(WalkedStep(scenario.story, scenario.name, scenario.screen, "", error="the story map holds no node of this scenario"))
                continue
            stops.extend(_Stop(played, artboard, index, row)
                         for row, played in enumerate(scenario.played()) for index, group in enumerate(played.groups) if group)
        rendered = self._rendered(stops)
        steps = [step for stop, text in zip(stops, rendered) for step in _checked(stop, text)]
        warnings = list(dict.fromkeys(warning for result in rendered for warning in result.get("warnings", [])))
        return ScreenWalkReport([*unmatched, *steps], _still_actions(stops, rendered), self._differences(stops, rendered, beside or {}), warnings,
                                _unchanging_plays(stops, rendered))

    def _differences(self, stops: Sequence[_Stop], rendered: Sequence[dict], beside: Mapping[str, str]) -> List["ScreenDifference"]:
        """Each step where a production view and the prototype it stands in for show other text. The prototype is
        written beside the screens only while it is drawn (``<slug>.beside.dc.html``), so the canvas never holds it."""
        compared = [(stop, result) for stop, result in zip(stops, rendered) if stop.scenario.screen in beside and "error" not in result]
        if not compared:
            return []
        folder = self.version.folder / "project" / "screens"
        written = []
        try:
            for slug in {stop.scenario.screen for stop, _ in compared}:
                path = folder / f"{slug}{BESIDE_SUFFIX}"
                CanvasFile(path).write_text(beside[slug])
                written.append(path)
            prototype = _render([{"artboard": str((folder / f"{stop.scenario.screen}{BESIDE_SUFFIX}").resolve()), "props": stop.props}
                                 for stop, _ in compared])
        finally:
            for path in written:
                path.unlink(missing_ok=True)
        found = (ScreenDifference.of(stop, result, drawn) for (stop, result), drawn in zip(compared, prototype))
        return [difference for difference in found if difference is not None]

    def _rendered(self, stops: Sequence[_Stop]) -> List[dict]:
        """Each stop's render: the text its screen shows, or why it did not render."""
        jobs = []
        for stop in stops:
            if not stop.artboard.is_file():
                jobs.append(None)
                continue
            jobs.append({"artboard": str(stop.artboard.resolve()), "props": stop.props})
        results = iter(_render([job for job in jobs if job is not None]))
        return [_drawn(stop, next(results)) if job is not None else {"error": f"the canvas holds no screens/{stop.scenario.screen}.dc.html"}
                for job, stop in zip(jobs, stops)]


def _drawn(stop: _Stop, result: dict) -> dict:
    """stop's render as the walk reads it: a screen that said it could not draw its scenario, such as one whose fixtures
    bundle holds no fixture for it, did not render, whatever placeholder it shows, with its warnings kept."""
    reason = ScenarioNotLoaded(f"{stop.scenario.story}{KEY_SEPARATOR}{stop.name}").reason_in(result.get("warnings", []))
    if "error" in result or not reason:
        return result
    return {"error": f"its scenario was not loaded: {reason}", "warnings": result.get("warnings", [])}


def _render(jobs: List[dict]) -> List[dict]:
    """Each job rendered by screen_render.cjs: {"text": ...}, with the screen's "warnings" when it gave any, or {"error": ...}."""
    if not jobs:
        return []
    node = shutil.which("node")
    if node is None:
        raise ScreenWalkUnavailable("The walk renders screens in Node, and node is not on the PATH; install Node.js and walk again.")
    answer = subprocess.run([node, str(_RENDERER)], input=json.dumps({"jobs": jobs}), capture_output=True, text=True, encoding="utf-8")
    if answer.returncode != 0:
        raise ScreenWalkUnavailable(f"The screen renderer stopped: {answer.stderr.strip()}")
    return json.loads(answer.stdout)


def _checked(stop: _Stop, rendered: dict) -> List[WalkedStep]:
    """Each line of stop checked against what its screen showed."""
    scenario = stop.scenario
    if "error" in rendered:
        return [WalkedStep(scenario.story, stop.name, scenario.screen, stop.lines[-1].strip(), error=rendered["error"])]
    shown = ShownText(rendered["text"])
    steps = []
    for line, named in zip(stop.lines, stop.values_of()):
        steps.append(WalkedStep(scenario.story, stop.name, scenario.screen, line.strip(),
                                [value.written for value in named.values if shown.shows(value)],
                                [value.written for value in named.values if not shown.shows(value)]))
    return steps


@dataclass(frozen=True)
class StillAction:
    """An action a scenario takes (a When, with its And lines) after which its screen shows what it showed before: the
    scenario on its screen, and the action's first line."""

    story: str
    scenario: str
    screen: str
    step: str

    @property
    def place(self) -> str:
        return f"{self.story}{KEY_SEPARATOR}{self.scenario}"

    @property
    def miss(self) -> str:
        return f"{self.place}{KEY_SEPARATOR}{STILL}: {self.step}"


_KEYWORD = re.compile(r"^\s*(Given|When|Then|And|But)\b")


@dataclass(frozen=True)
class _Action:
    """One action of a scenario's step groups: its first line, the group holding it, whether its group ends on it, and
    whether it opens the scenario's screen: the scenario's first action, with only Givens before it, which is compared
    with the screen those Givens leave showing, not with the screen it opens."""

    step: str
    group: int
    ends: bool
    opens: bool


def _actions(groups: Sequence[List[str]]) -> List[_Action]:
    """Each action of a scenario's step groups: a run of When lines, an And or But taking the phase of the line it
    continues."""
    found: list[_Action] = []
    acted = False
    for index, lines in enumerate(groups):
        phase, opened = "", None
        for line in lines:
            keyword = (_KEYWORD.match(line) or [None, ""])[1]
            phase = phase if keyword in ("And", "But", "") else keyword.lower()
            if phase == "when" and opened is None:
                opened, opens = line.strip(), not acted
            acted = acted or phase in ("when", "then")
            if phase != "when" and opened is not None:
                found.append(_Action(opened, index, False, opens))
                opened = None
        if opened is not None:
            found.append(_Action(opened, index, True, opens))
    return found


def _plays(stops: Sequence["_Stop"], rendered: Sequence[dict]) -> List[tuple]:
    """Each play of a scenario on its screen, as its (story, scenario, screen, row) and each of its step groups' (index,
    lines, rendered result). A screen that plays one scenario twice, as when two scenario files both hold it, starts a
    new play at a step group the play already holds, so each play is checked on its own and none reads the other's."""
    plays: list[tuple] = []
    open_plays: dict[tuple, list] = {}
    for stop, result in zip(stops, rendered):
        key = (stop.scenario.story, stop.name, stop.scenario.screen, stop.row)
        shown = open_plays.get(key)
        if shown is None or any(index == stop.index for index, _, _ in shown):
            shown = open_plays[key] = []
            plays.append((key, shown))
        shown.append((stop.index, stop.lines, result))
    return plays


def _still_actions(stops: Sequence["_Stop"], rendered: Sequence[dict]) -> List[StillAction]:
    """Each action, of each scenario a screen plays, after which the screen shows the same text as before it. An action
    that ends its step group is shown before on that group and after on the next; one inside a group, followed by its
    outcome, is shown after on that group and before on the one ahead of it. An action with no group on one side has no
    state of its own, so the screen stays as it was too. The scenario's first action, right after its Givens, is
    compared with the screen those Givens leave showing, which is another screen than the one the scenario plays, so it
    changes the screen. A play whose screen is the same at every step is reported once, as a whole
    (``_unchanging_plays``), not action by action. A screen that did not render is reported by the value check."""
    stills: List[StillAction] = []
    for (story, scenario, screen, _), shown in _plays(stops, rendered):
        by_index = {index: result for index, _, result in shown}
        if any("error" in result for result in by_index.values()) or _same_at_every_step(by_index):
            continue
        groups = [lines for _, lines, _ in sorted(shown, key=lambda each: each[0])]
        indexes = sorted(by_index)
        for action in _actions(groups):
            if action.opens:
                continue
            index = indexes[action.group]
            before, after = (index, index + 1) if action.ends else (index - 1, index)
            if before not in by_index or after not in by_index or by_index[before]["text"] == by_index[after]["text"]:
                stills.append(StillAction(story, scenario, screen, action.step))
    return stills


@dataclass(frozen=True)
class UnchangingPlay:
    """A play of a scenario on its screen whose screen shows the same text at every step group the explorer lists for
    it, so a reader who steps through the scenario sees nothing happen, its first action included."""

    story: str
    scenario: str
    screen: str

    @property
    def place(self) -> str:
        return f"{self.story}{KEY_SEPARATOR}{self.scenario}"

    @property
    def miss(self) -> str:
        return f"{self.place}{KEY_SEPARATOR}{UNCHANGING}"


def _same_at_every_step(by_index: Mapping[int, dict]) -> bool:
    """Whether a play of two or more rendered step groups shows the same text at each; a play of one group has no other
    step to compare."""
    texts = {result.get("text") for result in by_index.values()}
    return len(by_index) > 1 and len(texts) == 1


def _unchanging_plays(stops: Sequence["_Stop"], rendered: Sequence[dict]) -> List[UnchangingPlay]:
    """Each play, of each scenario a screen plays, whose screen is the same at every step group: the walk counts a
    scenario's first action as a change, as it opens the screen, so a scenario with one action whose screen never
    changes is found here. A screen that did not render is reported by the value check."""
    unchanging: List[UnchangingPlay] = []
    for (story, scenario, screen, _), shown in _plays(stops, rendered):
        by_index = {index: result for index, _, result in shown}
        if not any("error" in result for result in by_index.values()) and _same_at_every_step(by_index):
            unchanging.append(UnchangingPlay(story, scenario, screen))
    return unchanging


@dataclass(frozen=True)
class ScreenDifference:
    """One step where a production view shows other text than the prototype it stands in for: the lines only the
    production view shows, the lines only the prototype shows, or why the prototype did not draw."""

    story: str
    scenario: str
    screen: str
    step: str
    only_in_production: tuple = ()
    only_in_prototype: tuple = ()
    error: str = ""

    @property
    def place(self) -> str:
        return f"{self.story}{KEY_SEPARATOR}{self.scenario}"

    @property
    def production_text(self) -> str:
        return " / ".join(self.only_in_production[:_DIFFERENCE_LINES]) + (" …" if len(self.only_in_production) > _DIFFERENCE_LINES else "")

    @property
    def prototype_text(self) -> str:
        if self.error:
            return f"(the prototype did not draw: {self.error})"
        return " / ".join(self.only_in_prototype[:_DIFFERENCE_LINES]) + (" …" if len(self.only_in_prototype) > _DIFFERENCE_LINES else "")

    @property
    def line(self) -> str:
        """The difference as one line of the render summary."""
        return f"{self.place} on {self.screen}, {self.step}: production only [{self.production_text}]; prototype only [{self.prototype_text}]"

    @classmethod
    def of(cls, stop: "_Stop", production: dict, prototype: dict) -> Optional["ScreenDifference"]:
        """How the two drawings of stop's screen differ; none when they show the same text."""
        step = stop.lines[-1].strip()
        if "error" in prototype:
            return cls(stop.scenario.story, stop.name, stop.scenario.screen, step, error=str(prototype["error"]))
        shown, drawn = _text_lines(production["text"]), _text_lines(prototype["text"])
        only_production = tuple(line for line in shown if line not in drawn)
        only_prototype = tuple(line for line in drawn if line not in shown)
        if not only_production and not only_prototype:
            return None
        return cls(stop.scenario.story, stop.name, stop.scenario.screen, step, only_production, only_prototype)


def _text_lines(text: str) -> List[str]:
    """The lines a screen shows, each with its spaces made single, blank ones left out, each once."""
    found: dict[str, None] = {}
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            found.setdefault(line, None)
    return list(found)

