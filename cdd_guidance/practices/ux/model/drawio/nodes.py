"""Draw.io channel - IA via drawio-ux CLI (Detailed IA + Site Map).

Render copies the UxMap into a DrawioUxMap, whose screens and regions spell their own part of the drawio-ux
command line's state, and invokes `drawio_ux.mjs write`.
Parse prefers the Site Map page for screens/transitions; each screen's layout, regions, controls, stories, and
domain terms come from the Detailed IA page when present. The diagram shows screens, their regions, the labels of the
controls a region holds, transitions, and, in the callout under each screen, the stories and scenarios the
screen and each of its controls serve, each a link to where it is written when it has one, with the screen's domain
terms, and, on the Site Map beside the screens, a note for each content type (its hierarchy and key actions) and each
nav component (its kind and the screens it reaches), read back by the heading of each line; beside what it shows it
keeps, as
style keys on its cells (``uxLayout``, ``uxArea``, ``uxControls``, ``uxNames``, ``uxPaths``, ``uxNav``), a screen's
layout, a region's area, each control's type and, where it is not its label, its name, the path of each screen a nav
component reaches, and a transition's kind of navigation, so a drawing
reads back what was drawn. A Story Demo control is drawn as any other control. A control's states, interactions, bound
field and story steps, descriptions, and the map's name are not drawn; the fidelity's
``leaves_out`` says so.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, Optional

from harness.graph.drawn_ids import DrawnPaths
from harness.installation.json_file import JsonFile
from cdd_guidance.practices.ux.model.nodes import (
    ContentType, Control, NavComponent, Region, Screen, ServesStories, StoryDemoControl, Transition,
)
from cdd_guidance.practices.ux.model.served import NavType, Served
from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR
from cdd_guidance.practices.ux.model.story_link import StoryLink
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.drawio import CellStyle, DrawioCell, DrawioFile, KeepsDocumentInDrawing, UnreadableDrawio
from harness.guidance.practice_formats import Written

_CLI = Path(__file__).with_name("drawio_ux.mjs")
# Writing a two-page diagram takes well under a second; a write still running after this has hung.
_CLI_TIMEOUT_SECONDS = 60
# A Site Map edge drawn both ways carries both triggers in one label, "there / back".
_BOTH_WAYS = " / "
# The style keys the drawing keeps for its reader beside what it shows.
_LAYOUT_KEY, _AREA_KEY, _CONTROLS_KEY, _NAMES_KEY, _NAV_KEY = "uxLayout", "uxArea", "uxControls", "uxNames", "uxNav"
# The style key a nav component's note keeps the path of each screen it reaches under.
_PATHS_KEY = "uxPaths"
# The control types the command line draws as a form's rows, and as a list's.
_FORM_TYPES = frozenset({"text", "dropdown", "checkbox"})
_LIST_TYPES = frozenset({"list", "tree"})
_BUTTON = "button"
# The fill the command line gives a region's action strip.
_ACTION_STRIP_FILL = "#f0f0f0"
_TERMS = "domain terms:"
# The headings of the notes the Site Map page draws beside the screens, one note for each content type and each nav
# component the screens share, and of the lines under each.
_CONTENT_TYPE, _HIERARCHY, _KEY_ACTIONS = "content type:", "hierarchy:", "key actions:"
_NAV_COMPONENT, _NAV_KIND = "nav component:", "kind:"
# A callout line that lists what one control serves: `Add To Cart › Quantity serves steps: ...`.
_CONTROL_LINE = re.compile(r"^(?P<by>.+?) serves (?P<kind>stories|scenarios|steps|step_keys|step_states|story_steps|item_story_steps):\s*(?P<items>.*)$", re.IGNORECASE)
# A link as a cell's label draws it, which reads back as the markdown link the other formats write.
_ANCHOR = re.compile(r"<a\s+href=\"(?P<target>[^\"]*)\"[^>]*>(?P<text>.*?)</a>", re.IGNORECASE)
# What a draw.io file holds when it is a UX map: the command line's own mark, or one of the two pages it draws.
_UX_DRAWING_MARKS = ('host="drawio-ux"', 'name="Site Map"', 'name="Detailed IA"')
_LINE_BREAK = re.compile(r"<br\s*/?>")


class DrawioCliMissing(FileNotFoundError):
    """The vendored drawio-ux command line is not beside this module, so no diagram can be written."""


class DrawioCliFailed(RuntimeError):
    """The drawio-ux command line exited with an error or wrote no diagram."""


class DrawioCliTimedOut(DrawioCliFailed):
    """The drawio-ux command line ran past its timeout and was stopped."""


# Layouts the CLI templates understand (alias -> CLI id).
_CLI_LAYOUTS = {
    "stack": "stack",
    "list": "stack",
    "modal": "modal",
    "modal-dialog": "modal",
    "form": "form",
    "sidebar": "sidebar",
    "split-screen": "split-screen",
    "flyout": "flyout",
    "flyout-panel": "flyout",
    "holy-grail": "holy-grail",
}


class UxCellStyle(CellStyle):
    """One cell's draw.io style as the UX map reads it: what a cell of a mockup draws, from the keys its style holds,
    such as ``strokeColor=none;uxArea=panel;``, and where the cell is drawn."""

    def __init__(self, cell: ET.Element) -> None:
        super().__init__(cell.get("style", ""))
        self._cell = DrawioCell(cell)

    @property
    def is_action_strip(self) -> bool:
        return self.value("fillColor") == _ACTION_STRIP_FILL

    @property
    def draws_controls(self) -> bool:
        """Whether the cell shows a region's controls, not a region: it names their types, it is an unframed row, or
        it is the grey action strip."""
        return _CONTROLS_KEY in self or self.value("strokeColor") == "none" or self.is_action_strip

    @property
    def control_types(self) -> list[str]:
        """The type of each control the cell shows, in the order it shows them; none for a cell that keeps none."""
        return self.value(_CONTROLS_KEY).split(",") if _CONTROLS_KEY in self else []

    @property
    def control_names(self) -> list[str]:
        """The name of each control the cell shows, in the order it shows them, empty for one named as it is labelled;
        none for a cell that keeps none."""
        return self.value(_NAMES_KEY).split(",") if _NAMES_KEY in self else []

    @property
    def paths(self) -> list[str]:
        """The path of each screen a nav component's note reaches, in its order; none for a cell that keeps none."""
        return self.value(_PATHS_KEY).split(",") if _PATHS_KEY in self else []

    @property
    def corner(self) -> tuple[float, float]:
        """Where the cell's top left corner is drawn; the page's own corner for a cell with no geometry."""
        box = self._cell.box
        return (box.x, box.y) if box is not None else (0.0, 0.0)


class DrawnServed(ServesStories):
    """What a screen or a control serves as the callout draws it: each story, scenario, and step a link to its path."""

    def drawn(self, kind: str) -> list[str]:
        """The label markup of each thing of kind this node serves, then of each link of kind it holds that names no path."""
        return [*(self._markup(link) for link in self.links_of(kind)), *(html.escape(written, quote=False) for written in self.links_without_path.get(kind, []))]

    def _markup(self, link: StoryLink) -> str:
        text = html.escape(link.key, quote=False)
        return f'<a href="#{html.escape(link.path)}">{text}</a>' if link.path else text


class DrawioControl(Control, DrawnServed):
    """A control as the Detailed IA page shows it: its label, in a row of its region or on the region's action strip,
    and what it serves, in the callout under its screen."""

    @classmethod
    def from_cell(cls, cell: ET.Element) -> list["DrawioControl"]:
        """The controls one cell shows, each with the type and the name the cell keeps for it, else named as it is
        labelled. Where the cell keeps no type, a control on an action strip, or one a form shows in brackets as
        ``[Pay]``, is a button."""
        style = UxCellStyle(cell)
        labels = [label.strip() for label in _plain_text(cell.get("value", "")).split(Served.BESIDE) if label.strip()]
        kinds, names = style.control_types, style.control_names
        controls = []
        for index, label in enumerate(labels):
            kind = kinds[index] if index < len(kinds) else (_BUTTON if style.is_action_strip else "")
            if label.startswith("[") and label.endswith("]") and kind in ("", _BUTTON):
                label, kind = label[1:-1].strip(), _BUTTON
            name = names[index].strip() if index < len(names) else ""
            control = cls(name or label, index)
            control.control_type = kind
            control.label = label if name else ""
            controls.append(control)
        return controls

    @property
    def kept_name(self) -> str:
        """The name the drawing keeps beside this control's label: its name when it is not what it shows, else
        nothing, so a person who relabels it in draw.io renames it."""
        return self.name if self.label != self.name else ""

    @property
    def row_label(self) -> str:
        """What a form's row shows for this control: a button in brackets."""
        return f"[{self.label}]" if self.control_type == _BUTTON else self.label


class DrawioStoryDemoControl(StoryDemoControl, DrawioControl):
    """A control of a mockup that runs story steps, drawn as any other control is: its label in its region and what it
    serves in the callout. The steps it runs are not drawn, so a drawing reads it back as a plain control."""


class DrawioRegion(Region):
    """A region on the Detailed IA page: a form, a list with its actions, or chrome, by the controls it holds."""

    @classmethod
    def from_cell(cls, cell: ET.Element, index: int) -> Optional["DrawioRegion"]:
        """The region a cell inside a screen's box draws; none for a cell that draws no region (a cell that shows
        controls, an annotation, or one with no text)."""
        name = _plain_text(cell.get("value", ""))
        style = UxCellStyle(cell)
        if cell.get("vertex") != "1" or style.draws_controls or not name or _is_annotation(name):
            return None
        region = cls(name, index)
        region.area = style.value(_AREA_KEY)
        return region

    def read_controls(self, cell: ET.Element, control_type: type[DrawioControl]) -> None:
        """Take the controls cell shows, each once, since a list's row is drawn twice. Its buttons come after its other
        controls, as the drawing shows them apart."""
        shown = [control for control in control_type.from_cell(cell) if all(held.name != control.name for held in self.controls)]
        ordered = sorted([*self.controls, *shown], key=lambda control: control.control_type == _BUTTON)
        self.controls.refill(ordered)
        self._renumber(self.controls)

    def cli_record(self) -> Dict[str, Any]:
        """This region in the drawio-ux command line's state: every control it holds is shown, a form's one to a row,
        a list's in its rows with its buttons on the action strip, each with its type kept beside it."""
        record = {"name": self.name, "area": self.area or "body", "uxArea": self.area}
        controls = list(self.controls)
        if not controls:
            return {**record, "type": "chrome", "dimmed": False}
        buttons = [control for control in controls if control.control_type == _BUTTON]
        shown = [control for control in controls if control.control_type != _BUTTON]
        kinds = {control.control_type for control in shown}
        if kinds & _FORM_TYPES and not kinds & _LIST_TYPES:
            rows = shown + buttons
            return {**record, "type": "form", "fields": [control.row_label for control in rows],
                    "fieldKinds": [control.control_type for control in rows], "fieldNames": [control.kept_name for control in rows]}
        return {**record, "type": "list", "fields": [control.label for control in shown],
                "fieldKinds": [control.control_type for control in shown], "fieldNames": [control.kept_name for control in shown],
                "actions": [control.label for control in buttons], "actionNames": [control.kept_name for control in buttons]}


class DrawioScreen(Screen, DrawnServed):
    """A screen on the Site Map and Detailed IA pages, laid out in its column with the CLI layout its own is closest to."""

    @classmethod
    def from_cell(cls, cell: ET.Element, index: int) -> Optional["DrawioScreen"]:
        """The screen a top-level box on the Site Map draws; none for a cell that draws no screen."""
        name = _plain_text(cell.get("value", ""))
        if cell.get("vertex") != "1" or cell.get("parent") != "1" or not name or _is_annotation(name):
            return None
        return cls(name, index)

    def read_detail(self, detailed: ET.Element, ux_map: "DrawioUxMap") -> None:
        """What the Detailed IA page draws of this screen, in the box titled with its name: its layout, its regions
        with the controls each shows, and the stories and domain terms in the callout under the box. Its regions and
        controls are made of ux_map's node types."""
        boxes = [
            cell
            for cell in detailed.iter("mxCell")
            if cell.get("vertex") == "1" and cell.get("parent") == "1" and _plain_text(cell.get("value", "")) == self.name
        ]
        if not boxes:
            return
        self.layout = UxCellStyle(boxes[0]).value(_LAYOUT_KEY)
        self._read_regions(detailed, {box.get("id", "") for box in boxes}, ux_map)
        callout = Callout.under(boxes[0], detailed)
        if callout is not None:
            callout.annotate(self)

    def _read_regions(self, detailed: ET.Element, boxes: set[str], ux_map: "DrawioUxMap") -> None:
        """Its regions, the framed cells inside its boxes, each with the controls the cells after it show; a region
        drawn twice is read once."""
        region: Optional[DrawioRegion] = None
        for cell in detailed.iter("mxCell"):
            if cell.get("parent", "") not in boxes:
                continue
            if UxCellStyle(cell).draws_controls:
                if region is not None:
                    region.read_controls(cell, ux_map.control_type)
                continue
            found = ux_map.region_type.from_cell(cell, len(self.regions))
            if found is None:
                continue
            region = next((held for held in self.regions if held.name == found.name), None)
            if region is None:
                region = found
                self.append_region(region)

    def cli_record(self, column: int) -> Dict[str, Any]:
        """This screen in the drawio-ux command line's state, in column. Its card on each page, and the stories callout
        under it, are said to draw it (*DrawnPaths*); the command line numbers each cell drawn inside its card under the
        card's id, which a drawing keys by the card's."""
        cell, flow = self.cell_id_of(self.drawn_path, self.name), self.redrawn_cell_ids_of(self.drawn_path, self.name)[0]
        for drawn, part in ((cell, "screen"), (flow, "flow"), (f"{cell}/callout", "callout")):
            DrawnPaths.drawn(drawn, self.node_path, part=part)
        return {
            "name": self.name,
            "id": cell,
            "flowId": flow,
            "layout": _CLI_LAYOUTS.get((self.layout or "").strip().lower(), "stack"),
            "uxLayout": self.layout,
            "tabOf": self.chrome_of.name if self.chrome_of else None,
            "col": column,
            "row": 0,
            "regions": [region.cli_record() for region in self.regions],
            "stories": self.drawn("Story"),
            "scenarios": self.drawn("Scenario"),
            "terms": list(self.domain_terms or self.domain_concepts),
            "alone": [{"heading": field, "text": html.escape(text, quote=False)} for field, text in self.served.alone_lines()],
            "served": self._served_by_controls(),
        }

    def _served_by_controls(self) -> list[Dict[str, Any]]:
        """One callout line for each kind of thing each control serves, under the control's region and name, then one
        for each field of steps it still serves alone, its value as JSON."""
        lines: list[Dict[str, Any]] = []
        for region in self.regions:
            for control in region.controls:
                by = f"{region.name}{KEY_SEPARATOR}{control.name}"
                lines += [{"by": by, "kind": heading.lower(), "items": control.drawn(kind)} for heading, kind in Served.KINDS if control.links_of(kind)]
                lines += [{"by": by, "kind": field, "items": [html.escape(text, quote=False)]} for field, text in control.served.alone_lines()]
        return lines

    def control_at(self, place: str) -> Optional[Control]:
        """The control a callout line names by its region and its own name, `Add To Cart › Quantity`."""
        return next(
            (control for region in self.regions for control in region.controls
             if f"{region.name}{KEY_SEPARATOR}{control.name}" == place),
            None,
        )


class DrawnNote:
    """A note the drawing shows as lines, each a heading and what it lists, `Domain terms: Book · Cart Line`; a link a
    line draws reads back as the markdown link the other formats write."""

    def __init__(self, cell: ET.Element) -> None:
        self._lines = [_plain_text(_ANCHOR.sub(r"[\g<text>](\g<target>)", line)) for line in _LINE_BREAK.split(cell.get("value", ""))]

    def listed(self, heading: str) -> str:
        """What the line that starts with heading lists after it; nothing when the note has no such line."""
        line = next((line for line in self._lines if line.lower().startswith(heading)), "")
        return line[len(heading):].strip()

    def listed_each(self, heading: str) -> list[str]:
        """Each thing the line that starts with heading lists, in its order."""
        return [item.strip() for item in self.listed(heading).split(Served.BESIDE) if item.strip()]


class Callout(DrawnNote):
    """The note the Detailed IA page draws under a screen: the stories, scenarios, and steps the screen serves and the
    domain terms it names, one line each, then a line for each kind of thing each of its controls serves."""

    @classmethod
    def under(cls, box: ET.Element, detailed: ET.Element) -> Optional["Callout"]:
        """The callout drawn under box: the annotation whose left edge is the box's, nearest below the box's top; none
        when the page draws none there."""
        left, top = UxCellStyle(box).corner
        below = [
            (UxCellStyle(cell).corner[1], order, cell)
            for order, cell in enumerate(detailed.iter("mxCell"))
            if cell.get("vertex") == "1" and cell.get("parent") == "1" and _is_annotation(_plain_text(cell.get("value", "")))
            and UxCellStyle(cell).corner[0] == left and UxCellStyle(cell).corner[1] >= top
        ]
        return cls(min(below, key=lambda found: found[:2])[2]) if below else None

    def annotate(self, screen: "DrawioScreen") -> None:
        """Give screen each story and scenario the callout lists for it, keep each field of steps it lists as served
        alone, attach each domain term it lists, and give each control of screen what its own lines list."""
        for heading, kind in Served.KINDS:
            screen.served.serve(kind, self.listed(f"{heading.lower()}:"))
        for term in self.listed_each(_TERMS):
            screen.attach_domain_term(term)
        for line in self._lines:
            served = _CONTROL_LINE.match(line)
            control = screen.control_at(served.group("by").strip()) if served is not None else None
            if control is not None:
                kind = served.group("kind")
                if not control.served.kept_alone(kind, served.group("items")):
                    control.served.serve(control.served.kind_headed(kind), served.group("items"))
            elif served is None:
                heading, _, text = line.partition(":")
                screen.served.kept_alone(heading, text)



class SharedNote(DrawnNote):
    """A note the Site Map page draws beside the screens for one content type, its hierarchy and key actions, or one
    nav component, its kind and the screens it reaches. A person can change a line and the next read takes it."""

    def __init__(self, cell: ET.Element) -> None:
        super().__init__(cell)
        self.style = UxCellStyle(cell)

    def read_into(self, ux_map: "DrawioUxMap") -> None:
        """Add to ux_map the content type or the nav component this note draws, a nav component reaching each screen of
        ux_map at a path the note keeps."""
        if self.listed(_CONTENT_TYPE):
            ux_map.content_types.append(ux_map.content_type_type.from_note(self, len(ux_map.content_types)))
        elif self.listed(_NAV_COMPONENT):
            ux_map.nav_components.append(ux_map.nav_component_type.from_note(self, len(ux_map.nav_components), ux_map))


class DrawioContentType(ContentType):
    """A content type as the Site Map page draws it: a note of its name, its hierarchy and its key actions."""

    @classmethod
    def from_note(cls, note: DrawnNote, index: int) -> "DrawioContentType":
        content_type = cls(note.listed(_CONTENT_TYPE), index)
        content_type.hierarchy = note.listed(_HIERARCHY)
        content_type.key_actions = note.listed_each(_KEY_ACTIONS)
        return content_type

    def cli_record(self) -> Dict[str, Any]:
        """This content type in the drawio-ux command line's state."""
        return {"name": self.name, "hierarchy": self.hierarchy, "keyActions": list(self.key_actions)}


class DrawioNavComponent(NavComponent):
    """A nav component as the Site Map page draws it: a note of its name, its kind and the screens it reaches."""

    @classmethod
    def from_note(cls, note: "SharedNote", index: int, ux_map: UxMap) -> "DrawioNavComponent":
        """The nav component note draws, reaching each screen of ux_map at a path the note keeps, in its order; a path
        no screen of the map is at reaches none, and the Destinations line the note shows, which a person may retype,
        reaches nothing by the names it lists."""
        nav = cls(note.listed(_NAV_COMPONENT), index)
        nav.ux_type = note.listed(_NAV_KIND)
        nav.destinations = [screen for path in note.style.paths if path for screen in ux_map.screens if screen.local_name == path.strip()]
        return nav

    def cli_record(self) -> Dict[str, Any]:
        """This nav component in the drawio-ux command line's state: the screens it reaches by name, as its note shows
        them, and by path, as the note keeps them."""
        return {"name": self.name, "uxType": self.ux_type, "destinations": [screen.name for screen in self.destinations],
                "destinationPaths": [screen.local_name for screen in self.destinations]}


class DrawioUxMap(KeepsDocumentInDrawing, UxMap):
    screen_type = DrawioScreen
    region_type = DrawioRegion
    control_type = DrawioControl
    story_demo_control_type = DrawioStoryDemoControl
    content_type_type = DrawioContentType
    nav_component_type = DrawioNavComponent
    cli_timeout_seconds: float = _CLI_TIMEOUT_SECONDS
    document_suffixes = (".drawio",)
    holds_whole_map = False
    # The facts of a node the format does not hold, so an edit of one alone passes it (``PersistentNode.edit_left_out_by``):
    # a screen's description, image and prototype, and a control's states, interactions and bound field, what a Story Demo
    # control fills and shows, a screen's inactive tabs, and the map's settings and references, as the fidelity's
    # ``leaves_out`` says.
    facts_left_out = ("interactions", "showsSteps", "description", "image", "prototype", "view", "theme", "theme_tokens", "prototype_screen", "production_views", "bound_field", "bound_property",
                      "states", *Control.STORY_DEMO_FIELDS, "inactive_tabs", "position_settings", "story_references", "object_references")
    not_a_map_failures = (UnreadableDrawio,)

    def reads_file(self, file: Path, text: str) -> bool:
        """A drawing the drawio-ux command line wrote, or one that has its Site Map or Detailed IA page; any other
        drawing is another practice's, such as a story map."""
        return any(mark in text for mark in _UX_DRAWING_MARKS)

    def parse(self, text: str, file: str = "") -> UxMap:
        """A new map of this format, read from a draw.io file."""
        ux_map = type(self).create()
        ux_map._read_pages(DrawioFile.from_text(text))
        return ux_map

    def _read_pages(self, drawing: DrawioFile) -> None:
        """Read the diagram's pages into this map: its screens from the Site Map page, what the Detailed IA page draws
        of each screen (its layout, regions, controls, stories, and domain terms), then the transitions drawn between
        screens."""
        site_map = drawing.page("Site Map")
        detailed = drawing.page("Detailed IA")
        source = (site_map or drawing.whole).element
        with self.batch_schema_sync():
            screens = self._read_screens(source)
            if detailed is not None:
                for screen in self.screens:
                    screen.read_detail(detailed.element, self)
            self._read_transitions(source, screens)
            self._read_shared(source)

    def _read_screens(self, source: ET.Element) -> dict[str, Screen]:
        """Each screen the page draws, by the id of the cell that draws it."""
        screens: dict[str, Screen] = {}
        for cell in source.iter("mxCell"):
            screen = self.screen_type.from_cell(cell, len(self.screens))
            if screen is not None:
                self.append_screen(screen)
                screens[cell.get("id", "")] = screen
        return screens

    def _read_shared(self, source: ET.Element) -> None:
        """Each content type and nav component the page draws beside the screens, in the order it draws them."""
        for cell in source.iter("mxCell"):
            text = _plain_text(cell.get("value", "")).lower()
            if cell.get("vertex") == "1" and text.startswith((_CONTENT_TYPE, _NAV_COMPONENT)):
                SharedNote(cell).read_into(self)

    def _read_transitions(self, source: ET.Element, screens: dict[str, Screen]) -> None:
        """Each edge between two screens is a transition; an edge drawn both ways, `there / back`, is two."""
        for cell in source.iter("mxCell"):
            origin, target = screens.get(cell.get("source", "")), screens.get(cell.get("target", ""))
            if cell.get("edge") != "1" or origin is None or target is None:
                continue
            trigger = _plain_text(cell.get("value", "")) or f"{origin.name} -> {target.name}"
            nav_type = self._nav_type_of(cell)
            if _BOTH_WAYS not in trigger:
                self._append_transition(trigger, origin, target).nav_type = nav_type
                continue
            there, back = [part.strip() for part in trigger.split(_BOTH_WAYS, 1)]
            self._append_transition(there, origin, target).nav_type = nav_type
            self._append_transition(back, target, origin).nav_type = nav_type

    def _nav_type_of(self, edge: ET.Element) -> NavType:
        """The kind of navigation an edge draws: the one it keeps, else a tab for a dashed line, else an action, the
        kind a transition is made with."""
        style = UxCellStyle(edge)
        return NavType.from_drawn(style.value(_NAV_KEY), style.value("dashed") == "1")

    def _append_transition(self, trigger: str, origin: Screen, target: Screen) -> Transition:
        transition = self.transition_type(trigger, len(self.transitions)).joining(origin, target)
        self.transitions.append(transition)
        return transition

    def render(self, canonical: UxMap, written: Written = Written()) -> str:
        """canonical as Detailed IA + Site Map: copied into a draw.io map with this map's timeout, which draws itself.
        previous is the drawing as it is now: a source that holds no screen, such as the UX context file, has nothing
        to draw, so a drawing that holds screens stays as it is rather than being written over with an empty one. A
        drawing that holds what canonical does not (a screen, a region, a control, a transition, a story or a domain
        term a person drew) keeps it: the drawing is laid out again, and nothing it showed is left out. What the
        drawing holds is the map the knowledge graph holds of it (``Written.model_written_over``). Each screen, region
        and control of the drawing is found at its path (``SamePaths``): a screen renamed is at another path."""
        previous = written.previous
        held = written.model_written_over(self) if previous else None
        if held is not None and not canonical.screens and held.screens:
            return previous

        drawn = self.copy_of(canonical)
        if held is not None:
            drawn.keep_what_only(held)
        drawn.cli_timeout_seconds = self.cli_timeout_seconds
        return drawn.save()

    def _cli_state(self, target: str) -> Dict[str, Any]:
        """This map as the state drawio_ux.mjs writes to target: its screens in columns and its transitions."""
        return {
            "target": target,
            "screens": [screen.cli_record(index) for index, screen in enumerate(self.screens)],
            "connections": [
                {
                    "from": transition.from_name,
                    "to": transition.to_name,
                    "label": transition.trigger or transition.name,
                    "dashed": transition.nav_type.is_tab,
                    "navType": transition.nav_type,
                    **_said_drawn(transition),
                }
                for transition in self.transitions
            ],
            "scope": self.scope,
            "content_types": [content_type.cli_record() for content_type in self.content_types],
            "nav_components": [nav.cli_record() for nav in self.nav_components],
        }

    def save(self) -> str:
        """Draw Detailed IA + Site Map through the vendored drawio-ux CLI."""
        if not _CLI.is_file():
            raise DrawioCliMissing(f"drawio-ux CLI missing: {_CLI}")
        with tempfile.TemporaryDirectory(prefix="ux-drawio-") as folder:
            out_path = Path(folder) / "information-architecture.drawio"
            state_path = JsonFile(Path(folder) / "state.json").write(self._cli_state(str(out_path)))
            self._run_cli(["node", str(_CLI), "write", str(out_path), str(state_path)])
            if not out_path.is_file():
                raise DrawioCliFailed(f"drawio-ux write produced no diagram at {out_path}")
            return out_path.read_text(encoding="utf-8")

    def _run_cli(self, command: list[str]) -> None:
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=False,
                                    timeout=self.cli_timeout_seconds)
        except subprocess.TimeoutExpired as error:
            raise DrawioCliTimedOut(f"drawio-ux write ran past {self.cli_timeout_seconds} seconds") from error
        if result.returncode != 0:
            raise DrawioCliFailed(f"drawio-ux write failed:\n{result.stdout}\n{result.stderr}")


def _is_annotation(name: str) -> bool:
    """Whether a cell's text is a note's, not a screen's or a region's: it starts with what a screen serves or with a
    content type or nav component the screens share, or lists domain terms or what a control serves."""
    lower = name.lower()
    headings = [heading.lower() for heading, _kind in Served.KINDS]
    starts = any(lower.startswith(f"{heading}:") for heading in headings) or lower.startswith((_CONTENT_TYPE, _NAV_COMPONENT))
    return starts or _TERMS in lower or any(f" serves {heading}:" in lower for heading in headings)



def _plain_text(markup: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", markup or "")
    return html.unescape(re.sub(r"\s+", " ", plain)).strip()


def _said_drawn(transition: Transition) -> dict[str, str]:
    """The ids the drawing gives transition's arrow on each page, each said to draw it (*DrawnPaths*)."""
    ids = transition.drawn_ids
    for part, drawn in ids.items():
        DrawnPaths.drawn(drawn, transition.node_path, part=part)
    return ids
