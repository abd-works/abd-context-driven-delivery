"""JSON channel - the whole UxMap as one JSON document; every other format can round-trip through it.

The document is a straight port of the model. Each JSON node writes its own record (`as_record`) and reads one back
(`from_record`): the node's ``type`` as the model names it and its ``name``, then its fields under the
model's own names, such as ``story_keys``, ``scenario_keys``, ``step_keys`` and ``step_states`` for what a screen or a
control shows. The map's context is one record (``context``). A link to a screen (a transition's ``from_screen`` and
``to_screen``, a tab's ``chrome_of``, an interaction's ``destination``, a navigation component's ``destinations``) names
the screen by its path alone, ``{"path": "cart"}``, the kebab case of its name; a screen renamed is at another path, so a
link to its old path, or one that names no path, reaches no screen and is refused. Every screen is on the map before any link to a screen is read,
so a link names a screen that is already there."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from harness.annotations.name import Name
from harness.graph.named_lines import NamedLines
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten

from cdd_guidance.practices.ux.model.nodes import (
    ContentType,
    Control,
    Interaction,
    NavComponent,
    Region,
    Screen,
    ServesStories,
    StoryDemoControl,
    StoryStep,
    Transition,
    screen_reference,
)
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from harness.graph.graph import Node
from harness.guidance.practice_formats import Written

# The names a UX map's JSON file goes by.
_MAP_FILE_NAMES = ("ux-map.json", "ux.json")


def _is_slice_text(text: str) -> bool:
    """Whether text is a UX map kept as the knowledge graph's slice."""
    from cdd_guidance.practices.ux.model.graph_slice import is_graph_slice

    try:
        return is_graph_slice(json.loads(text))
    except json.JSONDecodeError:
        return False


def _named(record: dict[str, Any], node: Node) -> dict[str, Any]:
    """record after what every node of the map is written with: its type and its name."""
    return {"type": node.semantic_type(), "name": node.name, **record}



class JsonServesStories(ServesStories):
    """What a screen or a control serves as the JSON document writes it, under the model's names: the stories,
    scenarios, and steps (``story_keys``, ``scenario_keys``, ``step_keys``), each a name or a markdown link, and each
    state it keeps at a step (``step_states``), ``{"step": key, "state": {...}}``, the settings that place the screen
    for the step group ending on that step, so the state stays with the step it belongs to however the scenario's other
    steps change; ``"examples"`` gives an outline row's own state, by the row's node id."""

    def read_served(self, record: dict[str, Any]) -> None:
        for story in record.get("story_keys", []):
            self.show_story(story)
        for scenario in record.get("scenario_keys", []):
            self.show_scenario(scenario)
        states = {kept["step"]: kept for kept in record.get("step_states", [])}
        for step in record.get("step_keys", []):
            kept = states.get(step, {})
            self.show_step(step, kept.get("state"), kept.get("examples"))

    def served_record(self) -> dict[str, Any]:
        return {"story_keys": self.story_keys, "scenario_keys": self.scenario_keys, "step_keys": self.step_keys,
                "step_states": self.step_states}


class JsonControl(Control, JsonServesStories):
    """A control as the JSON document writes it: its fields, its states, and each interaction, its destination a
    reference to a screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> Control:
        """The control a record writes: a Story Demo control when the record's type names one."""
        demo = record.get("type") == StoryDemoControl._semantic_type_name
        control = (ux_map.story_demo_control_type if demo else cls)(record.get("name", f"Control {index}"), index)
        control.control_type, control.label = record.get("control_type", ""), record.get("label", "")
        control.bound_field, control.bound_property = record.get("bound_field", ""), record.get("bound_property", "")
        control.read_served(record)
        if demo:
            control.read_story_fields(record)
        control.read_states_and_interactions(record, ux_map)
        return control

    def read_states_and_interactions(self, record: dict[str, Any], ux_map: "JsonUxMap") -> None:
        """The states the record lists, and each interaction it writes, its destination the screen it names."""
        self.states = list(record.get("states", []))
        for index, written in enumerate(record.get("interactions", [])):
            interaction = Interaction(written.get("name", f"Interaction {index}"), index)
            interaction.trigger, interaction.effect = written.get("trigger", ""), written.get("effect", "")
            interaction.destination = ux_map.screen_referenced(written.get("destination"))
            self.append_interaction(interaction)

    def as_record(self) -> dict[str, Any]:
        return _named({
            "control_type": self.control_type,
            "label": self.label,
            "bound_field": self.bound_field,
            "bound_property": self.bound_property,
            "states": list(self.states),
            **self.served_record(),
            "interactions": [
                _named({"trigger": interaction.trigger, "effect": interaction.effect,
                             "destination": screen_reference(interaction.destination)}, interaction)
                for interaction in self.interactions
            ],
        }, self)


class JsonStoryDemoControl(StoryDemoControl, JsonControl):
    """A Story Demo control as the JSON document writes it: a control's record, with the steps it runs, the input it
    fills, and how it shows its items."""

    def read_story_fields(self, record: dict[str, Any]) -> None:
        """The steps the record says this control runs, the input it fills, and how it shows its items."""
        self.story_steps = StoryStep.from_values(record.get("story_steps"))
        self.set_input = record.get("set_input", "") or ""
        self.item_story_steps = StoryStep.from_values(record.get("item_story_steps"))
        self.item_value = record.get("item_value", "") or ""
        self.item_label = record.get("item_label", "") or ""

    def as_record(self) -> dict[str, Any]:
        return {
            **super().as_record(),
            "story_steps": [step.as_dict() for step in self.story_steps],
            "set_input": self.set_input,
            "item_story_steps": [step.as_dict() for step in self.item_story_steps],
            "item_value": self.item_value,
            "item_label": self.item_label,
        }


class JsonRegion(Region):
    """A region as the JSON document writes it: its name, its area, and each control's record."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonRegion":
        region = cls(record.get("name", f"Region {index}"), index)
        region.area = record.get("area", "")
        for control_index, control in enumerate(record.get("controls", [])):
            region.append_control(ux_map.control_type.from_record(control, control_index, ux_map))
        return region

    def as_record(self) -> dict[str, Any]:
        return _named({"area": self.area, "controls": [control.as_record() for control in self.controls]}, self)


class JsonScreen(Screen, JsonServesStories):
    """A screen as the JSON document writes it: its fields, what it shows, and each region's record."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonScreen":
        """The screen a record writes, before any link to another screen is read."""
        screen = cls(record.get("name", f"Screen {index}"), index)
        screen.slug, screen.layout = record.get("slug", ""), record.get("layout", "")
        screen.description = record.get("description", "")
        return screen

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name as the value of the screen's `"name"` line, the line the knowledge graph reads the screen at,
        and its new path on each line the graph's links to it say a record of the document refers to it on, such as a
        transition's from or an interaction's destination (``code_references_in``), every other line of the document as
        it was; a screen whose line does not write its name is not renamed (*OwnLinesNotWritten*)."""
        if not lines.renamed(json.dumps(self.name), json.dumps(name)):
            raise OwnLinesNotWritten(self, "rename")
        references = self.code_references_in("json")
        NamedLines(self.persisted_on.file_texts).renamed_on(references, Name(self.name).kebab, Name(name).kebab)

    def read_record(self, record: dict[str, Any], ux_map: "JsonUxMap") -> None:
        """The rest of the screen's record, once every screen is on the map: the screen it is the chrome of, what it
        shows, and its regions."""
        self.chrome_of = ux_map.screen_referenced(record.get("chrome_of"))
        self.inactive_tabs = list(record.get("inactive_tabs", []))
        self.read_served(record)
        self.domain_terms = list(record.get("domain_terms", []))
        self.domain_concepts = list(record.get("domain_concepts", []))
        self.image = record.get("image", "")
        self.prototype = record.get("prototype", "")
        self.view = record.get("view", "")
        self.state = dict(record.get("state") or {})
        for index, region in enumerate(record.get("regions", [])):
            self.append_region(ux_map.region_type.from_record(region, index, ux_map))

    def as_record(self) -> dict[str, Any]:
        return _named({
            "slug": self.slug,
            "layout": self.layout,
            "description": self.description,
            "chrome_of": screen_reference(self.chrome_of),
            "inactive_tabs": list(self.inactive_tabs),
            **self.served_record(),
            "domain_terms": list(self.domain_terms),
            "domain_concepts": list(self.domain_concepts),
            "image": self.image,
            "prototype": self.prototype,
            "view": self.view,
            "state": dict(self.state),
            "regions": [region.as_record() for region in self.regions],
        }, self)


class JsonTransition(Transition):
    """A transition as the JSON document writes it, each screen it joins a reference to that screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonTransition":
        transition = cls(record.get("name", f"Transition {index}"), index)
        transition.trigger, transition.nav_type = record.get("trigger", ""), record.get("nav_type", "action")
        return transition.joining(ux_map.screen_referenced(record.get("from_screen")), ux_map.screen_referenced(record.get("to_screen")))

    def as_record(self) -> dict[str, Any]:
        return _named({
            "from_screen": screen_reference(self.from_screen),
            "to_screen": screen_reference(self.to_screen),
            "trigger": self.trigger,
            "nav_type": self.nav_type,
        }, self)


class JsonContentType(ContentType):
    """A content type as the JSON document writes it: its name, its hierarchy, and its key actions."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int) -> "JsonContentType":
        content_type = cls(record.get("name", f"ContentType {index}"), index)
        content_type.hierarchy = record.get("hierarchy", "")
        content_type.key_actions = list(record.get("key_actions", []))
        return content_type

    def as_record(self) -> dict[str, Any]:
        return _named({"hierarchy": self.hierarchy, "key_actions": list(self.key_actions)}, self)


class JsonNavComponent(NavComponent):
    """A navigation component as the JSON document writes it, each destination a reference to that screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonNavComponent":
        nav = cls(record.get("name", f"Nav {index}"), index)
        nav.ux_type = record.get("ux_type", "")
        nav.destinations = [ux_map.screen_referenced(reference) for reference in record.get("destinations", [])]
        return nav

    def as_record(self) -> dict[str, Any]:
        return _named({"ux_type": self.ux_type, "destinations": [screen_reference(screen) for screen in self.destinations]}, self)


class JsonUxMap(UxMap):
    map_file_suffixes = (".json",)
    not_a_map_failures = (json.JSONDecodeError,)

    def reads_file(self, file: Path, text: str) -> bool:
        """A JSON file named as a UX map is, ``ux-map.json`` or ``ux.json``, that holds the nested map; a map kept as
        the knowledge graph's slice (``graph_slice.py``) is restored by the UX reading, and any other JSON file is
        something else."""
        return file.name in _MAP_FILE_NAMES and not _is_slice_text(text)
    screen_type = JsonScreen
    region_type = JsonRegion
    control_type = JsonControl
    story_demo_control_type = JsonStoryDemoControl
    transition_type = JsonTransition
    content_type_type = JsonContentType
    nav_component_type = JsonNavComponent

    def parse(self, text: str | dict, file: str = "") -> UxMap:
        """A new map of this format read from a JSON document: its own fields, then each screen, each transition,
        content type, and navigation component reading its own record."""
        return type(self).from_document(self._document_of(text))

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "JsonUxMap":
        """A new map of this format read from a decoded JSON document: its own fields, then each screen, each
        transition, content type, and navigation component reading its own record."""
        ux_map = cls.create(name=document.get("name", "UxMap"))
        ux_map._read_record(document)
        return ux_map

    def _document_of(self, content: str | dict[str, Any]) -> dict[str, Any]:
        """The JSON document content holds: decoded from text, or the document itself."""
        return json.loads(content) if isinstance(content, str) else content

    def _read_record(self, document: dict[str, Any]) -> None:
        with self.batch_schema_sync():
            self.scope = document.get("scope", "")
            self.position_settings = list(document.get("position_settings", []))
            self.theme = document.get("theme", "")
            self.prototype_screen = dict(document.get("prototype_screen") or {})
            self.production_views = dict(document.get("production_views") or {})
            self.story_references = document.get("story_references", [])
            self.object_references = document.get("object_references", [])
            context = document.get("context") or {}
            self.context.notes = list(context.get("notes", []))
            self.context.invariants = list(context.get("invariants", []))
            screens = document.get("screens", [])
            for index, record in enumerate(screens):
                self.append_screen(self.screen_type.from_record(record, index, self))
            for screen, record in zip(self.screens, screens):
                screen.read_record(record, self)
            for index, record in enumerate(document.get("transitions", [])):
                self.transitions.append(self.transition_type.from_record(record, index, self))
            for index, record in enumerate(document.get("content_types", [])):
                self.content_types.append(self.content_type_type.from_record(record, index))
            for index, record in enumerate(document.get("nav_components", [])):
                self.nav_components.append(self.nav_component_type.from_record(record, index, self))

    def screen_referenced(self, reference: Optional[dict[str, str]]) -> Optional[Screen]:
        """The screen a record's reference names by its path; none for a record that names none. A reference to a
        path no screen of the map is at, or one that names a screen by its name alone, is refused (*ScreenNotOnMap*)."""
        if not reference:
            return None
        if not reference.get("path"):
            raise ScreenNotOnMap(f"{reference.get('name', '')} (named without a path)")
        return self.screen_at(reference["path"])

    def render(self, canonical: UxMap, written: Written = Written()) -> str:
        """canonical in this format: copied into a map of this format, which writes itself. Written over a ux.json
        already there, the copy keeps from it what canonical's format leaves out (``UxMap.keep_left_out_by``), such as
        the theme and each screen's state a drawing does not show, so editing the map in a drawing and rendering it
        back loses none of them. What the file holds is the map the knowledge graph holds of it
        (``Written.model_written_over``)."""
        written_map = self.copy_of(canonical)
        if written.previous or written.held is not None:
            written_map.keep_left_out_by(canonical, written.model_written_over(self))
        return written_map.save()

    def save(self) -> str:
        """This map as ux.json's text."""
        return json.dumps(self.document(), indent=2) + "\n"

    def document(self) -> dict[str, Any]:
        """This map as the JSON document it reads back: each screen, transition, content type, and navigation
        component writes its own record."""
        return {
            "name": self.name,
            "scope": self.scope,
            "story_references": self.story_references.as_list(),
            "object_references": self.object_references.as_list(),
            "context": _named({"notes": list(self.context.notes), "invariants": list(self.context.invariants)}, self.context),
            "position_settings": list(self.position_settings),
            "theme": self.theme,
            "prototype_screen": dict(self.prototype_screen),
            "production_views": dict(self.production_views),
            "screens": [screen.as_record() for screen in self.screens],
            "transitions": [transition.as_record() for transition in self.transitions],
            "content_types": [content_type.as_record() for content_type in self.content_types],
            "nav_components": [nav.as_record() for nav in self.nav_components],
        }
