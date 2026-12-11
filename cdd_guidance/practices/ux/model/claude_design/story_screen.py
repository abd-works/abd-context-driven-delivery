"""A story's prototype screen on the story canvas, built on the fixture bar (``fixture_screen.py``).

The screen loads the scenario the explorer picks through the bar, hands its markup every domain object the scenario
bound, each under its own name (``cart``, ``credentials``, ``customerProfile``), and places the markup at the position
its step group keeps (which page, whether a sheet or dialog is open). Every value the markup shows comes through those
objects; positions hold only where the screen is. A press on a button or link before the scenario's last outcome moves the explorer on to
the next step group, by the story's and the scenario's paths and the group's place.

The markup has one of four sources, each a small class with the same two parts, its head and its body:

- *WrittenMarkup* — written from scratch for the project, the main path;
- *AppPageMarkup* — taken from a page of an existing app the project can reach, its body and stylesheets;
- *PortedCanvasMarkup* — ported from another Claude Design canvas, drawn as that canvas's component through
  ``dc-import`` with the bound objects it takes and each position setting as its attributes;
- *MountedViewMarkup* (``mounted_view.py``) — the product's own production view, bundled and mounted through
  ``x-import``.

See ``story_canvas.md`` beside this file, *Prototype screens*."""

from __future__ import annotations

import html
import json
import posixpath
import re
from dataclasses import dataclass, field
from typing import Optional

from pathlib import Path

from cdd_guidance.practices.ux.model.claude_design.fixture_screen import FixtureScreen, ScenarioSource
from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles

# Screens live in project/screens/; the fixtures bundle in project/fixtures/.
FIXTURES_SCRIPT = '<script src="../fixtures/canvas-fixtures.js"></script>'


def _attribute_name(setting: str) -> str:
    """A setting's name as an HTML attribute: ``cartOpen`` is ``cart-open``."""
    return re.sub(r"([A-Z])", lambda letter: "-" + letter.group(1).lower(), setting)


class ComponentPropsUnreadable(ValueError):
    """A ported component's file declares its props (``data-props``) in a way that cannot be read as one JSON object of
    prop names, so the render cannot tell which position settings it takes."""


class ScreenMarkup:
    """Where a screen's markup comes from: the head it loads (stylesheets, scripts) and the body it draws, given the
    position settings its step groups keep. In the body, ``{{ <name> }}`` is the object the scenario bound under that
    name, ``{{ bound }}`` all of them, ``{{ repositories }}`` what its Givens filled, and ``{{ position.<setting> }}``
    the step group's position. *theme* is the one theme the canvas draws every screen in, empty for the markup's own."""

    head: str
    files: ScreenFiles = ScreenFiles()

    def body_for(self, position_settings: list[str], theme: str = "") -> str:
        raise NotImplementedError

    def copy_files(self, project: Path) -> list[Path]:
        """Copy the files the markup needs (*files*) into a canvas version's project folder."""
        return self.files.copy_into(project)

    def sources(self) -> dict[str, Path]:
        """Where each file copy_files writes comes from, by the path it takes in the project folder."""
        return self.files.sources()

    def bundled(self) -> dict[str, list[Path]]:
        """Each bundle copy_files builds, by its path in the project folder, with every module it was built from; none
        for markup whose files are copied as they are."""
        return {}


@dataclass(frozen=True)
class WrittenMarkup(ScreenMarkup):
    """Markup written from scratch for the project: its *head* and its *body*, which reads the bound objects and the
    position itself."""

    head: str
    body: str

    def body_for(self, position_settings: list[str], theme: str = "") -> str:
        return self.body


_STYLESHEET_LINK = re.compile(r"<link\b[^>]*\brel=[\"']stylesheet[\"'][^>]*>", re.IGNORECASE)
_HREF = re.compile(r"\bhref=[\"']([^\"']+)[\"']", re.IGNORECASE)
_STYLE = re.compile(r"<style\b[^>]*>[\s\S]*?</style>", re.IGNORECASE)
_SCRIPT = re.compile(r"<script\b[^>]*>[\s\S]*?</script>\s*", re.IGNORECASE)
_BODY = re.compile(r"<body\b[^>]*>([\s\S]*?)</body>", re.IGNORECASE)


@dataclass(frozen=True)
class AppPageMarkup(ScreenMarkup):
    """Markup taken from a page of an existing app: the *page*'s HTML, its body drawn without the app's scripts (the
    canvas runs the screen's own logic, not the app's), its inline styles kept, and its linked stylesheets linked from
    *stylesheet_folder*, the canvas folder its *files* copy them into (``stylesheets`` names them)."""

    page: str
    stylesheet_folder: str = "../styles"
    files: ScreenFiles = field(default_factory=ScreenFiles)

    @property
    def stylesheets(self) -> tuple[str, ...]:
        """The page's linked stylesheets, as the page links them."""
        return tuple(href.group(1) for link in _STYLESHEET_LINK.findall(self.page) for href in [_HREF.search(link)] if href)

    @property
    def head(self) -> str:
        links = [f'<link rel="stylesheet" href="{self.stylesheet_folder}/{posixpath.basename(href)}">' for href in self.stylesheets]
        return "\n".join(links + _STYLE.findall(self.page))

    def body_for(self, position_settings: list[str], theme: str = "") -> str:
        body = _BODY.search(self.page)
        return _SCRIPT.sub("", body.group(1) if body else self.page).strip()


@dataclass(frozen=True)
class PortedCanvasMarkup(ScreenMarkup):
    """Markup ported from another Claude Design canvas: its *component* (the ``.dc.html`` its *files* copy beside the
    screens, with the files it loads, and the views it mounts) drawn through ``dc-import``, with *attributes* it always
    takes (such as its own options), the canvas's theme as its ``theme`` attribute, each bound object it takes
    (*inputs*, by name), the path of the scenario on show (``scenario``) and the states its step groups reached
    (``states``), and each position setting its file declares among its props, every one when its file is not known;
    *head* loads the scripts and stylesheets the component needs; *size* is its hint size."""

    component: str
    head: str = ""
    attributes: dict[str, str] = field(default_factory=dict)
    size: str = "100%,100%"
    files: ScreenFiles = field(default_factory=ScreenFiles)
    inputs: tuple[str, ...] = ()

    def copy_files(self, project: Path) -> list[Path]:
        """Copy the files the component loads into a canvas version's project folder, and the component itself beside
        the screens as ``screens/<component>.dc.html``, where ``dc-import`` finds it."""
        return self.files.copy_into(project, f"screens/{self.component}.dc.html")

    def sources(self) -> dict[str, Path]:
        """Where each file copy_files writes comes from: the files the component loads, and the component itself."""
        return self.files.sources(f"screens/{self.component}.dc.html")

    def body_for(self, position_settings: list[str], theme: str = "") -> str:
        attributes = {**self.attributes, **({"theme": theme} if theme else {})}
        fixed = [f'{name}="{value}"' for name, value in attributes.items()]
        unnamed = [name for name in self.inputs if not name.isidentifier()]
        if unnamed:
            raise ValueError(f"a bound object the component takes must have a JavaScript name, not {unnamed[0]!r}")
        declared = self.declared_props()
        settings = [setting for setting in position_settings if declared is None or setting in declared]
        given = ([f'{name}="{{{{ {name} }}}}"' for name in dict.fromkeys([*self.inputs, *_SCENE])]
                 + [f'{_attribute_name(setting)}="{{{{ position.{setting} }}}}"' for setting in settings])
        return f'<dc-import name="{self.component}" {" ".join(fixed + given)} hint-size="{self.size}"></dc-import>'

    def declared_props(self) -> Optional[set[str]]:
        """The props the component's file declares (its ``data-props``); none when its file is not known or declares
        none, so every position setting is handed."""
        component = self.files.component
        if component is None or not Path(component).is_file():
            return None
        declared = _DATA_PROPS.search(Path(component).read_text(encoding="utf-8"))
        if not declared:
            return None
        try:
            props = json.loads(html.unescape(declared.group("props")))
        except json.JSONDecodeError as unreadable:
            raise ComponentPropsUnreadable(f"{component} declares its props (data-props) in JSON that does not read ({unreadable}): "
                                           f"mend it, then render again.") from unreadable
        if not isinstance(props, dict):
            raise ComponentPropsUnreadable(f"{component} declares its props (data-props) as {type(props).__name__}, not a JSON object "
                                           f"of prop names: write them as one object, then render again.")
        return set(props)


# What every ported component is handed besides the bound objects it takes: the path of the scenario on show, and the
# states the scenario's step groups reached, from its first group to the one on show.
_SCENE = ("scenario", "states")
# A component's declared props: the JSON of its script's data-props attribute, in either quote, its entities unread.
_DATA_PROPS = re.compile(r"""\bdata-props=(?P<quote>["'])(?P<props>.*?)(?P=quote)""", re.DOTALL)


# The screen's own methods: what it takes from the fixture, the position for the step group on show, and the press that
# moves the explorer on; and the states the scenario's step groups reached, from its first group to the one on show,
# each group's own state, a group that keeps none (as the Givens keep none) left out. Positions are kept by the scenario's path, and an outline's example row that keeps
# positions of its own by the outline's path and the row's place ("<path>/<place>"); any other row takes the
# outline's, so a project keeps them once per outline.
_OWN_METHODS = '''positions() {
return __POSITIONS__;
}
storyPosition() {
return __STORY_POSITION__;
}
stepGroupStates() {
return __STEP_GROUP_STATES__;
}
statesShown() {
const choice = this.choice();
if (!choice) return [];
const all = this.stepGroupStates();
const kept = all[choice.id + '/' + choice.row] || all[choice.id] || [];
const at = Math.max(0, Number(this.props.stepIndex) || 0);
return kept.slice(0, at + 1).filter(Boolean);
}
fromFixture(repositories, scenario, examples, step, bindings) {
return { bound: Object.assign({}, bindings || {}), repositories: repositories || {} };
}
paste(field) {
return {};
}
positionsFor(choice) {
if (!choice) return null;
const positions = this.positions();
return positions[choice.id + '/' + choice.row] || positions[choice.id] || null;
}
shownPosition() {
const groups = this.positionsFor(this.choice());
if (!groups || !groups.length) return this.storyPosition();
return groups[Math.min(Math.max(0, Number(this.props.stepIndex) || 0), groups.length - 1)];
}
advance(event) {
const pressed = event && event.target && event.target.closest && event.target.closest('button, a');
const groups = this.positionsFor(this.choice()) || [];
if (!pressed || !this.props.go || (Number(this.props.stepIndex) || 0) >= groups.length - 1) return;
const shown = this.choice();
if (!shown) return;
setTimeout(() => this.props.go(this.storyId(), shown.id, shown.row, (Number(this.props.stepIndex) || 0) + 1), 0);
}
'''


# The screen's frame: the screen's own width, centred, at least its own height, and a size container named
# canvas-screen, so the stylesheets' container rules (``screen_files.py``, ``mounted_view/scope-css.mjs``) lay the
# screen out at that width whatever the window; it holds its fixed and absolute children, so a sheet covers the screen.
FRAME_STYLE = ("box-sizing: border-box; width: {width}px; min-height: {height}px; margin: 0 auto; position: relative; "
               "container-type: inline-size; container-name: canvas-screen; contain: layout paint")


# What the markup reads: each object the scenario bound under its own name, all of them as `bound`, the repositories its
# Givens filled, the values of the outline row the explorer picked (`example`, by the Examples table's columns), the explorer's go, the path of the scenario on show (`scenario`), the states its step groups reached up to the one on show (`states`, each `{act: name}` as the UX map keeps it, none at the Givens), the step group's position, and the press that moves the explorer on.
_VALS = """...(st.bound || {}),
bound: st.bound || {},
repositories: st.repositories || {},
example: this.props.example || {},
go: this.props.go || null,
scenario: (this.choice() || {}).id || '',
states: this.statesShown(),
position: this.shownPosition(),
advance: (event) => this.advance(event)"""


@dataclass(frozen=True)
class StoryScreen:
    """A story's prototype screen: *markup* from one of its sources, which reads every domain object the scenario
    bound under its own name, and *positions*, by each scenario's path, one position per step group the explorer
    lists (an outline's row takes the outline's, unless it keeps its own under "<path>/<place>"), with *story_position* for a scenario that keeps none;
    *step_group_states*, kept the same way, each step group's own state, none for a group that keeps none of its own
    (the Givens, a group after the last pair's), so the markup is handed the states reached in order (``states``). *path* is the screen's
    path for the dev seed paste; *artboard* its own canvas path, for the explorer's Edit link. *theme* is the one theme
    CDD draws every screen in (``data-theme`` on the screen's frame, and the markup's own theme setting), so a project
    names it once. *story_path* is the path of the story it shows, which the fixtures bundle loads its scenarios
    by. *beside* is the prototype screen a production view stands in for, which the walk draws next to it
    at every step to report where their text differs. *width* and *height* are
    the screen's own size, a phone's by default: the markup draws in a frame that wide (``.canvas-screen``), on its
    artboard and inside the story explorer alike."""

    title: str
    story: str
    markup: ScreenMarkup
    positions: dict[str, list[dict]]
    story_position: dict = field(default_factory=dict)
    step_group_states: dict[str, list[Optional[dict]]] = field(default_factory=dict)
    root_class: str = "story-screen"
    path: str = ""
    width: int = 390
    height: int = 844
    artboard: str = ""
    theme: str = ""
    beside: Optional["StoryScreen"] = None
    story_path: str = ""

    @property
    def position_settings(self) -> list[str]:
        """Every setting a position names, sorted."""
        return sorted({*self.story_position, *(setting for groups in self.positions.values() for group in groups for setting in group)})

    @property
    def html(self) -> str:
        frame = FRAME_STYLE.format(width=self.width, height=self.height)
        themed = f' data-theme="{self.theme}"' if self.theme else ""
        body = (f'<div class="canvas-screen"{themed} style="{frame}" onClickCapture="{{{{ advance }}}}">\n'
                f'{self.markup.body_for(self.position_settings, self.theme)}\n</div>')
        own = (_OWN_METHODS.replace("__POSITIONS__", json.dumps(self.positions)).replace("__STORY_POSITION__", json.dumps(self.story_position))
               .replace("__STEP_GROUP_STATES__", json.dumps(self.step_group_states)))
        return FixtureScreen(
            title=self.title,
            head="\n".join(part for part in (self.markup.head, FIXTURES_SCRIPT) if part),
            root_class=self.root_class,
            body=body,
            source=ScenarioSource(self.story, self.story_path, "", self.path),
            own_methods=own,
            vals=_VALS,
            width=self.width,
            height=self.height,
            artboard=self.artboard,
        ).html
