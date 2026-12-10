"""Concrete UX node types: Screen, Region, Control, and peers.

Every node is built on, or moved onto, its map's graph: the lists that hold a node's children record the graph edge
when a child is appended. Links from one screen to another hold the Screen itself, so renaming a screen keeps them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, List, Mapping, Optional

from harness.agent_tools import agent_tool, agent_toolset
from harness.annotations.name import Name
from harness.graph.location import Location
from harness.graph.model_node import ModelChildren
from harness.graph.node_lines import NodeLines
from harness.markdown.format import Format
from harness.graph.persistent_node import persisted
from harness.mcp.mcp_annotations import mcp
from harness.graph.graph import Graph, Node
from harness.whiteboard.whiteboard import ElementId

from cdd_guidance.practices.source_code import CODE_LANGUAGES
from cdd_guidance.practices.stories.model.story_tree import StoryTree

from .served import NavType, Served
from .story_link import StoryLink, StoryLinkWithoutTarget
from .ux_node import UxNode

# The edges a record of the map refers to a screen by without holding it, as the UX reading relates them: a
# transition's from and to, an interaction's destination, a navigation component's destinations, a tab's chrome.
SCREEN_REFERENCE_KINDS = ("from", "to", "destination", "destinations", "chromeOf")


@dataclass(frozen=True)
class StoryStep:
    """A story step a control runs in the mockup: its kind (given, when, then), the step text Stories wrote, and the step
    itself (``step``), a markdown link whose text is the step's key and whose target names the step as a screen's step
    link does: the step's path, its scenario's path and its place there, ``#shop/browse-books/list-books/step-2``. The
    graph follows ``step`` to the Stories step at that path. The Story Demo runs the step by that path (*run_target*),
    never by its kind and words."""

    kind: str = ""
    label: str = ""
    step: str = ""

    @classmethod
    def from_value(cls, step: "StoryStep | Mapping[str, Any]") -> "StoryStep":
        """A step from a file's ``{kind, label, step}`` object, or the step itself."""
        if isinstance(step, StoryStep):
            return step
        return cls(str(step.get("kind", "") or ""), str(step.get("label", "") or ""), str(step.get("step", "") or ""))

    @classmethod
    def from_values(cls, steps: Iterable["StoryStep | Mapping[str, Any]"] | None) -> List["StoryStep"]:
        """Each step a file lists, in its order; none for a file that lists none."""
        return [cls.from_value(step) for step in steps or ()]

    @property
    def run_target(self) -> str:
        """The step as the Story Demo names it: its path, its scenario's path and its place there,
        ``sell-books/take-orders/gift-order/gift-an-order/step-2``; empty for none."""
        return StoryLink.from_shown("Step", self.step).path if self.step else ""

    def as_dict(self) -> dict:
        """The step as a UX file writes it; ``step`` only when it names one."""
        return {"kind": self.kind, "label": self.label, **({"step": self.step} if self.step else {})}

    def as_run(self) -> dict:
        """The step as the Story Demo runner reads it from the mockup: its kind, words, and run target."""
        return {"kind": self.kind, "label": self.label, "step": self.run_target}


class Interaction(UxNode):
    """What a control does when it is triggered: the trigger, its effect, and the screen it goes to. Each is set on
    the interaction once it is made."""

    _semantic_type_name = "Interaction"
    graph_facts = ("trigger", "effect")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self._trigger = ""
        self.effect = ""
        self.destination: Optional["Screen"] = None

    @property
    def trigger(self) -> str:
        """What sets it off, such as a click; its name while it names none."""
        return self._trigger or self.name

    @trigger.setter
    def trigger(self, trigger: str) -> None:
        self._trigger = trigger

    @property
    def destination_name(self) -> str:
        """The name of the screen it goes to; blank while it goes to none."""
        return self.destination.name if self.destination is not None else ""


class ServesStories(UxNode):
    """A node of the map that serves stories: a screen, or a control on it.

    It serves stories, scenarios, and steps through one StoryLink each: the Stories node once it is on the node's
    graph, else what the formats store, the key and the link target the association was written with. ``shows``,
    ``shows_scenarios``, and ``shows_steps`` are the nodes the graph records as its edges of those names, and each of
    those nodes records ``shownOn`` this node.
    """

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self._story_links: List[StoryLink] = []
        # Each link it was asked to serve that no format can write, why, as a warning: left out rather than stopping
        # the copy, a render, or a save.
        self.unwritten_links: List[str] = []
        # What it serves, in the notation every text format lists it in.
        self.served = Served(self)

    def show_story(self, story: Node | str) -> None:
        """A story this node serves: the Story, or the link a format writes to it, ``[Story](#epic/story)``."""
        self.show("Story", story)

    def show_scenario(self, scenario: Node | str) -> None:
        """A scenario this node serves: the Scenario, or the link a format writes to it, ``[Story › Scenario](#epic/story/scenario)``."""
        self.show("Scenario", scenario)

    def show_step(self, step: Node | str, state: Optional[Mapping[str, Any]] = None,
                  example_states: Optional[Mapping[str, Mapping[str, Any]]] = None) -> None:
        """A step this node serves: the Step, or the link a format writes to it, ``[Story › Scenario › Step]`` to
        the step's path, its scenario's with its place there, ``(#epic/story/scenario/step-2)``, with the state the node is in for
        the step group that ends on it, when it keeps one, and the state of each example row of an outline that keeps
        its own, by the row's node id."""
        self.show("Step", step, state, example_states)

    @property
    def step_states(self) -> List[dict]:
        """Each step this node keeps a state at, as the formats write it: ``{"step": key, "state": {...}}``, with
        ``"examples"`` when a row keeps its own."""
        return [link.state_record() for link in self.links_of("Step") if link.keeps_state]

    @property
    def shows(self) -> List[Node]:
        """The stories on this node's graph that it serves."""
        return self._shown_nodes("Story")

    @property
    def shows_scenarios(self) -> List[Node]:
        return self._shown_nodes("Scenario")

    @property
    def shows_steps(self) -> List[Node]:
        return self._shown_nodes("Step")

    @property
    def story_keys(self) -> List[str]:
        """The stories this node serves, as the formats write them: each a markdown link to the story's path,
        ``[Browse Books](#shop/browse-books)``."""
        return self._keys("Story")

    @property
    def scenario_keys(self) -> List[str]:
        return self._keys("Scenario")

    @property
    def step_keys(self) -> List[str]:
        return self._keys("Step")

    def show_what(self, other: "ServesStories") -> None:
        """Serve the stories, scenarios, and steps other serves: each Stories node other finds on its own graph, else
        the key and the link target other holds for it. A link no format can write, such as one to a step that carries
        no identity and whose scenario no file's heading holds, is left out and named in ``unwritten_links``, so it
        never stops the copy."""
        for link in other._story_links:
            resolved = link.resolved_in(StoryTree.of_graph(other.graph)) if other.practice is not None else None
            try:
                shown = resolved if resolved is not None else link.written
            except StoryLinkWithoutTarget as unwritten:
                self.unwritten_links.append(f"Left out the {link.kind.lower()} link {link.key!r} of {other.name}: {unwritten}")
                continue
            self.show(link.kind, shown, link.state, link.example_states)

    def show(self, kind: str, shown: Node | str, state: Optional[Mapping[str, Any]] = None,
             example_states: Optional[Mapping[str, Mapping[str, Any]]] = None) -> None:
        link = StoryLink.from_shown(kind, shown)
        if not link.key or any(held.key == link.key and held.path == link.path for held in self.links_of(kind)):
            return
        link.state = dict(state) if state is not None else None
        link.example_states = {row: dict(kept) for row, kept in (example_states or {}).items()}
        self._story_links.append(link)
        self._sync_schema_edges()

    @property
    def story_links(self) -> List[StoryLink]:
        """The stories this node serves, in the order it serves them: each link holds its Story once the node's
        graph has it, else only the name the formats write."""
        return self._links("Story")

    def _shown_nodes(self, kind: str) -> List[Node]:
        """The Stories nodes this node's links of kind name on its graph."""
        return [link.node for link in self._links(kind) if link.node is not None]

    def _links(self, kind: str) -> List[StoryLink]:
        """This node's links of kind, each holding the node it names on the node's graph. While no practice holds
        the node, each holds the node it already held, as a copy keeps the nodes its source found."""
        links = self.links_of(kind)
        if self.practice is not None:
            story_tree = StoryTree.of_graph(self.graph)
            for link in links:
                link.resolved_in(story_tree)
        return links

    def links_of(self, kind: str) -> List[StoryLink]:
        """The stories, scenarios, or steps (kind) this node serves, in the order it serves them, as it holds them."""
        return [link for link in self._story_links if link.kind == kind]

    def _keys(self, kind: str) -> List[str]:
        return [link.written for link in self.links_of(kind)]


@agent_toolset
class Control(ServesStories):
    """A control on a region: its type, the label it shows, the field it shows the value of (*bound_field*, the
    expose() path the Story Demo reads), the domain property that value is (*bound_property*, a link to its class's
    heading whose term is the property's name), and the stories, scenarios, and steps it serves. Each is set on the control once it is made."""

    _semantic_type_name = "Control"
    graph_facts = ("control_type", "label", "bound_field", "bound_property", "states", "story_keys", "scenario_keys", "step_keys", "step_states")
    editable_fields = ("control_type", "label", "bound_field", "bound_property")

    @classmethod
    def loads_type(cls, node_type: str) -> bool:
        """A control's tools name a plain control and a Story Demo control alike."""
        return node_type in ("Control", "StoryDemoControl")

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its controls as, such as the JSON document's."""
        return adapter.control_type

    @mcp
    @agent_tool
    @persisted
    def edit_field(self, field: str, text: str) -> Control:
        """Write text as the control's field, one of control_type, label, bound_field and bound_property, in its record,
        and answer the control (``UxNode.field_edited``)."""
        return self.field_edited(field, text)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Control) -> Control:
        """Move this control to just before other, a control of the same region, in its record, and answer it
        (``moved_before``)."""
        return self.moved_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Control:
        """Take this control, with its interactions, out of its region and off the knowledge graph, and answer it."""
        return self.removed()

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.control_type = ""
        self._label = ""
        self.bound_field = ""
        self.bound_property = ""
        self.states: List[str] = []
        self.interactions = ModelChildren(self, "interactions")

    @property
    def label(self) -> str:
        """What the control shows; its name while it names no label."""
        return self._label or self.name

    @label.setter
    def label(self, label: str) -> None:
        self._label = label

    def append_interaction(self, interaction: Interaction) -> None:
        self.interactions.append(interaction)
        self._renumber(self.interactions)


class StoryDemoControl(Control):
    """A control that runs story steps in the Story Demo's Play and Interactive modes.

    Interactive extras (domain-agnostic, not catalog or cart specific):
    - set_input: the scenario input this control's value fills (a list pick or the control itself)
    - item_story_steps: the When each item of a bound list runs (its labels fill {name} / {product})
    - item_value / item_label: which item field is the picked value, and the template each item shows
    """

    _semantic_type_name = "StoryDemoControl"
    graph_facts = (*Control.graph_facts, "story_step_links", "set_input", "item_value", "item_label")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.story_steps: List[StoryStep] = []
        self.set_input = ""
        self.item_story_steps: List[StoryStep] = []
        self.item_value = ""
        self.item_label = ""

    @property
    def story_step_links(self) -> List[str]:
        """Each story step this control runs, as its file writes it (``StoryStep.step``), for the graph to follow."""
        return [step.step for step in self.story_steps if step.step]

    def take_story_fields(self, source: "StoryDemoControl") -> None:
        """Run the steps source runs, fill the input it fills, and show its items the way it does."""
        self.story_steps = list(source.story_steps)
        self.set_input = source.set_input
        self.item_story_steps = list(source.item_story_steps)
        self.item_value = source.item_value
        self.item_label = source.item_label


@agent_toolset
class Region(UxNode):
    """A named area of a screen, which the layout area it fills (*area*) places, holding the controls shown there."""

    _semantic_type_name = "Region"
    graph_facts = ("area",)
    editable_fields = ("area",)

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its regions as, such as the JSON document's."""
        return adapter.region_type

    @mcp
    @agent_tool
    @persisted
    def edit_field(self, field: str, text: str) -> Region:
        """Write text as the region's area in its record, and answer the region (``UxNode.field_edited``)."""
        return self.field_edited(field, text)

    @mcp
    @agent_tool
    @persisted
    def new_control(self, name: str, control_type: str = "") -> Region:
        """Add a control called name, of control_type when one is given, after this region's controls, in its record,
        and answer the region (``part_put_in``)."""
        return self.part_put_in("Control", name, control_type=control_type)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Region) -> Region:
        """Move this region to just before other, a region of the same screen, in its record, and answer it
        (``moved_before``)."""
        return self.moved_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Region:
        """Take this region, with its controls, out of its screen and off the knowledge graph, and answer it."""
        return self.removed()

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.area = ""
        self.controls = ModelChildren(self, "controls")

    def append_control(self, control: Control) -> None:
        self.controls.append(control)
        self._renumber(self.controls)


@agent_toolset
class Screen(ServesStories):
    """One screen of the map, with the stories, scenarios, and steps it serves."""

    _semantic_type_name = "Screen"
    graph_facts = ("slug", "layout", "description", "story_keys", "scenario_keys", "step_keys", "step_states", "state",
                   "domain_terms", "image", "prototype", "view")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        """A screen called name; its slug, layout, description, and the screen it is the chrome of are set on it once
        it is made."""
        super().__init__(name, sequential_order, graph)
        self._slug = ""
        self.layout = ""
        self.description = ""
        self.chrome_of: Optional["Screen"] = None
        self.inactive_tabs: List[str] = []
        self.domain_terms: List[str] = []
        self.domain_concepts: List[str] = []
        self.image = ""
        self.prototype = ""
        # The production view the screen mounts on the story canvas, by the name the map's production views export it
        # under; empty for a screen drawn from the prototype screen.
        self.view = ""
        # Where the screen opens for its story when a scenario's step keeps no state of its own: the settings that place
        # it, such as its page. A step's own state sits on the step's link (``step_states``).
        self.state: dict = {}
        self.regions = ModelChildren(self, "regions")

    # The component a screen's view declares is called by the screen's name in Pascal case, then View.
    view_component = "{name}View"
    editable_fields = ("slug", "layout", "image", "prototype", "view")
    rendered_edits = ("edit_description", *UxNode.rendered_edits)

    @mcp
    @agent_tool
    @persisted
    def edit_description(self, description: str) -> Screen:
        """Write description as what the screen is for in its record, and answer the screen."""
        return self.rendered("edit_description", description=description)

    @mcp
    @agent_tool
    @persisted
    def edit_field(self, field: str, text: str) -> Screen:
        """Write text as the screen's field, one of slug, layout, image, prototype and view, in its record, and answer
        the screen (``UxNode.field_edited``)."""
        return self.field_edited(field, text)

    @mcp
    @agent_tool
    @persisted
    def new_region(self, name: str, area: str = "") -> Screen:
        """Add a region called name, filling area when one is given, after this screen's regions, in its record, and
        answer the screen (``part_put_in``)."""
        return self.part_put_in("Region", name, area=area)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Screen) -> Screen:
        """Move this screen to just before other, a screen of the same map, in its record, and answer it
        (``moved_before``)."""
        return self.moved_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Screen:
        """Take this screen, with its regions and controls, out of the map and off the knowledge graph, and answer it;
        refused while a transition, an interaction, a navigation component or a tab refers to it."""
        return self.removed()

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its screens as, such as the JSON document's."""
        return adapter.screen_type

    def cell_id_of(self, path: str, name: str) -> str:
        """The id a render of the UX map's drawing gives the screen at path on the detailed page: `screen/` and its
        path, so a person's layout stays with the screen when screens are added, and a rename finds it."""
        return f"screen/{path}"

    def redrawn_cell_ids_of(self, path: str, name: str) -> tuple[str, ...]:
        """The screen's card on the drawing's site map, `flow/` and its path."""
        return (f"flow/{path}",)

    def board_keys_renamed(self, change: Any) -> tuple[dict[str, str], set[str]]:
        """The keys of the screen and of everything under it on a board, and besides them the key of each transition the
        graph joins it by, which a board hashes from the names of the screens it joins and its trigger."""
        keys, own = super().board_keys_renamed(change)
        node = self._graph_node
        for transition, joined in self._transitions_joining:
            trigger = transition.get_fact("trigger", "") or transition.name
            named = lambda name: [name if screen is node else screen.name for screen in joined]
            keys[ElementId.key_of(*named(change.node_name), trigger)] = ElementId.key_of(*named(self.name), trigger)
        return keys, own

    def joined_cell_ids_renamed(self, change: Any) -> list[tuple[str, str]]:
        """The ids of the arrows a drawing draws each transition the graph joins the screen by with, on each page, from
        the paths of the screens it joins (``transition_cell_ids``), before change, a rename, and after it."""
        node = self._graph_node
        renamed = []
        for _transition, joined in self._transitions_joining:
            if len(joined) != 2:
                continue
            paths = lambda path: [path if screen is node else screen.path for screen in joined]
            renamed.extend(zip(transition_cell_ids(*paths(change.node_path)), transition_cell_ids(*paths(node.path))))
        return renamed

    @property
    def _transitions_joining(self) -> list[tuple[Node, list[Node]]]:
        """Each transition of the screen's map the graph joins the screen by, with the screens it goes from and to."""
        node = self._graph_node
        edges = self.persisted_on.edges
        map_node = edges.direct_parent(node)
        transitions = [child for child in (edges.direct_children(map_node) if map_node is not None else []) if child.type == "Transition"]
        joining = [(transition, [edge.child for kind in ("from", "to") for edge in edges.from_parent(kind, transition)]) for transition in transitions]
        return [(transition, joined) for transition, joined in joining if node in joined]

    @property
    def drawn_path(self) -> str:
        """The screen's path as the knowledge graph holds it, under its map's, which its drawing's ids are made from."""
        return f"{self.parent.read_path}/{self.read_path}" if self.parent is not None else self.read_path

    def lines_written_in(self, format: str, change: Any) -> bool:
        """Write change in format: a rename in a code format renders each view the screen is made of through format's
        adapter with its component called by the new name (``_view_renamed``); any other edit as every UX node writes
        it."""
        if Format(format).is_code and change.operation == "rename":
            return self._view_renamed(format, change)
        return super().lines_written_in(format, change)

    def _view_renamed(self, format: str, change: Any) -> bool:
        """Render each view of format the screen is made of (``code_files_in``) through format's adapter, before and
        after its component is called by the screen's new name, and write only the lines that changed over the file
        (*NodeLines* ``rendered_over``); then every line other code names the screen's view on (``references_renamed``).
        A screen made of no view has nothing to write, and passes."""
        old, new = self.code_name_of(change.node_name), self.code_name_of(self.name)
        adapter = self._practice.formats.adapter_class(format)()
        texts = self.persisted_on.file_texts
        for file in self.code_files_in(format):
            lines = NodeLines(self._graph_node, texts, Location(file.relative_to(self._source_root).as_posix(), 1, max(1, len(texts.of(file)))))
            view = adapter.parse("\n".join(lines.text))
            renamed = view.component_renamed(self.view_component.format(name=old), self.view_component.format(name=new))
            if not lines.rendered_over(adapter.render(view).splitlines(), adapter.render(renamed).splitlines()):
                return False
        self.references_renamed(format, old, new)
        return True

    def code_name_of(self, name: str) -> str:
        """The screen's name as its view spells it: in Pascal case, Story Map as StoryMap."""
        return Name(name).title_pascal

    def code_files_in(self, format: str) -> list[Path]:
        """The files of format the pattern overlays the graph applies say make up the screen, such as its view under
        LERN; none with no overlay, since UX writes no code of its own, so a rename has nothing to write there."""
        suffixes = next((language.suffixes for language in CODE_LANGUAGES if language.name == format), ())
        overlays = self.persisted_on.applied_patterns.graph_overlays
        files = {file for overlay in overlays for file in overlay.code_files_of(self._graph_node) if Path(file).suffix in suffixes}
        return sorted(self._source_root / file for file in files)

    @property
    def slug(self) -> str:
        """The screen's name as a file or a link spells it; from its name while it is given none, as for the screen a
        toolset makes without its constructor to list its tools, whose name is its class's."""
        return self.__dict__.get("_slug") or Name(self.name).title_slug

    @slug.setter
    def slug(self, slug: str) -> None:
        self._slug = slug

    @property
    def chrome_of_name(self) -> str:
        """The name of the screen it is the chrome of; blank while it is the chrome of none."""
        return self.chrome_of.name if self.chrome_of is not None else ""

    def append_region(self, region: Region) -> None:
        self.regions.append(region)
        self._renumber(self.regions)

    def apply_layout(self, layout_id: str) -> None:
        """Set the layout id (free text - e.g. one of specifications/generic/*).

        Look at the matching `specifications/generic/<layout_id>.md` (or a
        branded sibling folder under `specifications/`, e.g. `abd-works/`)
        for that layout's areas and append real `Region`s yourself; this does
        not seed placeholder regions.
        """
        self.layout = (layout_id or "").strip()

    def attach_domain_term(self, term: str) -> None:
        if term and term not in self.domain_terms:
            self.domain_terms.append(term)


def screen_reference(screen: Optional[Node]) -> Optional[dict[str, str]]:
    """How a record names a screen it links to, the Screen or its node on the graph: by its path on the map, the kebab
    case of its name, the one way a link reaches a screen; none for no screen."""
    if screen is None:
        return None
    return {"path": screen.local_name}


def transition_cell_ids(from_path: str, to_path: str) -> tuple[str, str]:
    """The ids a drawing gives the arrow from the screen at from_path to the screen at to_path, on the detailed page
    and on the site map: from the two screens' paths, so a person's route for the arrow stays with it as screens are
    added, and a rename of either screen gives it its new id."""
    return f"transition/{from_path}/to/{to_path}", f"site-transition/{from_path}/to/{to_path}"


def screen_reference_written(path: str) -> str:
    """The line a JSON document writes a record's reference to the screen at path on (``screen_reference``), indented
    as the document places it."""
    return f'"path": {json.dumps(path)}'


class UxComponent(UxNode):
    """A structural peer of the screens on the map: a transition, a content type, or a nav component."""

    _semantic_type_name = "UxComponent"


class Transition(UxComponent):
    _semantic_type_name = "Transition"
    graph_facts = ("trigger", "nav_type")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        """A transition called name; the screens it joins, its trigger, and its kind of navigation are set on it once
        it is made (``joining``)."""
        super().__init__(name, sequential_order, graph)
        self.from_screen: Optional[Screen] = None
        self.to_screen: Optional[Screen] = None
        self._trigger = ""
        self._nav_type = NavType.ACTION

    def joining(self, from_screen: Optional[Screen], to_screen: Optional[Screen]) -> "Transition":
        """This transition going from from_screen to to_screen; answers itself."""
        self.from_screen = from_screen
        self.to_screen = to_screen
        return self

    @property
    def from_name(self) -> str:
        """The name of the screen it leaves; blank while it leaves none."""
        return self.from_screen.name if self.from_screen is not None else ""

    @property
    def to_name(self) -> str:
        """The name of the screen it goes to; blank while it goes to none."""
        return self.to_screen.name if self.to_screen is not None else ""

    @property
    def drawn_ids(self) -> dict[str, str]:
        """The ids a drawing gives its arrow, on the detailed page (`id`) and on the site map (`flowId`), from the paths
        of the screens it joins (``transition_cell_ids``); none while it joins fewer than two."""
        if self.from_screen is None or self.to_screen is None:
            return {}
        detailed, site = transition_cell_ids(self.from_screen.drawn_path, self.to_screen.drawn_path)
        return {"id": detailed, "flowId": site}

    @property
    def nav_type(self) -> NavType:
        """The kind of navigation it is, saved as the string it is written as."""
        return self._nav_type

    @nav_type.setter
    def nav_type(self, nav_type: str) -> None:
        self._nav_type = NavType(nav_type)

    @property
    def trigger(self) -> str:
        """What sets it off; its name while it names none."""
        return self._trigger or self.name

    @trigger.setter
    def trigger(self, trigger: str) -> None:
        self._trigger = trigger


class ContentType(UxComponent):
    _semantic_type_name = "ContentType"
    graph_facts = ("hierarchy", "key_actions")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.hierarchy = ""
        self.key_actions: List[str] = []


class NavComponent(UxComponent):
    _semantic_type_name = "NavComponent"
    graph_facts = ("ux_type",)

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.ux_type = ""
        self.destinations: List[Screen] = []


class UxContext(UxNode):
    """Optional notes - invariants / thinking not on screens."""

    _semantic_type_name = "UxContext"
    graph_facts = ("notes", "invariants")

    def __init__(self, name: str = "context", sequential_order: int = 0, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.notes: List[str] = []
        self.invariants: List[str] = []
