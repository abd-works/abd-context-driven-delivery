"""UxMap - root container for screens and UxComponent collections."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, List

from harness.agent_tools import agent_tool, agent_toolset
from harness.graph.edit_write import EditWrite
from harness.graph.model_node import ModelChildren
from harness.graph.node_links import LinkText
from harness.graph.persistent_node import OwnLinesNotWritten, persisted
from harness.mcp.mcp_annotations import mcp
from harness.graph.graph import Graph, Node
from harness.guidance.practice_formats import FormatAdapter, TextOrData
from harness.installation.data_class import language_adapter

from .collections import ContentTypes, NavComponents, Transitions
from .nodes import ContentType, Control, Interaction, NavComponent, Region, Screen, ServesStories, StoryDemoControl, Transition, UxContext
from .reference_paths import ReferencePaths
from .same_paths import SamePaths, path_in_screen
from .ux_node import UxNode


if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

UNNAMED = "UxMap"
"""The name a map carries while no file names it, such as one read from a drawing, which draws no name."""

ScreenCopies = dict[int, Screen]
"""Each source screen's copy, by the object id of the source screen, while a map is copied."""


class ScreenNotOnMap(KeyError):
    """A link names a screen the map does not have; transitions, tabs, and destinations join screens on one map."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Screen {name!r} not found")
        self.name = name


@language_adapter(language="typescript")
@agent_toolset
class UxMap(UxNode, FormatAdapter):
    """A UX map: its screens, the transitions between them, its content types and navigation components, and its
    context. Its tools add a screen to it, each written in the map's own file as the format writes it."""

    _semantic_type_name = "UxMap"
    graph_facts = ("scope", "position_settings", "story_references", "object_references", "theme", "theme_tokens", "prototype_screen", "production_views")
    schema_types = ("map",)
    editable_fields = {"scope": str, "position_settings": list, "story_references": list, "object_references": list,
                       "theme": str, "theme_tokens": str, "prototype_screen": dict, "production_views": dict}
    child_kinds = {"Screen": {"layout": str}, "Transition": {"trigger": str, "nav_type": str, "from_screen": str, "to_screen": str}, "ContentType": {"hierarchy": str},
                   "NavComponent": {"ux_type": str}}
    facts_not_edited = {"context": "a map makes its one context with itself, which every read of the map makes; its notes and invariants "
                                   "are edited on the context (``ux-context.edit_field``)"}
    tool_details = {
        "edit_field": "The scope is the markdown links to the epics or the increment the story canvas draws, such as ``[Shop](#shop)``; "
                      "position_settings, the settings kept as a screen's position though their values are text or numbers; story_references and "
                      "object_references, the paths of the story and object-model JavaScript a mockup's page imports; the "
                      "theme, the one theme of the design system every screen is drawn in; theme_tokens, the path from the map's folder of "
                      "the stylesheet that holds that theme's design tokens, whose colours a screen draws with (``colours-from-the-theme``); "
                      "prototype_screen, the component of the story canvas that draws every screen; and production_views, each view's "
                      "production component by its path (``screen-files-from-production``).",
        "new_transition": "from_screen is the screen it leaves from and to_screen the one it goes to, each a screen of this map named by its "
                          "path, or by a markdown link to it, ``[Cart](#shop/cart)``; a drawing draws it once it joins both. A screen the map "
                          "does not hold is refused before any line is written (*ScreenNotOnMap*). One added without a screen is given it by "
                          "transition.link (relation from or to), and transition.relink puts another screen in the place of either.",
    }

    screen_type: type[Screen] = Screen
    region_type: type[Region] = Region
    control_type: type[Control] = Control
    story_demo_control_type: type[StoryDemoControl] = StoryDemoControl
    transition_type: type[Transition] = Transition
    content_type_type: type[ContentType] = ContentType
    nav_component_type: type[NavComponent] = NavComponent
    context_type: type[UxContext] = UxContext
    interaction_type: type[Interaction] = Interaction
    """The node types this format's map is made of; a format that writes a node its own way names its subclass here,
    and every reader and copy of the map makes its nodes through them."""

    holds_screens: bool = True
    """Whether this format's file holds the map's screens; the UX context file holds only the scope and the notes, so
    a map read from it has none and is not held to having any."""

    holds_whole_map: bool = True
    """Whether this format's file holds every fact of the map, as ux.json does. A drawing, a board and the UX context
    show only part of it and leave the rest out (the fidelity's ``leaves_out``), such as what the story canvas draws
    each screen with, so a render from one of them written over ux.json keeps from that file what they leave out
    (``keep_left_out_by``)."""

    document_suffixes: tuple[str, ...] = ()
    """The file endings this format's map is written with, such as ``.drawio``; none for a format no file is read
    back from. The graph reading opens only the files that end with one, and the graph places a node read from such a
    file under this format (``PracticeFormats.written_with``)."""

    not_a_map_failures: tuple[type[Exception], ...] = ()
    """What reading a file fails with when the file is not this format's map after all, such as text that is not its
    format. The graph reading keeps such a file, with the reason, among the files it could not read."""

    @mcp
    @agent_tool
    @persisted
    def relink_stale_step(self, link: str, place: str = "") -> UxMap:
        """Point a link of the map that names a step the graph no longer holds, as ``step-links-reach-a-step`` names it
        by the old id it still names (link), at the step now at its place, and answer the map: the step at place, such
        as step-2, in the scenario the old id names, or at the place the link kept when place is empty; place may also
        be a step's whole path, such as sell-books/browse-book-list/list-every-book/step-2, for a scenario renamed or
        moved since. The link is found by its id and the step by its path, never by its words, and the link then keeps
        the step's path, so the next rewording is matched again on its own. An interaction's pair is linked again once
        none of its links is stale. Only a map kept as the knowledge graph's slice keeps such a link, as every other
        format writes each step link as a path (*OwnLinesNotWritten*); a link the map keeps no stale
        (*StepLinkNotStale*), no place for a link that keeps none (*PlaceNotKept*) and a place no step is at
        (*NoStepAtPlace*) are refused before any line is written."""
        return self.stale_step_relinked(link, place)

    def added(self, kind: str, name: str, before: str = "", fields: Mapping[str, Any] | None = None) -> UxMap:
        """Add a new part of the map as every node adds one (``PersistentNode.added``), a transition joining the screens of
        the map its from_screen and to_screen name; a screen the map does not hold is refused (*ScreenNotOnMap*) before
        any line is written."""
        joined = {links.attribute for links in self.links_written_by(kind).values()} if kind == "Transition" else set()
        return super().added(kind, name, before, {field: self._screen_at(value) if field in joined else value for field, value in (fields or {}).items()})

    def _screen_at(self, link: str) -> Node:
        """The knowledge graph's node of the map's screen link names, by its path or a markdown link to it."""
        path = LinkText(link).path
        screens = (child for child in self.persisted_on.edges.direct_children(self._graph_node) if child.type == "Screen")
        found = next((screen for screen in screens if screen.path == path), None)
        if found is None:
            raise ScreenNotOnMap(path)
        return found

    def stale_step_relinked(self, link: str, place: str) -> UxMap:
        """Relink link to the step at place: a format that keeps the map as the knowledge graph's slice says how; any
        other keeps no stale link, so it refuses."""
        raise OwnLinesNotWritten(self, "relink_stale_step")

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of the map: a stale step link relinked changes nothing any format but the slice
        writes, as each writes a step link as its path; any other edit as every UX node's."""
        if edit == "relink_stale_step" and format != self.lines_format:
            return EditWrite.NOTHING
        return super().writes_edit_in(format, edit)

    def _context_written_in(self, format: str, change: Any) -> bool:
        """Write an edit of the map's scope on the scope line of its context file (``_context_file_written``); no other
        edit of the map changes that file."""
        if change.operation != "edit_field" or change.arguments["field"] != "scope":
            return True
        return self._context_file_written(format, lambda adapter, text: adapter.scope_written(text, self._graph_node.get_fact("scope") or ""))

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """The class a format writes its maps as: the format's adapter class itself, such as the JSON document's."""
        return adapter

    def content_beside(self, file: Path) -> TextOrData:
        """What a render reads of this format's map from file when the map is written as several files beside it; none
        for a format whose file alone holds its map, which a render reads as the file's text."""
        return None

    def __init__(self, name: str = UNNAMED, sequential_order: int = 0, graph: Graph | None = None) -> None:
        # A map is the root of its screens, their parts and the stories they show. One made on no graph is detached, as
        # every model object is until a practice adopts it: its screens keep the stories they show by key, and resolve
        # them once the map is on the graph that holds the stories.
        super().__init__(name, sequential_order, graph)
        self.scope: str = ""
        # The settings the project keeps as a screen's position though their values are text or numbers, such as the
        # index of the line a flow shows: they place the screen, so positions-hold-no-data does not read them as data.
        self.position_settings: List[str] = []
        # What the story canvas draws every screen with, so the UX practice renders it with no project script: the one
        # theme of the design system the screens are drawn in; the prototype screen ported from another canvas (its
        # component file, the files it needs and the bound objects it takes, from the project's root); and the bundle of
        # the product's production views a screen mounts (``Screen.view``). Empty for a map that names none.
        self.theme: str = ""
        # The stylesheet that holds the theme's design tokens, by its path from the map's folder; empty for a map that
        # names none, which then holds its screens to no colours.
        self.theme_tokens: str = ""
        self.prototype_screen: dict = {}
        self.production_views: dict = {}
        self._story_references = ReferencePaths()
        self._object_references = ReferencePaths()
        self.screens = ModelChildren(self, "screens")
        self.transitions = Transitions(self)
        self.content_types = ContentTypes(self)
        self.nav_components = NavComponents(self)
        self.context = self.context_type()
        self.attach(self.context, "context")

    def join(self, practice: PracticeGuidance) -> None:
        """Make this map and its whole tree practice's nodes, its context with them: the context is the map's one part
        that sits in no list, so the map brings it along itself."""
        super().join(practice)
        # A map made on a graph joins it while it is still being built, before it has its context to bring.
        if "context" in vars(self):
            self.attach(self.context, "context")

    @classmethod
    def create(cls, name: str | Graph = UNNAMED, sequential_order: int = 0, graph: Graph | None = None) -> "UxMap":
        """A new map; given a graph in place of a name, a map named `UxMap` whose nodes live on that graph."""
        if not isinstance(name, Graph):
            return cls(name, sequential_order, graph)
        return cls(UNNAMED, sequential_order, name)

    def copy_of(self, source: "UxMap") -> "UxMap":
        """source as a map of this format, made of this format's node types: its screens with their regions, controls,
        and the stories they show, its transitions, content types and nav components, and its context. The copy is
        detached, as a render writes it to text: it keeps the stories each screen shows by key, and joins a graph only
        when a practice adopts it. It is asked of a map, not its class, as a story map's copy is."""
        copy = type(self).create(source.name)
        with copy.batch_schema_sync():
            copy._take_fields(source)
            screens = {id(screen): copy._screen_copy(screen) for screen in source.screens}
            for screen in source.screens:
                copy.append_screen(screens[id(screen)])
            for screen in source.screens:
                copy._take_screen_parts(screen, screens)
            copy._take_components(source, screens)
        return copy

    def _take_fields(self, source: "UxMap") -> None:
        self.scope = source.scope
        self.position_settings = list(source.position_settings)
        self.theme = source.theme
        self.theme_tokens = source.theme_tokens
        self.prototype_screen = dict(source.prototype_screen)
        self.production_views = dict(source.production_views)
        self.story_references = source.story_references.as_list()
        self.object_references = source.object_references.as_list()
        self.context.name = source.context.name
        self.context.notes = list(source.context.notes)
        self.context.invariants = list(source.context.invariants)

    def _screen_copy(self, screen: Screen) -> Screen:
        copy = self.screen_type(screen.name, screen.sequential_order)
        # Each copy is the same node in another format, so it keeps the node id of the graph node it copies, which the
        # story canvas finds the screens a part is shown on by.
        copy.node_id = screen.node_id
        copy.slug, copy.layout, copy.description = screen.slug, screen.layout, screen.description
        copy.inactive_tabs = list(screen.inactive_tabs)
        copy.domain_terms = list(screen.domain_terms)
        copy.domain_concepts = list(screen.domain_concepts)
        copy.image = screen.image
        copy.prototype = screen.prototype
        copy.view = screen.view
        copy.state = dict(screen.state)
        copy.show_what(screen)
        return copy

    def _take_screen_parts(self, screen: Screen, screens: ScreenCopies) -> None:
        copy = screens[id(screen)]
        copy.chrome_of = screens.get(id(screen.chrome_of)) if screen.chrome_of is not None else None
        for region in screen.regions:
            copy.append_region(self._region_copy(region, screens))
        for interaction in screen.interactions:
            copy.append_interaction(self._interaction_copy(interaction, screens))

    def _region_copy(self, region: Region, screens: ScreenCopies) -> Region:
        copy = self.region_type(region.name, region.sequential_order)
        copy.area = region.area
        copy.view = region.view
        for control in region.controls:
            copy.append_control(self._control_copy(control, screens))
        return copy

    def _control_copy(self, control: Control, screens: ScreenCopies) -> Control:
        demo = isinstance(control, StoryDemoControl)
        copy = (self.story_demo_control_type if demo else self.control_type)(control.name, control.sequential_order)
        copy.control_type, copy.label, copy.bound_field = control.control_type, control.label, control.bound_field
        copy.bound_property = control.bound_property
        if demo:
            copy.take_story_fields(control)
        copy.states = list(control.states)
        copy.show_what(control)
        for interaction in control.interactions:
            copy.append_interaction(self._interaction_copy(interaction, screens))
        return copy

    def _interaction_copy(self, interaction: Interaction, screens: ScreenCopies) -> Interaction:
        copy = self.interaction_type(interaction.name, interaction.sequential_order)
        copy.trigger, copy.effect = interaction.trigger, interaction.effect
        copy.destination = screens.get(id(interaction.destination)) if interaction.destination is not None else None
        copy.step_pair = interaction.step_pair
        copy.state = dict(interaction.state) if interaction.state is not None else None
        copy.example_states = {row: dict(kept) for row, kept in interaction.example_states.items()}
        return copy

    def _take_components(self, source: "UxMap", screens: ScreenCopies) -> None:
        for transition in source.transitions:
            self.transitions.append(self._transition_copy(transition, screens, transition.sequential_order))
        for content_type in source.content_types:
            self.content_types.append(self._content_type_copy(content_type, content_type.sequential_order))
        for nav in source.nav_components:
            self.nav_components.append(self._nav_component_copy(nav, screens, nav.sequential_order))

    def _content_type_copy(self, content_type: ContentType, order: int) -> ContentType:
        """content_type as one of this map's own, at order."""
        copy = self.content_type_type(content_type.name, order)
        copy.hierarchy = content_type.hierarchy
        copy.key_actions = list(content_type.key_actions)
        return copy

    def _nav_component_copy(self, nav: NavComponent, screens: ScreenCopies, order: int) -> NavComponent:
        """nav as one of this map's own, at order, reaching the copies of the screens it reaches."""
        copy = self.nav_component_type(nav.name, order)
        copy.ux_type = nav.ux_type
        copy.destinations = [screens[id(screen)] for screen in nav.destinations if id(screen) in screens]
        return copy

    def _transition_copy(self, transition: Transition, screens: ScreenCopies, order: int) -> Transition:
        """transition as one of this map's own, at order, joining the copies of the screens it joins."""
        copy = self.transition_type(transition.name, order)
        copy.trigger, copy.nav_type = transition.trigger, transition.nav_type
        return copy.joining(screens.get(id(transition.from_screen)), screens.get(id(transition.to_screen)))

    @property
    def unwritten_links(self) -> List[str]:
        """Each link a screen or control of the map was asked to serve that no format can write, why, as a warning:
        left out of the map when it was copied (``ServesStories.show_what``)."""
        return [warning for part in self.parts if isinstance(part, ServesStories) for warning in part.unwritten_links]

    @property
    def parts(self) -> list:
        """Every part of the map: each screen with its regions, their controls and each control's interactions, then
        each transition, content type and nav component."""
        parts: list = []
        for screen in self.screens:
            parts.append(screen)
            parts.extend(screen.interactions)
            for region in screen.regions:
                parts.append(region)
                for control in region.controls:
                    parts.append(control)
                    parts.extend(control.interactions)
        return [*parts, *self.transitions, *self.content_types, *self.nav_components]

    def keep_served_by(self, held: "UxMap") -> None:
        """Take from held, the map a file already holds, what its screens and controls serve and the domain terms its
        screens name, for each screen and control this map holds too: the one at the same path (``SamePaths``), a
        control under the same screen and region. What this map holds comes first; nothing it holds is replaced."""
        for mine, theirs in self._screens_also_in(held):
            mine.show_what(theirs)
            for term in theirs.domain_terms:
                mine.attach_domain_term(term)
            mine.layout = mine.layout or theirs.layout
            controls = SamePaths((control for region in theirs.regions for control in region.controls), path_in_screen)
            for control in (control for region in mine.regions for control in region.controls):
                if (found := controls.of(control)) is not None:
                    control.show_what(found)
                    control.control_type = control.control_type or found.control_type

    def keep_what_only(self, held: "UxMap") -> None:
        """Take from held, the map a file already holds, everything only it holds, so drawing this map over that file
        loses nothing: what its screens and controls serve (``keep_served_by``), and each screen, region, control,
        transition, content type, and nav component this map lacks, after this map's own."""
        with self.batch_schema_sync():
            self.keep_served_by(held)
            screens: ScreenCopies = {id(theirs): mine for mine, theirs in self._screens_also_in(held)}
            for mine, theirs in self._screens_also_in(held):
                self._keep_parts_only(mine, theirs, screens)
            for theirs in [screen for screen in held.screens if id(screen) not in screens]:
                screens[id(theirs)] = self._screen_copy(theirs)
                self.append_screen(screens[id(theirs)])
                self._take_screen_parts(theirs, screens)
            self._keep_transitions_only(held, screens)
            self._keep_components_only(held, screens)

    def keep_left_out_by(self, source: "UxMap", held: "UxMap") -> None:
        """Take from held, the map ux.json holds, what source, the map this one is a copy of, leaves out because its
        format shows only part of the map: each fact of the map's own this map lacks; each fact a screen lacks of the
        screen held holds that it draws again, and each fact its controls lack of theirs (``SamePaths``); and, when
        source's format holds no screens at all, every screen, transition and component held holds. A fact this map
        holds is never replaced, and a source that holds the whole map leaves out nothing."""
        if source.holds_whole_map:
            return
        self._take_fields_lacked(held)
        if not source.holds_screens:
            self.keep_what_only(held)
            return
        with self.batch_schema_sync():
            screens: ScreenCopies = {id(theirs): mine for mine, theirs in self._screens_also_in(held)}
            for mine, theirs in self._screens_also_in(held):
                self._take_screen_facts_lacked(mine, theirs)
                self._take_interactions_lacked(mine, theirs, screens)

    def _take_interactions_lacked(self, mine: Screen, theirs: Screen, screens: ScreenCopies) -> None:
        """The interactions theirs carries out, on the screen and on each control at the same path, where mine's format
        writes none, so a format that draws no When→Then pair, such as a drawing, never loses the pairs ux.json holds."""
        if not len(mine.interactions):
            for interaction in theirs.interactions:
                mine.append_interaction(self._interaction_copy(interaction, screens))
        controls = SamePaths((control for region in theirs.regions for control in region.controls), path_in_screen)
        for control in (control for region in mine.regions for control in region.controls):
            if (found := controls.of(control)) is not None and not len(control.interactions):
                for interaction in found.interactions:
                    control.append_interaction(self._interaction_copy(interaction, screens))

    def _take_fields_lacked(self, held: "UxMap") -> None:
        """Each fact of the map's own held holds that this map lacks: its name, scope, position settings, theme, theme
        tokens, prototype screen, production views, references, and its context's name, notes and invariants."""
        self.name = held.name if self.name == UNNAMED else self.name
        self.scope = self.scope or held.scope
        self.position_settings = self.position_settings or list(held.position_settings)
        self.theme = self.theme or held.theme
        self.theme_tokens = self.theme_tokens or held.theme_tokens
        self.prototype_screen = self.prototype_screen or dict(held.prototype_screen)
        self.production_views = self.production_views or dict(held.production_views)
        self.story_references = self.story_references.as_list() or held.story_references.as_list()
        self.object_references = self.object_references.as_list() or held.object_references.as_list()
        self.context.name = held.context.name if self.context.name == UxContext.DEFAULT_NAME else self.context.name
        self.context.notes = self.context.notes or list(held.context.notes)
        self.context.invariants = self.context.invariants or list(held.context.invariants)

    @staticmethod
    def _take_screen_facts_lacked(mine: Screen, theirs: Screen) -> None:
        """Each fact of theirs that mine, the screen drawn again, lacks: its slug, layout and description, what the
        story canvas draws it with (its view, state, prototype and image), and, for each of its controls theirs holds
        too, in whichever region, its type, states, the field it is bound to and the property it shows. Each is found at its path
        (``SamePaths``): one renamed is at another path, a new node, and takes nothing."""
        mine.slug, mine.layout = mine.slug or theirs.slug, mine.layout or theirs.layout
        mine.description = mine.description or theirs.description
        mine.view, mine.state = mine.view or theirs.view, mine.state or dict(theirs.state)
        mine.prototype, mine.image = mine.prototype or theirs.prototype, mine.image or theirs.image
        controls = SamePaths((control for region in theirs.regions for control in region.controls), path_in_screen)
        for control in (control for region in mine.regions for control in region.controls):
            if (found := controls.of(control)) is not None:
                control.control_type = control.control_type or found.control_type
                control.states = control.states or list(found.states)
                control.bound_field = control.bound_field or found.bound_field
                control.bound_property = control.bound_property or found.bound_property

    def _screens_also_in(self, held: "UxMap") -> list[tuple[Screen, Screen]]:
        """Each screen of this map with the screen held holds at its path (``SamePaths``)."""
        theirs = SamePaths(held.screens)
        return [(mine, found) for mine in self.screens if (found := theirs.of(mine)) is not None]

    def _keep_parts_only(self, mine: Screen, theirs: Screen, screens: ScreenCopies) -> None:
        """Give mine each region only theirs holds, and each of mine's regions the controls only theirs holds in the
        region mine's draws again; a region or control is found at its path alone (``SamePaths``)."""
        regions = SamePaths(theirs.regions)
        own = {id(found): region for region in mine.regions if (found := regions.of(region)) is not None}
        controls = SamePaths((control for region in theirs.regions for control in region.controls), path_in_screen)
        for control in [control for region in mine.regions for control in region.controls]:
            controls.of(control)
        only_theirs = {id(control) for control in controls.left}
        for region in theirs.regions:
            if id(region) not in own:
                mine.append_region(self._region_copy(region, screens))
                continue
            own[id(region)].area = own[id(region)].area or region.area
            own[id(region)].view = own[id(region)].view or region.view
            for control in (control for control in region.controls if id(control) in only_theirs):
                own[id(region)].append_control(self._control_copy(control, screens))

    def _keep_transitions_only(self, held: "UxMap", screens: ScreenCopies) -> None:
        """Give this map each transition only held holds, joining this map's own screens: one this map holds is the
        one of its trigger joining the screens this map draws for its screens."""
        own = list(self.transitions)
        for transition in held.transitions:
            if not any(self._draws_again(mine, transition, screens) for mine in own):
                self.transitions.append(self._transition_copy(transition, screens, len(self.transitions)))

    @staticmethod
    def _draws_again(mine: Transition, theirs: Transition, screens: ScreenCopies) -> bool:
        """Whether mine is theirs drawn again: of its trigger and joining the screens of this map that draw the screens
        theirs joins."""
        return (
            mine.trigger == theirs.trigger
            and mine.from_screen is screens.get(id(theirs.from_screen))
            and mine.to_screen is screens.get(id(theirs.to_screen))
        )

    def _keep_components_only(self, held: "UxMap", screens: ScreenCopies) -> None:
        """Give this map each content type and each nav component only held holds, by its path alone
        (``SamePaths``), a nav component reaching this map's own screens."""
        content_types = SamePaths(held.content_types)
        for content_type in list(self.content_types):
            content_types.of(content_type)
        for content_type in content_types.left:
            self.content_types.append(self._content_type_copy(content_type, len(self.content_types)))
        navs = SamePaths(held.nav_components)
        for nav in list(self.nav_components):
            navs.of(nav)
        for nav in navs.left:
            self.nav_components.append(self._nav_component_copy(nav, screens, len(self.nav_components)))

    @property
    def story_references(self) -> ReferencePaths:
        """Paths to Stories JS artifacts, each stored once."""
        return self._story_references

    @story_references.setter
    def story_references(self, paths: Iterable[str]) -> None:
        self._story_references.replace(list(paths))

    @property
    def object_references(self) -> ReferencePaths:
        """Paths to object-model JS artifacts (Clean Engineering), each stored once."""
        return self._object_references

    @object_references.setter
    def object_references(self, paths: Iterable[str]) -> None:
        self._object_references.replace(list(paths))

    def append_screen(self, screen: Screen) -> None:
        self.screens.append(screen)
        self._renumber(self.screens)

    def find_screen(self, name: str) -> Screen:
        for screen in self.screens:
            if screen.name == name:
                return screen
        raise ScreenNotOnMap(name)

    def screen_at(self, path: str) -> Screen:
        """The screen on the map at path, the kebab case of its name; refused (*ScreenNotOnMap*) when none is."""
        for screen in self.screens:
            if screen.local_name == path:
                return screen
        raise ScreenNotOnMap(path)
