"""HTML(+JS[+CSS]) channel - one channel; fidelity deepens brand/css."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Callable

from cdd_guidance.practices.ux.model.explorer_tree import ExplorerTree
from cdd_guidance.practices.ux.model.json.nodes import JsonControl, JsonStoryDemoControl, JsonUxMap, RecordsRead
from cdd_guidance.practices.ux.model.nodes import Region, Screen, StoryStep
from cdd_guidance.practices.ux.model.reference_paths import ReferencePaths
from cdd_guidance.practices.ux.model.ux_map import UxMap

_SHELL_PATH = Path(__file__).resolve().parents[2] / "templates" / "html" / "mockup_shell.html"
_MODEL_MARKER = "<!-- ux-map-json:"
# A marker of the shell, which a page writes a part at, such as `@@SCREENS@@`.
_MARKER = re.compile(r"@@[A-Z_]+@@")
# How the page writes ">" in the document it carries, so no value can close the comment it is carried in.
_ESCAPED_CLOSE = "\\u003e"
_COMMENT_END = "-->"
# The indent the shell writes the first screen's markup at; each other screen's line is written at it too.
_SCREENS_INDENT = " " * 8

JsonDocument = dict[str, object]
"""A JSON object the page carries in a script: the explorer tree, or one transition."""


class UxMapNotEmbedded(ValueError):
    """The HTML holds no UX map to read. Only a page this format rendered carries one, as JSON in a ux-map-json
    comment; any other HTML is a mockup to look at, not a source to parse."""


_VISUAL_STATES = frozenset({"selected", "disabled", "primary", "expanded", "collapsed", "hidden", "checked", "error"})


class HtmlControl(JsonControl):
    """A control in the review page: a visible affordance for its control type, with the data attributes the
    mockup's scripts read to follow its interactions."""

    def html(self) -> str:
        ctype = (self.control_type or "").lower()
        visual = {state.lower() for state in self.states} & _VISUAL_STATES
        writer = _CONTROL_WRITERS.get(ctype)
        if writer is not None:
            return writer(self, visual)
        if ctype == "error" or "error" in visual:
            return f'<div class="control error"{self._name_attr()}{self._flag(visual, "hidden")}>! {_text(self.label)}</div>'
        return (
            f'<div class="control{self._flag(visual, "selected")}{self._flag(visual, "disabled")}" data-type="{ctype or "unknown"}"'
            f'{self._name_attr()}{self._flag(visual, "hidden")}>{_text(self.label)}</div>'
        )

    def _data_attributes(self) -> str:
        """Where its interactions go, then the Story Demo runner's attributes."""
        return f"{self._interaction_attrs()}{self._demo_attrs()}"

    def _input_key(self) -> str:
        """The field a number input fills: its bound field, else its name."""
        return self.bound_field or self.name

    def _flag(self, visual: set[str], state: str) -> str:
        """The class or attribute a visual state adds: ` selected` for a selected control, nothing when it is not."""
        return f" {state}" if state in visual else ""

    def _name_attr(self) -> str:
        return f' data-name="{_text(self.name)}"'

    def _interaction_attrs(self) -> str:
        goto = trigger = effect = ""
        for interaction in self.interactions:
            if interaction.destination is not None:
                goto = f' data-goto="{_text(interaction.destination.name)}"'
            if interaction.trigger:
                trigger = f' data-trigger="{_text(interaction.trigger)}"'
            if interaction.effect:
                effect = f' data-effect="{_text(interaction.effect)}"'
        return f"{goto}{trigger}{effect}"

    def _demo_values(self) -> dict:
        return {"data-bound-field": self.bound_field}

    def _demo_attrs(self) -> str:
        """The data attributes the Story Demo runner reads to fill and run a generated mockup's controls."""
        return "".join(f' {attribute}="{_text(value)}"' for attribute, value in self._demo_values().items() if value)

    def _button(self, visual: set) -> str:
        return (
            f'<button type="button" class="control button{self._flag(visual, "primary")}{self._flag(visual, "selected")}'
            f'{self._flag(visual, "disabled")}"{self._name_attr()}{self._data_attributes()}{self._flag(visual, "hidden")}>'
            f"{_text(self.label)}</button>"
        )

    def _text_input(self, visual: set) -> str:
        return (
            f'<label class="control{self._flag(visual, "disabled")}"{self._name_attr()}{self._flag(visual, "hidden")}>{_text(self.label)} '
            f'<input type="text" value="" placeholder="________" /></label>'
        )

    def _number_input(self, visual: set) -> str:
        return (
            f'<label class="control{self._flag(visual, "disabled")}"{self._name_attr()}{self._flag(visual, "hidden")}>{_text(self.label)} '
            f'<input type="number" min="1" step="1" value="1" '
            f'data-input-field="{_text(self._input_key())}" /></label>'
        )

    def _bound_list(self, visual: set) -> str:
        # Domain-agnostic list: the mount script paints one item per entry at the bound_field expose path.
        # item_story_steps => clicking an item runs its When; else set_input => clicking an item only selects it.
        return (
            f'<div class="control" data-type="bound-list" data-bound-list'
            f'{self._name_attr()}{self._data_attributes()}{self._flag(visual, "hidden")}>'
            f'<div class="field dimmed">(list loads with story)</div></div>'
        )

    def _dropdown(self, visual: set) -> str:
        options = [state for state in self.states if state.lower() not in visual] or [self.label]
        choices = "".join(f'<option value="{_text(option.lower())}">{_text(option)}</option>' for option in options)
        return (
            f'<label class="control{self._flag(visual, "disabled")}"{self._name_attr()}{self._flag(visual, "hidden")}>{_text(self.label)} '
            f"<select>{choices}</select></label>"
        )

    def _checkbox(self, visual: set) -> str:
        checked = " checked" if visual & {"checked", "selected"} else ""
        return (
            f'<label class="control{self._flag(visual, "disabled")}"{self._name_attr()}{self._flag(visual, "hidden")}>'
            f'<input type="checkbox"{checked}{self._flag(visual, "disabled")} /> {_text(self.label)}</label>'
        )

    def _tree(self, visual: set) -> str:
        twist = "v" if "expanded" in visual else ">" if "collapsed" in visual else "."
        role = ' data-role="folder"' if visual & {"expanded", "collapsed"} else ""
        return (
            f'<div class="tree-node{self._flag(visual, "selected")}" data-type="tree"{self._name_attr()}{role}'
            f'{self._data_attributes()}{self._flag(visual, "hidden")}><span class="twist">{twist}</span>{_text(self.label)}</div>'
        )

    def _list(self, visual: set) -> str:
        return (
            f'<div class="control{self._flag(visual, "selected")}{self._flag(visual, "disabled")}" data-type="list"'
            f'{self._name_attr()}{self._data_attributes()}{self._flag(visual, "hidden")}>{_text(self.label)}</div>'
        )


class HtmlStoryDemoControl(JsonStoryDemoControl, HtmlControl):
    """A Story Demo control in the review page: it also carries the steps it runs and the input it fills."""

    def _input_key(self) -> str:
        """The scenario input it fills, else its bound field, else its name."""
        return self.set_input or super()._input_key()

    def _demo_values(self) -> dict:
        return {
            **super()._demo_values(),
            "data-story-steps": self._steps_json(self.story_steps),
            "data-set-input": self.set_input,
            "data-item-story-steps": self._steps_json(self.item_story_steps),
            "data-item-value": self.item_value,
            "data-item-label": self.item_label,
        }

    def _steps_json(self, steps: list[StoryStep]) -> str:
        """The steps as the Story Demo runner reads them from a data attribute; nothing when there are none."""
        return json.dumps([step.as_run() for step in steps], separators=(",", ":"), ensure_ascii=False) if steps else ""


_CONTROL_WRITERS = {
    **dict.fromkeys(("button", "button-bar"), HtmlControl._button),
    **dict.fromkeys(("text", "input"), HtmlControl._text_input),
    **dict.fromkeys(("number", "quantity"), HtmlControl._number_input),
    **dict.fromkeys(("bound-list", "list-host"), HtmlControl._bound_list),
    **dict.fromkeys(("dropdown", "select"), HtmlControl._dropdown),
    **dict.fromkeys(("checkbox", "check"), HtmlControl._checkbox),
    "tree": HtmlControl._tree,
    **dict.fromkeys(("list", "listbox"), HtmlControl._list),
}


class HtmlUxMap(JsonUxMap):
    """Render a review shell: mockup on the left, story explorer on the right. The shell carries the map's JSON
    document, so this is the JSON format inside a page: parse reads back the document the shell carries; HTML
    written any other way is not a parse source. Its controls are HtmlControls, which write their own markup."""

    document_suffixes = (".html",)
    facts_left_out = ("showsSteps",)
    not_a_map_failures = (*JsonUxMap.not_a_map_failures, UxMapNotEmbedded)

    def document_line(self, lines: list[str]) -> int:
        """The line the document the page carries in its ux-map-json comment opens on, where the map's own record
        starts; 0 when the page carries none."""
        return next((number + 1 for number, line in enumerate(lines) if _MODEL_MARKER in line), -1) + 1

    def records_reading(self) -> "PageRecordsRead":
        """The map a record of the page's document is read alone into, which writes it again as the page carries it."""
        return PageRecordsRead.create()

    def parts_drawn(self, lines: list[str]) -> list[tuple[int, int, list[str]]]:
        """Each part of the page lines write that its screens are drawn in, such as their markup, the explorer tree and
        the transitions, as the first and last line it is on and its lines drawn again from the map the page now
        carries (*PageShell*)."""
        return PageShell().parts_drawn(lines, type(self).from_document(self.carried_document("\n".join(lines)))._shell_values())

    def reads_file(self, file: Path, text: str) -> bool:
        """A page this format rendered, which carries its map in a ux-map-json comment; any other page holds no map."""
        return _MODEL_MARKER in text
    control_type = HtmlControl
    story_demo_control_type = HtmlStoryDemoControl

    def parse(self, text: str, file: str = "") -> UxMap:
        return type(self).from_document(self.carried_document(text))

    def carried_document(self, text: str) -> JsonDocument:
        """The map's JSON document the page carries in its ux-map-json comment; a page with none is refused as
        *UxMapNotEmbedded*."""
        start = text.find(_MODEL_MARKER)
        end = text.find(_COMMENT_END, start + len(_MODEL_MARKER)) if start >= 0 else -1
        if end < 0:
            raise UxMapNotEmbedded("This HTML has no ux-map-json comment; render the map to HTML to read it back.")
        return json.loads(text[start + len(_MODEL_MARKER):end].strip())

    def save(self) -> str:
        return PageShell().rendered(self._shell_values())

    def _shell_values(self) -> dict[str, Callable[[], str]]:
        """What the shell writes at each of its markers, each made only when a part that holds the marker is drawn."""
        return {
            "@@TITLE@@": lambda: _text(self.scope or self.name),
            "@@SCREENS@@": self._screens_html,
            "@@EXPLORER_TREE@@": lambda: self._script_json(ExplorerTree(list(self.screens)).as_json()),
            "@@ENSURE_HINT@@": self._ensure_hint,
            "@@STORY_IMPORTS@@": lambda: self._module_imports(self.story_references, "data-ux-story-ref"),
            "@@OBJECT_IMPORTS@@": lambda: self._module_imports(self.object_references, "data-ux-object-ref"),
            "@@TRANSITIONS_JS@@": lambda: ",\n".join(
                "    " + self._script_json({"from": t.from_name, "to": t.to_name, "trigger": t.trigger})
                for t in self.transitions
            ),
            # ">" is written as its JSON escape, so no value can close the comment the map is carried in.
            "@@MODEL_JSON@@": lambda: JsonUxMap.save(self).replace(">", _ESCAPED_CLOSE),
        }

    def _screens_html(self) -> str:
        """Each screen's markup on a line of its own, at the indent the shell writes the first at, so a node edit
        writes only the lines of the screens it changes."""
        screens = f"\n{_SCREENS_INDENT}".join(self._screen_html(screen, index) for index, screen in enumerate(self.screens))
        return screens or "<p>No screens yet.</p>"

    def _script_json(self, document: JsonDocument) -> str:
        """JSON for a script element; "<" is escaped so no value can close the script."""
        return json.dumps(document).replace("<", "\\u003c")

    def _module_imports(self, paths: ReferencePaths, marker: str) -> str:
        return "\n".join(f'  <script type="module" src="{_text(path)}" {marker}></script>' for path in paths)

    def _ensure_hint(self) -> str:
        if self.story_references or self.object_references:
            return ""
        return (
            "  <!-- Link story/object JS via Ux.ensure_javascript "
            "(Stories/CE transform to javascript) then set story_references / "
            "object_references on the UxMap. -->\n"
        )

    def _screen_html(self, screen: Screen, index: int) -> str:
        hidden = " hidden" if index else ""
        regions = "".join(self._region_html(region) for region in screen.regions)
        stories = [link.key for link in screen.story_links]
        layout_attr = f' data-layout="{_text(screen.layout)}"' if screen.layout else ""
        return (
            f'<article class="screen" data-slug="{_text(screen.slug)}"'
            f"{layout_attr}{hidden}>"
            f"<h2>{_text(screen.name)}</h2>"
            f'<p class="layout">{_text(screen.layout) or "-"}</p>'
            f'<div class="regions">{regions}</div>'
            f'<p class="screen-stories">Stories: {_text(" . ".join(stories)) or "-"}</p>'
            f"</article>"
        )

    def _region_html(self, region: Region) -> str:
        controls = "".join(control.html() for control in region.controls)
        placeholder = f'<p class="region-placeholder">{_text(region.name)}</p>'
        return (
            f'<section class="region" data-area="{_text(region.area)}" data-region="{_text(region.name)}">'
            f"<h3>{_text(region.name)}</h3>{controls or placeholder}</section>"
        )


class PageRecordsRead(RecordsRead):
    """A record of the document a page carries, read alone, written again as the page carries it: each ">" as its
    JSON escape, so no value can close the comment the document is carried in."""

    def record_rendered(self, read: Any) -> list[str]:
        return [line.replace(">", _ESCAPED_CLOSE) for line in super().record_rendered(read)]


class PageShell:
    """*PageShell* is the mockup shell a page is made from: its template, whose markers each part of the page is
    written at, such as ``@@SCREENS@@``. A page is the template with each marker's value written in; a node edit draws
    again only the parts its screens are drawn in, each found between the lines of the template around it."""

    # The markers whose parts a node edit can change: what the page shows of its screens.
    DRAWN = frozenset({"@@TITLE@@", "@@SCREENS@@", "@@EXPLORER_TREE@@", "@@TRANSITIONS_JS@@",
                       "@@STORY_IMPORTS@@", "@@OBJECT_IMPORTS@@", "@@ENSURE_HINT@@"})

    def __init__(self) -> None:
        self._template = _SHELL_PATH.read_text(encoding="utf-8")
        self._lines = self._template.splitlines()

    def rendered(self, values: dict[str, Callable[[], str]]) -> str:
        """The page, every marker of the template written as values make it."""
        page = self._template
        for marker, value in values.items():
            page = page.replace(marker, value())
        return page

    def parts_drawn(self, page: list[str], values: dict[str, Callable[[], str]]) -> list[tuple[int, int, list[str]]]:
        """Each part of page that holds a marker of DRAWN, as the first and last line it is on in page and its lines
        as values now make them. A part is a run of the template's lines that hold markers; page writes every other
        line of the template as it is, so a part runs from the line after the one before it to the line before the
        one after it."""
        drawn, at, index = [], 0, 0
        while index < len(self._lines):
            if not _MARKER.search(self._lines[index]):
                at, index = at + 1, index + 1
                continue
            run = index
            while index < len(self._lines) and _MARKER.search(self._lines[index]):
                index += 1
            after = self._lines[index] if index < len(self._lines) else None
            first = at
            while at < len(page) and page[at] != after:
                at += 1
            markers = {marker for line in self._lines[run:index] for marker in _MARKER.findall(line)}
            if markers & self.DRAWN:
                text = "\n".join(self._lines[run:index])
                for marker in markers:
                    text = text.replace(marker, values[marker]())
                drawn.append((first + 1, at, text.split("\n")))
        return drawn


def _text(text: str) -> str:
    """Text and attribute values escaped for HTML."""
    return html.escape(text or "", quote=True)
