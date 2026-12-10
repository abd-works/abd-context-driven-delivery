"""HTML(+JS[+CSS]) channel - one channel; fidelity deepens brand/css."""

from __future__ import annotations

import html
import json
from pathlib import Path

from cdd_guidance.practices.ux.model.explorer_tree import ExplorerTree
from cdd_guidance.practices.ux.model.json.nodes import JsonControl, JsonStoryDemoControl, JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Region, Screen, StoryStep
from cdd_guidance.practices.ux.model.reference_paths import ReferencePaths
from cdd_guidance.practices.ux.model.ux_map import UxMap

_SHELL_PATH = Path(__file__).resolve().parents[2] / "templates" / "html" / "mockup_shell.html"
_MODEL_MARKER = "<!-- ux-map-json:"
_COMMENT_END = "-->"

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

    map_file_suffixes = (".html",)
    not_a_map_failures = (*JsonUxMap.not_a_map_failures, UxMapNotEmbedded)
    # The page is one render of the whole map: its screens' markup, its explorer tree and its transitions are drawn from
    # every screen at once, so a node edit renders the page (``record_read``, ``record_rendered``), and only the lines
    # the edit changed are written over it.
    records_in_lines = False

    def record_read(self, lines: list[str]) -> UxMap:
        """The map the page lines write carries, read whole, rendered back by itself (``record_rendered``)."""
        read = self.parse("\n".join(lines))
        read.records_read = read
        return read

    def record_rendered(self, read: UxMap) -> list[str]:
        """read, the map of a page, written as the page this format renders of it."""
        return read.save().splitlines()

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
        shell = _SHELL_PATH.read_text(encoding="utf-8")
        for marker, value in self._shell_values().items():
            shell = shell.replace(marker, value)
        return shell

    def _shell_values(self) -> dict[str, str]:
        screens = "".join(self._screen_html(screen, index) for index, screen in enumerate(self.screens))
        return {
            "@@TITLE@@": _text(self.scope or self.name),
            "@@SCREENS@@": screens or "<p>No screens yet.</p>",
            "@@EXPLORER_TREE@@": self._script_json(ExplorerTree(list(self.screens)).as_json()),
            "@@ENSURE_HINT@@": self._ensure_hint(),
            "@@STORY_IMPORTS@@": self._module_imports(self.story_references, "data-ux-story-ref"),
            "@@OBJECT_IMPORTS@@": self._module_imports(self.object_references, "data-ux-object-ref"),
            "@@TRANSITIONS_JS@@": ",\n".join(
                "    " + self._script_json({"from": t.from_name, "to": t.to_name, "trigger": t.trigger})
                for t in self.transitions
            ),
            # ">" is written as its JSON escape, so no value can close the comment the map is carried in.
            "@@MODEL_JSON@@": super().save().replace(">", "\\u003e"),
        }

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


def _text(text: str) -> str:
    """Text and attribute values escaped for HTML."""
    return html.escape(text or "", quote=True)
