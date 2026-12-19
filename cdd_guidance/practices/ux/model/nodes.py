"""Concrete UX node types: Screen, Region, Control, and peers.

Every node is built on, or moved onto, its map's graph: the lists that hold a node's children record the graph edge
when a child is appended. Links from one screen to another hold the Screen itself, so renaming a screen keeps them.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional

from harness.agent_tools import agent_tool, agent_toolset
from harness.annotations.name import Name
from harness.graph.edit_write import EditWrite
from harness.graph.field_text import FieldNotEditable
from harness.graph.location import Location
from harness.graph.model_node import ModelChildren
from harness.graph.node_lines import NodeLines
from harness.graph.node_links import LinkText, links_relinked
from harness.markdown.format import Format
from harness.graph.node_add import NodeAdd
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten, PersistentNode, persisted
from harness.mcp.mcp_annotations import mcp
from harness.graph.graph import Graph, Node
from harness.installation.data_class import language_adapter

from cdd_guidance.practices.source_code import CODE_LANGUAGES
from cdd_guidance.practices.stories.model.story_tree import StoryTree

from .served import NavType, Served
from .shown_links import SERVED_LINKS, SHOWN_LINK_DETAILS, SHOWN_RELATIONS
from .story_link import SERVED_KINDS, SHOWS_STEPS, StepPair, StepPlaceOutOfRange, StepServedAlone, StoryLink, StoryLinkWithoutTarget
from .ux_node import UxNode

# The edges a record of the map refers to a screen by without holding it, as the UX reading relates them: a
# transition's from and to, an interaction's destination, a navigation component's destinations, a tab's chrome.
SCREEN_REFERENCE_KINDS = ("from_screen", "to_screen", "destination", "destinations", "chrome_of")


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


@language_adapter(language="typescript")
@agent_toolset
class Interaction(UxNode):
    """One When→Then pair of a scenario carried out on a screen: the When, with its And and But, is what sets it off
    (its trigger), and the Thens that answer that When, with theirs, are what it shows (its effect). It belongs to the
    control that sets it off, or to its screen when no control does. It keeps the screen it goes to, and where the screen
    is while its pair runs (*state*, with each outline row's own in *example_states*). A scenario's steps reach the UX
    only through the pairs its interactions carry out: a step is never linked to a screen or a control on its own."""

    _semantic_type_name = "Interaction"
    graph_facts = ("trigger", "effect", "pair", "state", "example_states")
    editable_fields = {"trigger": str, "effect": str, "state": dict, "example_states": dict}
    movable_under = ("Control", "StoryDemoControl", "Screen")
    ordered_under = ("Screen", "Control")
    tool_details = {
        "edit_field": "The state is where the screen is while its pair runs, such as {\"page\": \"plans\"}, and example_states each outline "
                      "example's own state, by the example's node id. Its pair is set on the screen or control that carries it out "
                      "(``screen.set_interaction_pair``, ``control.set_interaction_pair``).",
        "link": "The destination is the one screen of the map it goes to, so relink it to another; linking a second is refused.",
        "remove": "Its links to its When→Then pair go with it.",
    }
    fact_tools = {"pair": "control.set_interaction_pair", "when": "control.set_interaction_pair", "thens": "control.set_interaction_pair"}
    facts_not_edited = {"step_pair_broken": "a read works it out from the pair and the story's steps"}
    # The trigger of an interaction a bound list's items each set off, the When an item runs with its words filled in.
    EACH_ITEM = "each item"

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self._trigger = ""
        self.effect = ""
        self.destination: Optional["Screen"] = None
        # The When and the Thens that answer it, linked together; none while it carries out no pair.
        self.step_pair: Optional[StepPair] = None
        # Where the screen is while the pair runs, the settings that place it, such as its page or an open sheet; none
        # while it keeps none, so the screen shows the state it was in before.
        self.state: Optional[dict] = None
        # Each outline row's own state, where it differs from the pair's, by the row's node id.
        self.example_states: dict = {}

    @property
    def run_steps(self) -> List["StoryStep"]:
        """The pair as the Story Demo runs it: its When, then each Then, each with its kind, words and link."""
        if self.step_pair is None:
            return []
        return [StoryStep("when", self.step_pair.when.step_words, self.step_pair.when.written),
                *(StoryStep("then", then.step_words, then.written) for then in self.step_pair.thens)]

    def pair_with(self, when: Node | str, thens: Iterable[Node | str]) -> None:
        """Carry out the When step and the Then steps that answer it, each the Stories node or the link a format writes
        to it, ``[Story › Scenario › Step](#epic/story/scenario/step-2)``; half a pair is refused (*HalfStepPair*)."""
        self.step_pair = StepPair.of(when, thens)

    @property
    def pair(self) -> dict:
        """The pair as the formats write it, ``{"when": link, "thens": [link, ...]}``; empty while it carries out none."""
        return self.step_pair.as_record() if self.step_pair is not None else {}

    @pair.setter
    def pair(self, written: Mapping[str, Any]) -> None:
        self.step_pair = StepPair.from_record(written) if written else None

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

    def fact_edited(self, change: Any) -> str:
        """The interactions of the screen or control that carries it out, which is what every edit of one changes, so a
        drawing or a board, which draws no interaction, passes it."""
        return "interactions"

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its interactions as, such as the JSON document's."""
        return adapter.interaction_type


class InteractionNotFound(ValueError):
    """An edit names an interaction the screen or control does not carry out."""

    def __init__(self, holder: "ServesStories", interaction: str) -> None:
        node = holder._graph_node
        held = node.practice.reading.in_graph.edge_index.direct_children(node)
        names = ", ".join(each.name for each in held if each.type == "Interaction") or "none"
        super().__init__(f"{holder.name!r} has no interaction {interaction!r}; its interactions are {names}")


class LinkNotShown(ValueError):
    """A move names a link the screen does not show."""

    def __init__(self, holder: "ServesStories", written: str) -> None:
        shown = [link for relation in SHOWN_RELATIONS for link in holder.link_fields[relation].held_by(holder)]
        super().__init__(f"{holder.name!r} does not show {written!r}; it shows {', '.join(shown) or 'nothing'}")


# The tools that change the old fields of steps a screen or control still serves alone, each an edit of its one
# ``steps_served_alone`` fact.
STEPS_ALONE_EDITS = ("remove_steps_served_alone", "remove_step_served_alone", "relink_step_served_alone")


class LinkReachesNothing(ValueError):
    """A step link of an old field pointed at a path no step of the story map is at."""

    def __init__(self, holder: "ServesStories", written: str, kind: str) -> None:
        super().__init__(f"{written!r} names no {kind.lower()} on the story map, so {holder.name!r} cannot show it: point it at "
                         f"the path of the {kind.lower()} as the story map holds it, such as one a rename or a move gave it.")


class StepNotMoved(ValueError):
    """A move names a step the screen or control shows: only a story or a scenario is moved to another screen."""

    def __init__(self, holder: "ServesStories", written: str) -> None:
        super().__init__(f"{holder.name!r} shows the step {written!r}, and only a story or a scenario is moved: take the step off with "
                         f"screen.unlink and show it on the other screen with screen.link, each by {SHOWS_STEPS}")


class StepNotServedAlone(ValueError):
    """A take-out or a relink names a step link that no old field of the screen or control holds."""

    def __init__(self, holder: "ServesStories", step: str, held: List[str]) -> None:
        super().__init__(f"{holder.name!r} serves no step {step!r} on its own; the step links it still holds alone: "
                         f"{', '.join(held) or 'none'}")


class StepsNotServedAlone(ValueError):
    """A take-out names an old field of steps served alone that the screen or control does not hold."""

    def __init__(self, holder: "ServesStories", field: str) -> None:
        held = ", ".join(holder._graph_node.get_fact("steps_served_alone") or {}) or "none"
        super().__init__(f"{holder.name!r} holds no {field!r} of steps served alone; the fields it holds: {held}")


class InteractionNameShared(ValueError):
    """An edit names an interaction by a name two or more interactions of the screen or control share, each set off by
    its own When, so the name says nothing about which: the edit names it by its When's path instead."""

    def __init__(self, holder: "ServesStories", interaction: str, shared: List[Node]) -> None:
        whens = ", ".join(when_path_of(each.get_fact("pair")) or "no When" for each in shared)
        super().__init__(f"{holder.name!r} has {len(shared)} interactions called {interaction!r}, set off by the Whens {whens}; "
                         "name the one to edit by its When's path, or a markdown link to its When")


class InteractionNameTaken(ValueError):
    """A new interaction is given the name another interaction of the screen or control already has, so one name would
    stand for two interactions on the graph and in every format."""

    def __init__(self, holder: "ServesStories", name: str, held: Node) -> None:
        when = when_path_of(held.get_fact("pair")) or "no When"
        super().__init__(f"{holder.name!r} already has an interaction called {name!r}, set off by the When {when}; "
                         "name the new one apart from it, such as after its scenario")


def when_path_of(written: Optional[Mapping[str, Any]]) -> str:
    """The path of the When a written When→Then pair (``{"when": link, "thens": [...]}``) is set off by, which names
    the interaction carrying it out among its holder's; empty for a pair that names no When."""
    when = (written or {}).get("when") or ""
    try:
        return StoryLink.from_shown("Step", when).path if when else ""
    except StoryLinkWithoutTarget:
        return ""


def _step_links_in(value: Any) -> List[str]:
    """The step links an old field holds: each text of a list, or each key of a mapping."""
    if isinstance(value, dict):
        return [key for key in value if isinstance(key, str)]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def _step_taken_out(value: Any, path: str) -> Any:
    """value, an old field, without its links to path."""
    if isinstance(value, dict):
        return {key: kept for key, kept in value.items() if not (isinstance(key, str) and LinkText(key).path == path)}
    if isinstance(value, list):
        return [item for item in value if not (isinstance(item, str) and LinkText(item).path == path)]
    return value


def _step_relinked(value: Any, path: str, to: str) -> Any:
    """value, an old field, with to in the place of its link to path: a list once for each path, a mapping keeping what
    it held for the link under to."""
    if isinstance(value, dict):
        relinked: Dict[Any, Any] = {}
        for key, kept in value.items():
            relinked.setdefault(to if isinstance(key, str) and LinkText(key).path in (path, LinkText(to).path) else key, kept)
        return relinked
    if isinstance(value, list):
        strings = [item for item in value if isinstance(item, str)]
        return links_relinked(strings, path, to) + [item for item in value if not isinstance(item, str)]
    return value


# The tools that add, pair or take out a screen's or a control's interaction.
INTERACTION_EDITS = ("new_interaction", "set_interaction_pair", "remove_interaction", "set_interaction_example_states")


class ServesStories(UxNode):
    """A node of the map that serves stories: a screen, or a control on it.

    It serves stories and scenarios through one StoryLink each: the Stories node once it is on the node's graph, else
    what the formats store, the key and the link target the association was written with. ``shows`` and
    ``shows_scenarios`` are those links as every format writes them, and the graph records an edge of each name to the
    node each link names, which records ``shownOn`` this node. It serves no step on its own: a scenario's steps reach a screen through the When→Then pairs
    its interactions carry out (*Interaction*); a map kept as the knowledge graph's slice says besides which steps of those
    pairs it shows itself (*ShownSteps*).
    """

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self._story_links: List[StoryLink] = []
        # Each link it was asked to serve that no format can write, why, as a warning: left out rather than stopping
        # the copy, a render, or a save.
        self.unwritten_links: List[str] = []
        # What it serves, in the notation every text format lists it in.
        self.served = Served(self)
        # Each field of an old record that still links steps on their own (``step_keys``), as the record wrote it: read
        # rather than refused, so the rest of the map reads, kept for ``steps-reach-a-screen-through-pairs`` to report and
        # written back as it was until its steps are paired.
        self.steps_served_alone: Dict[str, Any] = {}
        # Each story or scenario link a file wrote that names no path, a bare key, a link to a file or a path carrying a
        # second anchor, by its kind, as written: read rather than refused, so the rest of the map reads, reported by
        # ``shown-links-name-a-node`` and written back as it was until a tool relinks it or takes it out.
        self.links_without_path: Dict[str, List[str]] = {}

    def fact_edited(self, change: Any) -> str:
        """The one fact change edits: its interactions, for each tool that adds, pairs or takes out one; the stories it
        shows, for a move of what it serves, which each format that leaves out its stories leaves out whole; else as
        every node's."""
        if change.operation in INTERACTION_EDITS:
            return "interactions"
        if change.operation in STEPS_ALONE_EDITS:
            return "steps_served_alone"
        return SERVED_LINKS[0].relation if change.operation == "move_shown_to" else super().fact_edited(change)

    def show_story(self, story: Node | str) -> None:
        """A story this node serves: the Story, or the link a format writes to it, ``[Story](#epic/story)``."""
        self.serve("Story", story)

    def show_scenario(self, scenario: Node | str) -> None:
        """A scenario this node serves: the Scenario, or the link a format writes to it, ``[Story › Scenario](#epic/story/scenario)``."""
        self.serve("Scenario", scenario)

    def _links_followed(self) -> None:
        """Lead this node to each story and scenario it shows on its graph, as a read of its file does."""
        self.practice.reading.served_linked(self)

    @property
    def shows(self) -> List[str]:
        """The stories this node serves, as the formats write them: each a markdown link to the story's path,
        ``[Browse Books](#shop/browse-books)``."""
        return self._keys("Story")

    @shows.setter
    def shows(self, written: Iterable[str]) -> None:
        self._serve_only("Story", written)

    @property
    def shows_scenarios(self) -> List[str]:
        return self._keys("Scenario")

    @shows_scenarios.setter
    def shows_scenarios(self, written: Iterable[str]) -> None:
        self._serve_only("Scenario", written)

    def _serve_only(self, kind: str, written: Iterable[str]) -> None:
        """Serve each link of written, as a file holds it, in place of the links of kind this node served, then follow
        the node's links once for the whole list: following them after each link, as a relink gave the Guidance page's
        260 links, held an epic rename 95 s (issue 297)."""
        self._story_links = [link for link in self._story_links if link.kind != kind]
        self.links_without_path.pop(kind, None)
        for link in written:
            self._kept_as_read(kind, link)
        self._sync_schema_edges()

    def show_what(self, other: "ServesStories") -> None:
        """Serve the stories and scenarios other serves: each Stories node other finds on its own graph, else
        the key and the link target other holds for it. A link no format can write, such as one to a step that carries
        no identity and whose scenario no file's heading holds, is left out and named in ``unwritten_links``, so it
        never stops the copy. Each field of steps other still serves alone that this node lacks is taken too, a copy of
        its own, so a render or a copy keeps what the UX rules report (``steps_served_alone``); a field this node holds
        is never replaced."""
        for field, value in other.steps_served_alone.items():
            self.steps_served_alone.setdefault(field, deepcopy(value))
        for kind, links in other.links_without_path.items():
            for written in links:
                self.keep_without_path(kind, written)
        for link in other._story_links:
            resolved = link.resolved_in(StoryTree.of_graph(other.graph)) if other.practice is not None else None
            try:
                shown = resolved if resolved is not None else link.written
            except StoryLinkWithoutTarget as unwritten:
                self.unwritten_links.append(f"Left out the {link.kind.lower()} link {link.key!r} of {other.name}: {unwritten}")
                continue
            self.serve(link.kind, shown)

    def serve_as_read(self, kind: str, written: str) -> None:
        """Serve written, a story or scenario link a file holds, as ``serve`` does; a link that names no path is kept as
        written (``links_without_path``) rather than stopping the read of the whole map."""
        if self._kept_as_read(kind, written):
            self._sync_schema_edges()

    def _kept_as_read(self, kind: str, written: str) -> bool:
        """Keep written as ``serve_as_read`` does, following none of the node's links; whether it was a link the node
        did not serve yet."""
        try:
            return self._kept(kind, written)
        except StoryLinkWithoutTarget:
            self.keep_without_path(kind, written)
            return False

    def keep_without_path(self, kind: str, written: str) -> None:
        held = self.links_without_path.setdefault(kind, [])
        if written not in held:
            held.append(written)

    def serve(self, kind: str, shown: Node | str) -> None:
        """Serve shown, a story or a scenario (kind): the Stories node, or the link a format writes to it. A step is
        refused: it reaches the UX only in the When→Then pair an interaction carries out."""
        if self._kept(kind, shown):
            self._sync_schema_edges()

    def _kept(self, kind: str, shown: Node | str) -> bool:
        """Keep shown among the links of kind, as ``serve`` does, following none of the node's links; whether the node
        did not serve it yet."""
        if kind not in SERVED_KINDS:
            raise StepServedAlone(kind, shown)
        link = StoryLink.from_shown(kind, shown)
        if not link.key or any(held.key == link.key and held.path == link.path for held in self.links_of(kind)):
            return False
        self._story_links.append(link)
        return True

    def interaction_put_in(self, name: str, when: str, thens: List[str], state: Optional[Mapping[str, Any]]) -> "ServesStories":
        """Put a new interaction called name, carrying out the When→Then pair of when and thens, each a link to its step's
        path, and keeping state while it runs, last among this node's interactions in its file, and link it to its pair
        on the knowledge graph; answer this node. Half a pair is refused (*HalfStepPair*), and so is a pair that is no
        When→Then pair of the story map, or a link that reaches no step (*NoStepPair*), before any line is written."""
        pair = StepPair.of(when, thens)
        reading = self._graph_node.practice.reading
        reading.pair_checked(f"{self.change_file}, interaction {name}", pair)
        taken = next((each for each in self._interactions() if Name(name).kebab in (each.local_name, Name(each.name).kebab)), None)
        if taken is not None:
            raise InteractionNameTaken(self, name, taken)
        fields = {"pair": pair.as_record(), **({"state": dict(state)} if state else {})}
        self.child_written(NodeAdd(self, "Interaction", name, fields=fields).named_apart())
        reading.pair_linked(self.interaction_named(Name(name).kebab))
        return self

    def interaction_pair_set(self, interaction: str, when: str, thens: List[str], state: Optional[Mapping[str, Any]]) -> "ServesStories":
        """Have this node's interaction (its name or its path's last part) carry out the When→Then pair of when and
        thens, keeping state while it runs (none keeps no state), in its file and on the knowledge graph; answer this
        node. A pair that is no When→Then pair, or a link that reaches no step, is refused before any line is written."""
        found = self.interaction_named(interaction)
        pair = StepPair.of(when, thens)
        self._graph_node.practice.reading.pair_checked(f"{self.change_file}, interaction {found.name}", pair)
        return self.rendered("set_interaction_pair", interaction=self._interaction_key(found), pair=pair.as_record(),
                             state=dict(state) if state else None)

    def interaction_example_states_set(self, interaction: str, example_states: Mapping[str, Any]) -> "ServesStories":
        """Have this node's interaction keep example_states, where the screen is while its pair runs for each outline
        example, by the example's node id, in place of those it kept, in its file and on the knowledge graph; its pair
        and its state kept. Answer this node. An interaction it does not carry out is refused (*InteractionNotFound*)."""
        found = self.interaction_named(interaction)
        return self.rendered("set_interaction_example_states", interaction=self._interaction_key(found), example_states=dict(example_states))

    @property
    def holds_shown_steps(self) -> bool:
        """Whether the file this node is written in holds the steps it shows on its own: only a map kept as the knowledge
        graph's slice does."""
        return False

    def shown_moved_to(self, other: "ServesStories", shown: List[str]) -> "ServesStories":
        """Move each story and scenario link of shown, a markdown link this node shows, found by its path, to other,
        after the links other shows: written on both records and linked on the knowledge graph as a read links them,
        each moved story and scenario then shownOn other alone of the two; answer this node. A link this node does not
        show is refused before any line is written (*LinkNotShown*)."""
        paths = [LinkText(written).path for written in shown]
        held = {links.relation: links.held_by(self) for links in SERVED_LINKS}
        moving = {relation: [link for link in links if LinkText(link).path in paths] for relation, links in held.items()}
        found = {LinkText(link).path for links in moving.values() for link in links}
        for written, path in zip(shown, paths):
            if path not in found:
                raise self._not_shown(written)
        added = {links.relation: links.held_by(other) for links in SERVED_LINKS}
        for relation, links in moving.items():
            there = {LinkText(link).path for link in added[relation]}
            added[relation] += [link for link in links if LinkText(link).path not in there]
        kept = {relation: [link for link in links if link not in moving[relation]] for relation, links in held.items()}
        # The links are written on other first, then taken off this node, each found again as the graph holds it now:
        # a write that fails, or a read of the file between the two, then leaves a link on both, never on neither.
        other.again().rendered("set_shown", **added)
        return self.again().rendered("set_shown", **kept)

    def _not_shown(self, written: str) -> ValueError:
        """Why a move of written is refused: a step this node shows, or a link it does not show."""
        steps = self.link_fields[SHOWS_STEPS]
        shows_step = steps.named_by(self, written) in (LinkText(link).path for link in steps.held_by(self))
        return StepNotMoved(self, written) if shows_step else LinkNotShown(self, written)

    def steps_served_alone_removed(self, field: str) -> "ServesStories":
        """Take field, an old field of steps this node still serves on their own (``step_keys``, ``step_states``,
        ``story_steps``, ``item_story_steps``), off its record and the knowledge graph, once its steps are paired as
        interactions; answer this node. A field it does not hold is refused before any line is written
        (*StepsNotServedAlone*)."""
        held = dict(self._graph_node.get_fact("steps_served_alone") or {})
        if field not in held:
            raise StepsNotServedAlone(self, field)
        del held[field]
        return self.rendered("set_steps_served_alone", steps_served_alone=held)

    def step_served_alone_removed(self, step: str) -> "ServesStories":
        """Take step, a step link this node still serves alone, found by its path, out of every old field that holds it,
        an item of a list or a key of a mapping, and a field it leaves empty off the record, on its record and the
        knowledge graph; answer this node. A step link no field holds is refused before any line is written
        (*StepNotServedAlone*)."""
        held, path = self._steps_alone_holding(step)
        changed = {field: _step_taken_out(value, path) for field, value in held.items()}
        return self.rendered("set_steps_served_alone", steps_served_alone={field: value for field, value in changed.items() if value})

    def step_served_alone_relinked_to(self, step: str, to: str) -> "ServesStories":
        """Put to, a markdown link to a step's path, in the place of step, a step link this node still serves alone, found
        by its path, in every old field that holds it: an item of a list in its place, a key of a mapping keeping what
        it held; one link to a path, whichever field. Written on its record and the knowledge graph; answer this node.
        A step link no field holds (*StepNotServedAlone*), and one whose path names no step of the story map
        (*LinkReachesNothing*), are refused before any line is written."""
        held, path = self._steps_alone_holding(step)
        story_tree = StoryTree.of_graph(self._graph_node.practice.reading.graph)
        if story_tree is not None:
            try:
                found = StoryLink.from_shown("Step", to).found_in(story_tree)
            except (StoryLinkWithoutTarget, StepPlaceOutOfRange):
                found = None
            if found is None:
                raise LinkReachesNothing(self, to, "Step")
        return self.rendered("set_steps_served_alone", steps_served_alone={field: _step_relinked(value, path, to) for field, value in held.items()})

    def _steps_alone_holding(self, step: str) -> tuple[Dict[str, Any], str]:
        """The old fields this node holds, and step's path, once some field holds a link to that path; else refused
        (*StepNotServedAlone*)."""
        held = dict(self._graph_node.get_fact("steps_served_alone") or {})
        path = LinkText(step).path
        links = [link for value in held.values() for link in _step_links_in(value)]
        if not any(LinkText(link).path == path for link in links):
            raise StepNotServedAlone(self, step, links)
        return held, path

    def interaction_taken_out(self, interaction: str) -> "ServesStories":
        """Take this node's interaction (its When's path, a link to its When, its name or its path's last part) out of its
        file and off the knowledge graph, with its links to its When→Then pair; answer this node. *InteractionNotFound*
        for an interaction it does not carry out, *InteractionNameShared* for a name interactions with other Whens share.
        Where two interactions of this node share the name and the When, as a write that failed half way left them, the
        first is taken out."""
        found = self.interaction_named(interaction)
        return self.rendered("take_interaction_out", interaction=self._interaction_key(found))

    def interaction_named(self, interaction: str) -> Node:
        """The interaction of this node, as the knowledge graph holds it, that interaction names: the one its When's path,
        or a markdown link to its When, sets off, else the one called interaction, by its name or its path's last part.
        A name that interactions set off by different Whens share is refused (*InteractionNameShared*), since it says
        nothing about which; *InteractionNotFound* for none."""
        held = self._interactions()
        when = LinkText(interaction).path
        found = next((each for each in held if when and when_path_of(each.get_fact("pair")) == when), None)
        if found is not None:
            return found
        named = [each for each in held if interaction in (each.name, each.local_name)]
        if not named:
            raise InteractionNotFound(self, interaction)
        if len({when_path_of(each.get_fact("pair")) for each in named}) > 1:
            raise InteractionNameShared(self, interaction, named)
        return named[0]

    def _interactions(self) -> List[Node]:
        """This node's interactions as the knowledge graph holds them, in its order."""
        node = self._graph_node
        return [each for each in node.practice.reading.in_graph.edge_index.direct_children(node) if each.type == "Interaction"]

    @staticmethod
    def _interaction_key(interaction: Node) -> str:
        """What a format finds interaction by in its holder's record: the path of the When that sets it off, else, for
        an interaction that names no When, the last part of its path."""
        return when_path_of(interaction.get_fact("pair")) or interaction.local_name

    @property
    def story_links(self) -> List[StoryLink]:
        """The stories this node serves, in the order it serves them: each link holds its Story once the node's
        graph has it, else only the name the formats write."""
        return self._links("Story")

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
        """Each link of kind this node serves as the formats write it, then each it holds that names no path."""
        return [*(link.written for link in self.links_of(kind)), *self.links_without_path.get(kind, [])]


@language_adapter(language="typescript")
@agent_toolset
class Control(ServesStories):
    """A control on a region: its type, the label it shows, the field it shows the value of (*bound_field*, the
    expose() path the Story Demo reads), the domain property that value is (*bound_property*, a link to its class's
    heading whose term is the property's name), and the stories, scenarios, and steps it serves. Each is set on the control once it is made."""

    _semantic_type_name = "Control"
    graph_facts = ("control_type", "label", "bound_field", "bound_property", "states", "shows", "shows_scenarios", "steps_served_alone")
    schema_types = ("control", "storyDemoControl")
    # The fields a Story Demo control holds besides, which a plain control refuses.
    STORY_DEMO_FIELDS = ("set_input", "item_value", "item_label")
    editable_fields = {"control_type": str, "label": str, "bound_field": str, "states": list, **dict.fromkeys(STORY_DEMO_FIELDS, str)}
    movable_under = ("Region",)
    ordered_under = ("Region",)
    tool_details = {
        **SHOWN_LINK_DETAILS,
        "link": f"{SHOWN_LINK_DETAILS['link']} ``bound_property`` leads to the property a Story Demo control shows, given as a link to the heading "
                "of the property's class whose term is the property's name, ``[quantity](../.context/domain-model.md#cartline-value-object)``, and "
                "written as its bound_property; relink it to show another.",
        "edit_field": "Only a Story Demo control holds set_input, the scenario input its value fills, item_value, the field of an item that is "
                      "the value picked, and item_label, the template each item shows.",
    }

    def is_editable(self, fact: str) -> bool:
        """A field only a Story Demo control holds is no plain control's to change."""
        return super().is_editable(fact) and (fact not in self.STORY_DEMO_FIELDS or self._graph_node.type == StoryDemoControl._semantic_type_name)

    def field_edited(self, field: str, text: str) -> PersistentNode:
        """Write text as field, as every node does; a field only a Story Demo control holds is refused on a plain one
        before any line is written (*FieldNotEditable*)."""
        if not self.is_editable(field):
            raise FieldNotEditable(self, field)
        return super().field_edited(field, text)

    @classmethod
    def loaded_types(cls) -> tuple[str, ...]:
        """A control's tools name a plain control and a Story Demo control alike."""
        return ("Control", "StoryDemoControl")

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its controls as, such as the JSON document's."""
        return adapter.control_type

    @mcp
    @agent_tool
    @persisted
    def new_interaction(self, name: str, when: str, thens: list[str], state: dict | None = None) -> Control:
        """Add an interaction called name to this control, carrying out one When→Then pair of a scenario: when, the
        When that sets it off, and thens, the Then steps that answer it with their And and But, each a markdown link to
        the step's path, ``[Story › Scenario › step](#epic/story/scenario/step-2)``; state is where the screen is while
        the pair runs, such as {"page": "plans"}. Written in its record and every format of the map, and linked to
        its steps on the knowledge graph; answer the control. A name another of its interactions has is refused
        (*InteractionNameTaken*), and so is a pair that is no When→Then pair, or a link that reaches no step
        (*NoStepPair*), before any line is written."""
        return self.interaction_put_in(name, when, thens, state)

    @mcp
    @agent_tool
    @persisted
    def set_interaction_pair(self, interaction: str, when: str, thens: list[str], state: dict | None = None) -> Control:
        """Have this control's interaction carry out the When→Then pair of when and thens, each a markdown
        link to the step's path, keeping state while it runs (none keeps no state), in place of the pair and state it
        had; answer the control. interaction names it by the path of the When that sets it off, or a markdown link to that
        When, else by its name; a name interactions with other Whens share is refused (*InteractionNameShared*). A pair
        that is no When→Then pair, or a link that reaches no step, is refused before any line is written (*NoStepPair*)."""
        return self.interaction_pair_set(interaction, when, thens, state)

    @mcp
    @agent_tool
    @persisted
    def remove_interaction(self, interaction: str) -> Control:
        """Take this control's interaction out of its record and off the knowledge graph, with its links to its When→Then
        pair; answer the control. interaction names it by the path of the When that sets it off, or a markdown link to that
        When, else by its name; a name interactions with other Whens share is refused (*InteractionNameShared*), and
        *InteractionNotFound* answers for none."""
        return self.interaction_taken_out(interaction)

    @mcp
    @agent_tool
    @persisted
    def set_interaction_example_states(self, interaction: str, example_states: dict) -> Control:
        """Have this control's interaction keep example_states, where the screen is while its pair runs for each
        example of an outline, keyed by the example's node id, such as {"stories:Example:...": {"page": "plans"}}, in
        place of those it kept: written on its record and on the knowledge graph, its pair and its state kept; answer
        the control. interaction names it by the path of the When that sets it off, or a markdown link to that When,
        else by its name; *InteractionNotFound* answers for none."""
        return self.interaction_example_states_set(interaction, example_states)

    @mcp
    @agent_tool
    @persisted
    def remove_steps_served_alone(self, field: str) -> Control:
        """Take field, an old field of steps this control still serves on their own (``step_keys``, ``step_states``,
        ``story_steps`` or ``item_story_steps``), out of its record, once each of its steps is paired as an interaction
        (``steps-reach-a-screen-through-pairs``); answer this control. A field it does not hold is refused before
        any line is written (*StepsNotServedAlone*)."""
        return self.steps_served_alone_removed(field)

    @mcp
    @agent_tool
    @persisted
    def remove_step_served_alone(self, step: str) -> Control:
        """Take step, one step link this control still serves on its own (in ``step_keys``, or a key of ``step_states``),
        written as a markdown link to its path, out of every old field that holds it, so one stale link is cleaned
        without the rest of its field; a field it leaves empty is taken out too. Answer this control. A step link no
        field holds is refused before any line is written (*StepNotServedAlone*)."""
        return self.step_served_alone_removed(step)

    @mcp
    @agent_tool
    @persisted
    def relink_step_served_alone(self, step: str, to: str) -> Control:
        """Point step, one step link this control still serves on its own, at to, a markdown link to a step's path, in its
        place in every old field that holds it, such as a step a rename or a move gave a new path. Answer this
        control. A step link no field holds (*StepNotServedAlone*), and one whose path names no step of the story map
        (*LinkReachesNothing*), are refused before any line is written."""
        return self.step_served_alone_relinked_to(step, to)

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
    """A control that runs the When→Then pairs of its interactions in the Story Demo's Play and Interactive modes.

    Interactive extras (domain-agnostic, not catalog or cart specific):
    - set_input: the scenario input this control's value fills (a list pick or the control itself)
    - item_value / item_label: which item field is the picked value, and the template each item shows
    An interaction whose trigger is ``each item`` (*Interaction.EACH_ITEM*) is the pair each item of a bound list runs.
    """

    _semantic_type_name = "StoryDemoControl"
    graph_facts = (*Control.graph_facts, "set_input", "item_value", "item_label")

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.set_input = ""
        self.item_value = ""
        self.item_label = ""

    @property
    def story_steps(self) -> List[StoryStep]:
        """The steps the control runs: the When and Thens of each pair its own interactions carry out."""
        return [step for interaction in self.interactions if interaction.trigger != Interaction.EACH_ITEM
                for step in interaction.run_steps]

    @property
    def item_story_steps(self) -> List[StoryStep]:
        """The steps each item of a bound list runs: the pair of its ``each item`` interaction."""
        return [step for interaction in self.interactions if interaction.trigger == Interaction.EACH_ITEM
                for step in interaction.run_steps]

    def take_story_fields(self, source: "StoryDemoControl") -> None:
        """Fill the input source fills, and show its items the way it does."""
        self.set_input = source.set_input
        self.item_value = source.item_value
        self.item_label = source.item_label


@language_adapter(language="typescript")
@agent_toolset
class Region(UxNode):
    """A named area of a screen, which the layout area it fills (*area*) places, holding the controls shown there, and
    drawing the view component *view* names by its path from the UX map's folder, such as
    ``guidance-page/BoardView.dc.html``: the views a screen's regions draw are what make it one screen
    (``screen-is-a-combination-of-views``)."""

    _semantic_type_name = "Region"
    graph_facts = ("area", "view")
    editable_fields = {"area": str, "view": str}
    child_kinds = {"Control": {"control_type": str}}
    movable_under = ("Screen",)
    ordered_under = ("Screen",)
    tool_details = {"edit_field": "The view is the path of the view component it draws, from the UX map's folder."}

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its regions as, such as the JSON document's."""
        return adapter.region_type

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.area = ""
        self.view = ""
        self.controls = ModelChildren(self, "controls")

    def append_control(self, control: Control) -> None:
        self.controls.append(control)
        self._renumber(self.controls)


@language_adapter(language="typescript")
@agent_toolset
class Screen(ServesStories):
    """One screen of the map, with the stories, scenarios, and steps it serves."""

    _semantic_type_name = "Screen"
    # Its move of what it shows to another screen moves links only; every screen keeps its path.
    moves_keeping_paths = ServesStories.moves_keeping_paths | {"move_shown_to"}
    graph_facts = ("slug", "layout", "description", "shows", "shows_scenarios", "state",
                   "domain_terms", "domain_concepts", "inactive_tabs", "image", "prototype", "view", "steps_served_alone")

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
        # Where the screen opens for its story before any interaction's pair runs: the settings that place it, such as
        # its page. The state while a pair runs sits on its interaction.
        self.state: dict = {}
        self.regions = ModelChildren(self, "regions")
        # The When→Then pairs carried out on the screen that no control of it sets off.
        self.interactions = ModelChildren(self, "interactions")

    # The component a screen's view declares is called by the screen's name in Pascal case, then View.
    view_component = "{name}View"
    editable_fields = {"slug": str, "layout": str, "image": str, "prototype": str, "view": str, "state": dict,
                       "inactive_tabs": list, "domain_concepts": list}
    child_kinds = {"Region": {"area": str}}
    ordered_under = ("UxMap",)
    tool_details = {
        **SHOWN_LINK_DETAILS,
        "link": f"{SHOWN_LINK_DETAILS['link']} ``chrome_of`` leads to the one screen of the map whose chrome it shares, such as the screen a tab "
                "belongs to, so relink it to another; linking a second is refused. ``domain_terms`` leads to a class of the domain model, given "
                "as a link to its heading, ``[Book](../.context/domain-model.md#book-entity)``, and written among its domain_terms.",
        "edit_field": "The state is where the screen opens for its story before any interaction's pair runs, such as {\"page\": \"plans\"}.",
        "remove": "Refused while a transition, an interaction, a navigation component or a tab refers to it.",
    }
    facts_not_edited = {"belongsTo": "a screen belongs to the one map its file holds"}
    # The steps an older map lists the screen serving on their own are only taken out, never written again.
    fact_tools = {"step_keys": "screen.remove_steps_served_alone", "step_states": "screen.remove_steps_served_alone"}

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a screen: its description too is written by rendering its record through each
        format's adapter; any other edit as every UX node's."""
        return self._renders_in(format, edit) if edit == "edit_description" else super().writes_edit_in(format, edit)

    @mcp
    @agent_tool
    @persisted
    def edit_description(self, description: str) -> Screen:
        """Write description as what the screen is for in its record, and answer the screen."""
        return self.rendered("edit_description", description=description)

    @mcp
    @agent_tool
    @persisted
    def new_interaction(self, name: str, when: str, thens: list[str], state: dict | None = None) -> Screen:
        """Add an interaction called name to this screen, carrying out one When→Then pair of a scenario: when, the
        When that sets it off, and thens, the Then steps that answer it with their And and But, each a markdown link to
        the step's path, ``[Story › Scenario › step](#epic/story/scenario/step-2)``; state is where the screen is while
        the pair runs, such as {"page": "plans"}. Written in its record and every format of the map, and linked to
        its steps on the knowledge graph; answer the screen. A name another of its interactions has is refused
        (*InteractionNameTaken*), and so is a pair that is no When→Then pair, or a link that reaches no step
        (*NoStepPair*), before any line is written."""
        return self.interaction_put_in(name, when, thens, state)

    @mcp
    @agent_tool
    @persisted
    def set_interaction_pair(self, interaction: str, when: str, thens: list[str], state: dict | None = None) -> Screen:
        """Have this screen's interaction carry out the When→Then pair of when and thens, each a markdown
        link to the step's path, keeping state while it runs (none keeps no state), in place of the pair and state it
        had; answer the screen. interaction names it by the path of the When that sets it off, or a markdown link to that
        When, else by its name; a name interactions with other Whens share is refused (*InteractionNameShared*). A pair
        that is no When→Then pair, or a link that reaches no step, is refused before any line is written (*NoStepPair*)."""
        return self.interaction_pair_set(interaction, when, thens, state)

    @mcp
    @agent_tool
    @persisted
    def remove_interaction(self, interaction: str) -> Screen:
        """Take this screen's interaction out of its record and off the knowledge graph, with its links to its When→Then
        pair; answer the screen. interaction names it by the path of the When that sets it off, or a markdown link to that
        When, else by its name; a name interactions with other Whens share is refused (*InteractionNameShared*), and
        *InteractionNotFound* answers for none."""
        return self.interaction_taken_out(interaction)

    @mcp
    @agent_tool
    @persisted
    def set_interaction_example_states(self, interaction: str, example_states: dict) -> Screen:
        """Have this screen's interaction keep example_states, where the screen is while its pair runs for each
        example of an outline, keyed by the example's node id, such as {"stories:Example:...": {"page": "plans"}}, in
        place of those it kept: written on its record and on the knowledge graph, its pair and its state kept; answer
        the screen. interaction names it by the path of the When that sets it off, or a markdown link to that When,
        else by its name; *InteractionNotFound* answers for none."""
        return self.interaction_example_states_set(interaction, example_states)

    @mcp
    @agent_tool
    @persisted
    def remove_steps_served_alone(self, field: str) -> Screen:
        """Take field, an old field of steps this screen still serves on their own (``step_keys``, ``step_states``,
        ``story_steps`` or ``item_story_steps``), out of its record, once each of its steps is paired as an interaction
        (``steps-reach-a-screen-through-pairs``); answer this screen. A field it does not hold is refused before
        any line is written (*StepsNotServedAlone*)."""
        return self.steps_served_alone_removed(field)

    @mcp
    @agent_tool
    @persisted
    def remove_step_served_alone(self, step: str) -> Screen:
        """Take step, one step link this screen still serves on its own (in ``step_keys``, or a key of ``step_states``),
        written as a markdown link to its path, out of every old field that holds it, so one stale link is cleaned
        without the rest of its field; a field it leaves empty is taken out too. Answer this screen. A step link no
        field holds is refused before any line is written (*StepNotServedAlone*)."""
        return self.step_served_alone_removed(step)

    @mcp
    @agent_tool
    @persisted
    def relink_step_served_alone(self, step: str, to: str) -> Screen:
        """Point step, one step link this screen still serves on its own, at to, a markdown link to a step's path, in its
        place in every old field that holds it, such as a step a rename or a move gave a new path. Answer this
        screen. A step link no field holds (*StepNotServedAlone*), and one whose path names no step of the story map
        (*LinkReachesNothing*), are refused before any line is written."""
        return self.step_served_alone_relinked_to(step, to)

    @mcp
    @agent_tool
    @persisted
    def move_shown_to(self, other: Screen, shown: list[str]) -> Screen:
        """Move each story and scenario this screen shows, of shown, each a markdown link to its path such as
        ``[Browse Books](#shop/browse-books)``, to other, a screen of the same map, after the links other shows: written
        on both screens' records and on the knowledge graph, each moved one then shown on other; answer this screen. A
        link this screen does not show is refused before any line is written (*LinkNotShown*)."""
        return self.shown_moved_to(other, shown)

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

    @property
    def drawn_path(self) -> str:
        """The screen's path as the knowledge graph holds it, under its map's, which its drawing's ids are made from."""
        return f"{self.parent.read_path}/{self.read_path}" if self.parent is not None else self.read_path

    def incorporate(self, format: str, change: Any) -> bool:
        """Write change in format: a rename in a code format renders each view the screen is made of through format's
        adapter with its component called by the new name (``_view_renamed``); any other edit as every UX node writes
        it."""
        if Format(format).is_code and change.operation == "rename":
            return self._view_renamed(format, change)
        return super().incorporate(format, change)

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

    def append_interaction(self, interaction: Interaction) -> None:
        """Carry out interaction on the screen itself, set off by no control of it."""
        self.interactions.append(interaction)
        self._renumber(self.interactions)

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
    facts_not_edited = {"belongsTo": "a transition, content type or nav component belongs to the one map its file holds, as a screen does"}


@language_adapter(language="typescript")
@agent_toolset
class Transition(UxComponent):
    """A way from one screen of the map to another: the screen it leaves (``from_screen``), the screen it goes to (``to_screen``),
    what sets it off (*trigger*) and the kind of navigation it is (*nav_type*)."""

    _semantic_type_name = "Transition"
    graph_facts = ("trigger", "nav_type")
    editable_fields = {"trigger": str, "nav_type": str}
    ordered_under = ("UxMap",)
    tool_details = {
        "edit_field": "nav_type is the kind of navigation it is: action, tab, or another kind a sketch names, such as top nav. The "
                      "screens it leaves from and goes to are no fields: transition.link sets each, with relation from_screen or to_screen, and "
                      "transition.relink puts another screen in the place of the one it has.",
        "link": "``from_screen`` leads to the one screen it leaves and ``to_screen`` to the one screen it goes to, so relink it to "
                "another; linking a second is refused.",
        "remove": "Its links to the screens it joins go with it.",
    }

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its transitions as, such as the JSON document's."""
        return adapter.transition_type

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


@language_adapter(language="typescript")
@agent_toolset
class ContentType(UxComponent):
    """A kind of content the map's screens show, such as a book or a review: where it stands among the others
    (*hierarchy*) and what a user does with it (*key_actions*)."""

    _semantic_type_name = "ContentType"
    graph_facts = ("hierarchy", "key_actions")
    editable_fields = {"hierarchy": str, "key_actions": list}
    ordered_under = ("UxMap",)
    tool_details = {
        "edit_field": "hierarchy is where it stands among the map's content, such as ``Book > Review``; key_actions are what a user "
                      "does with it, such as ``[\"open\", \"buy\"]``.",
    }

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its content types as, such as the JSON document's."""
        return adapter.content_type_type

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.hierarchy = ""
        self.key_actions: List[str] = []


@language_adapter(language="typescript")
@agent_toolset
class NavComponent(UxComponent):
    """A navigation component of the map, such as a top nav or a footer: the kind of navigation it is (*ux_type*) and
    the screens it leads to (``destinations``)."""

    _semantic_type_name = "NavComponent"
    graph_facts = ("ux_type",)
    editable_fields = {"ux_type": str}
    ordered_under = ("UxMap",)
    tool_details = {
        "edit_field": "ux_type is the kind of navigation it is, such as top nav, side nav, tabs or footer.",
        "link": "``destinations`` leads to every screen of its map it takes the user to, in their order.",
        "remove": "Its links to the screens it leads to go with it.",
    }

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its nav components as, such as the JSON document's."""
        return adapter.nav_component_type

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.ux_type = ""
        self.destinations: List[Screen] = []


# The edit that empties a map's context, every note and invariant taken out at once.
EMPTIED_EDIT = "emptied"
# The edits of a map's context its context file, ux-context.md, writes: it holds the context's notes and invariants, and
# not its name.
_CONTEXT_FILE_EDITS = ("edit_field", EMPTIED_EDIT)


class ContextNameNotWritten(OwnLinesNotWritten):
    """A map's context was renamed in a file that writes no name for it, as a UX context file or a drawing kept as the
    map's one file, whose next read would give the context its default name back; nothing is written."""

    def __init__(self, context: UxContext) -> None:
        super().__init__(context, "rename")
        self.args = (f"{self.file} writes no name for its map's context, so the context stays {context.name!r}: only a map kept in its JSON document or a mockup page keeps one",)


class ContextLinesNotWritten(Exception):
    """The notes or invariants a context file was to read as cannot be written without changing other text a person wrote
    there; it carries the first and last line, from 1, of those that cannot."""

    def __init__(self, first: int, last: int) -> None:
        super().__init__(f"line {first}" if first == last else f"lines {first} to {last}")


class ContextShapeNotKept(OwnLinesNotWritten):
    """The notes or invariants of a map's context were edited so that its context file could hold them only with other text
    changed, such as a note moved away from the one it is nested under; nothing is written there."""

    def __init__(self, context: UxContext, file: str, lines: ContextLinesNotWritten) -> None:
        super().__init__(context, "edit")
        self.file = file
        self.args = (f"{file} keeps the notes or invariants at {lines} as they are: the edit would change other text a person wrote there, "
                     "such as a note nested under another; nothing was written there, so move or reshape those lines in the file first",)


@language_adapter(language="typescript")
@agent_toolset
class UxContext(UxNode):
    """The map's one context: the notes its screens are designed around and the invariants every screen keeps, drawn on
    none of them. A map makes its context with itself, and every read of a map makes one, so a context is never added
    to a map or moved to another; ``remove`` empties it. Its name is kept by a map's JSON document and a mockup page alone."""

    _semantic_type_name = "UxContext"
    DEFAULT_NAME = "context"
    graph_facts = ("notes", "invariants")
    editable_fields = {"notes": list, "invariants": list}
    facts_not_edited = {"belongsTo": "a map makes its one context with itself, so a context is never moved to another map"}
    tool_details = {
        "edit_field": "notes are what the map's screens are designed around, such as ``[\"Cart opens from every screen\"]``; invariants "
                      "are what every screen keeps true, such as ``[\"Tab states are separate screens\"]``.",
        "rename": "Refused, naming the file, when the map is kept in a UX context file or a drawing alone, which writes no name for it.",
    }

    def __init__(self, name: str = DEFAULT_NAME, sequential_order: int = 0, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.notes: List[str] = []
        self.invariants: List[str] = []

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format's map writes its context as, such as the JSON document's."""
        return adapter.context_type

    @mcp
    @agent_tool
    def remove(self) -> UxContext:
        """Take every note and invariant out of this context in one edit, and answer it. The map keeps its one context,
        which every read of the map makes, so the context stays on the map and the knowledge graph, empty, and the
        change log keeps one edit that empties it (``emptied``), not a removal."""
        return self.emptied()

    @persisted
    def emptied(self) -> UxContext:
        """Write each list this context keeps empty, all in one edit, so no failed write leaves one emptied and the
        other as it was; answer the context."""
        return self.rendered(EMPTIED_EDIT, **{field: [] for field in self.editable_fields})

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a map's context: emptying it is written by rendering its record, as a field edit is;
        any other edit as every UX node's."""
        return self._renders_in(format, edit) if edit == EMPTIED_EDIT else super().writes_edit_in(format, edit)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, the context as a format read it: emptying it empties each list it keeps,
        whichever arguments it is replayed with, since the change log keeps none for it."""
        if operation != EMPTIED_EDIT:
            super().span_edited(read, operation, arguments)
            return
        for field in self.editable_fields:
            setattr(read, field, [])

    def renamed_on_own_lines(self, lines: Any, name: str) -> None:
        """Refuse the rename (*ContextNameNotWritten*): a file writes no name for its map's context, unless its format's
        own kind of context says how."""
        raise ContextNameNotWritten(self)

    def incorporate(self, format: str, change: Any) -> bool:
        """Write change in format as every UX node does, but in a drawing, which leaves the context out, as the
        fidelity's ``leaves_out`` says: an edit of the context writes nothing there."""
        if format in DRAWN_FORMATS:
            return True
        return super().incorporate(format, change)

    def keeps_drawn_before(self, operation: str) -> bool:
        """No edit of the context keeps what a drawing drew before it, since no drawing draws the context."""
        return False

    def _context_written_in(self, format: str, change: Any) -> bool:
        """Write a field edit, or the context emptied, on the bullets of the map's context file
        (``_context_file_written``): the context's invariants and notes as the knowledge graph now holds them; a rename
        writes nothing there, which holds no name, and the map's own file keeps it."""
        if change.operation not in _CONTEXT_FILE_EDITS:
            return True
        node = self._graph_node
        invariants, notes = list(node.get_fact("invariants") or []), list(node.get_fact("notes") or [])
        with self.shape_kept_of(self._context_file_in(format).as_posix()):
            return self._context_file_written(format, lambda adapter, text: adapter.context_written(text, invariants, notes))

    @contextmanager
    def shape_kept_of(self, file: str) -> Iterator[None]:
        """Refuse this context's edit, naming file and its lines, when file cannot hold it with its other text kept."""
        try:
            yield
        except ContextLinesNotWritten as lines:
            raise ContextShapeNotKept(self, file, lines) from lines
