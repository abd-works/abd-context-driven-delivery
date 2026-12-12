"""UX rules from cdd_guidance.practices/ux/scanners (main history) — graph Screen / UxMap nodes."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.annotations.name import Name
from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.ux.model.slice_links import RELINK_TOOL, STEP_PATH_FACT, SliceLinkRead, SliceLinks
from cdd_guidance.practices.ux.model.story_link import SHOWS_STEPS, StoryLink, StoryLinkWithoutTarget

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext


class ScreenStoryBudget(PracticeGraphRule):
    """A screen shows about four stories. It counts its ``shows`` edges: the stories on the graph the screen shows,
    each recorded with the story's ``shownOn`` edge to the screen. Scenarios and steps it shows are not counted. A
    screen whose regions link the views they draw is one combination of views, which every story using those views
    shows however many there are, so it is not counted (``screen-is-a-combination-of-views``)."""

    slug = "screen-story-budget"
    node_types = ("Screen",)
    soft_max = 4

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if any(region.get_fact("view") for region in context.targets(node, "regions")):
            return []
        count = len(context.targets(node, "shows"))
        if count <= self.soft_max:
            return []
        return [Finding(node, f"Screen {node.name!r} has {count} stories (budget ~{self.soft_max}).")]


class ScreenNamesUseDomainTerms(PracticeGraphRule):
    slug = "screen-names-use-domain-terms"
    requires_judge = True
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        name = node.name.strip()
        if not name:
            return [Finding(node, "Screen name is empty.")]
        if name.lower() in {"screen", "page", "view", "home", "main"}:
            return [Finding(node, f"Screen {name!r} should use a domain term, not a generic label.")]
        return []


class InteractionCarriesAWholePair(PracticeGraphRule):
    """An interaction carries out one whole When→Then pair of a scenario: the When that sets it off and every Then that
    answers it. The UX reading links no step of a pair that is not one, and keeps why on the interaction."""

    slug = "interaction-carries-a-whole-pair"
    node_types = ("Interaction",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        broken = node.get_fact("step_pair_broken") or ""
        return [Finding(node, broken)] if broken else []


class StepLinksReachAStep(PracticeGraphRule):
    """Each link of a UX map kept as the knowledge graph's slice to a step, an interaction's When or Then or a step
    a screen or a control shows itself (``showsSteps``), names a step the graph holds. A step's id names a checksum of its words, so a rewording
    leaves a link written before it on an old id; a read matches it again by the step's path the edge kept, and keeps
    the link stale, under its old id, when the edge kept none or no step is there now (*SliceLinks*). Each such link is
    reported on the node it is from, with why no step matched it, and the tool that points it at the step now at its
    place in the same scenario."""

    slug = "step-links-reach-a-step"
    node_types = ("Screen", "Control", "StoryDemoControl", "Interaction")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.source is None:
            return []
        graph = node.practice.reading.graph
        stale = SliceLinks.of_file(graph, node.source.file).stale_of(node.node_id)
        if not stale:
            return []
        read = SliceLinkRead(graph, node.source.file)
        return [Finding(node, self._said(node, edge, read)) for edge in stale]

    @staticmethod
    def _said(node: Node, edge: dict, read: SliceLinkRead) -> str:
        kept = ((edge.get("facts") or {}).get(STEP_PATH_FACT) or [""])[0]
        why = read.unmatched(edge["child"], kept)
        place = ("name the step's place in its scenario now, such as step-2" if kept else
                 "it keeps no place of its step, so name the step's place in that scenario, such as step-2")
        out = f" ({'screen' if node.type == 'Screen' else 'control'}.remove_shown)" if edge["kind"] == SHOWS_STEPS else ""
        return (f"{node.type} {node.name!r} links {edge['child']} by its {edge['kind']} edge, which names no step the graph holds: "
                f"{why}. Point it at the step now at its place ({RELINK_TOOL}, link {edge['child']}; {place}), or take it out{out}.")


class InteractionNamesAreUnique(PracticeGraphRule):
    """The interactions of a screen or a control each have a name of their own. ``new_interaction`` refuses a name
    taken, and this reports the names that interactions written before it share: a tool that names an interaction by
    its name cannot tell which of them is meant. Names are compared as their paths write them."""

    slug = "interaction-names-are-unique"
    node_types = ("Screen", "Control")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        held = [each for each in node.practice.reading.in_graph.edge_index.direct_children(node) if each.type == "Interaction"]
        named: dict[str, list[Node]] = {}
        for interaction in held:
            named.setdefault(Name(interaction.name).kebab, []).append(interaction)
        tool = "screen" if node.type == "Screen" else "control"
        return [Finding(node, f"{node.type} {node.name!r} has {len(same)} interactions called {same[0].name!r}: take each out by the "
                              f"path of the When that sets it off ({tool}.remove_interaction) and put it back under a name of its "
                              f"own ({tool}.new_interaction), since a tool that names an interaction by its name cannot tell which "
                              "is meant.") for same in named.values() if len(same) > 1]


class StepsReachAScreenThroughPairs(PracticeGraphRule):
    """A scenario's steps reach a screen or a control only through the When→Then pair an interaction carries out. An
    old record that still links steps on their own (``step_keys``, ``step_states``, ``story_steps``,
    ``item_story_steps``) is read, so the rest of the map reads, and reported here by its field, with how many steps it
    holds, until each step is paired and the field taken out (``remove_steps_served_alone``)."""

    slug = "steps-reach-a-screen-through-pairs"
    node_types = ("Screen", "Control")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tool = "screen" if node.type == "Screen" else "control"
        findings = []
        for field, steps in (node.get_fact("steps_served_alone") or {}).items():
            count = len(steps) if isinstance(steps, (list, dict)) else 1
            findings.append(Finding(node, f"{node.type} {node.name!r} still serves {count} step{'' if count == 1 else 's'} on its own in "
                                          f"{field}, which no tool writes now: a step reaches a screen only in the When→Then pair an "
                                          f"interaction carries out, so add each When and its Thens as an interaction "
                                          f"({tool}.new_interaction), then take {field} out ({tool}.remove_steps_served_alone)."))
        return findings


# What a link's path holds below its story, for each kind a screen or a control shows, as a finding writes it.
_BELOW_STORY = {"Story": "", "Scenario": "/scenario"}

class ShownLinksNameANode(PracticeGraphRule):
    """Each story and scenario a screen or a control shows is written as a link to its path (``story_keys``,
    ``scenario_keys``), and that path names a node of its kind on the story map. A link a rename or a move left on an
    old path, or one whose slug was spelled another way, links nothing on the graph and is otherwise kept out of sight;
    it is reported, with the tools that point it at the right path or take it out. A link that names no path at all, a
    bare key, a link to a file, or a path carrying a second anchor, is reported too, as it can reach no node. A scenario
    link reaches a scenario or a background, never an outline's example. A graph that reads no Stories is checked for
    nothing, as it holds no story map to follow a link into."""

    slug = "shown-links-name-a-node"
    node_types = ("Screen", "Control")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        story_tree = StoryTree.of_graph(node.practice.reading.graph)
        if story_tree is None:
            return []
        tool = "screen" if node.type == "Screen" else "control"
        findings = []
        for kind, fact in (("Story", "story_keys"), ("Scenario", "scenario_keys")):
            for written in node.get_fact(fact) or []:
                try:
                    found = StoryLink.from_shown(kind, written).found_in(story_tree)
                except StoryLinkWithoutTarget:
                    findings.append(Finding(node, f"{node.type} {node.name!r} shows {written}, which names no path: write it as a markdown "
                                                  f"link to the {kind.lower()}'s path, [key](#epic/story{_BELOW_STORY[kind]}) "
                                                  f"({tool}.relink_shown), or take it out ({tool}.remove_shown)."))
                    continue
                if found is None:
                    findings.append(Finding(node, f"{node.type} {node.name!r} shows {written}, whose path names no {kind.lower()} on the "
                                                  f"story map: point it at the {kind.lower()}'s path ({tool}.relink_shown) or take it "
                                                  f"out ({tool}.remove_shown)."))
        return findings


class ScreenIsACombinationOfViews(PracticeGraphRule):
    """A screen is one unique combination of views: the view components its regions draw, each region linking its
    view by its path from the UX map's folder (the region's ``view``). It reports a screen whose regions draw the same
    set of views as an earlier screen of its map, which is that screen at another step, kept as a state of it on the
    interaction carrying that step's pair; a region whose view names no file; and, once the map links any region's view,
    a region that links none, and a screen with no regions, which draws no views to be compared by. Screens are compared
    by the views their regions link, never by the regions' names: two panes of one name can draw different views, and
    two of different names one view."""

    slug = "screen-is-a-combination-of-views"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        ux_map = next(iter(context.targets(node, "belongsTo")), None)
        if ux_map is None or not any(region.get_fact("view") for screen in self._screens(ux_map, context) for region in self._regions(screen, context)):
            return []
        findings = [Finding(node, line) for line in [*self._unlinked(node, context), *self._linking_nothing(node, context)]]
        twin = self._earlier_with_same_views(node, ux_map, context)
        if twin is not None:
            findings.append(Finding(node, f"Screen {node.name!r} draws the same views as screen {twin.name!r} "
                                          f"({', '.join(sorted(self._views(node, context)))}): it is that screen at another step, "
                                          "so keep its steps as states on the interactions of that screen and take this screen out."))
        return findings

    def _unlinked(self, node: Node, context: RuleCheckContext) -> list[str]:
        if not self._regions(node, context):
            return [f"Screen {node.name!r} has no regions, so it draws no views: add a region for each view it draws "
                    "(screen.new_region) and link each one's view component by its path from the UX map's folder "
                    "(region.edit_field view)."]
        unlinked = [region.name for region in self._regions(node, context) if not region.get_fact("view")]
        if not unlinked:
            return []
        return [f"Screen {node.name!r} has regions that link no view: {', '.join(unlinked)}; link each one's view component by "
                "its path from the UX map's folder (region.edit_field view)."]

    def _linking_nothing(self, node: Node, context: RuleCheckContext) -> list[str]:
        source = node.source
        if source is None or not source.root or not source.file:
            return []
        folder = Path(source.root, source.file).parent
        return [f"Region {region.name!r} of screen {node.name!r} links the view {region.get_fact('view')!r}, which names no file "
                f"in the UX map's folder, {folder.as_posix()}." for region in self._regions(node, context)
                if region.get_fact("view") and not (folder / region.get_fact("view")).is_file()]

    def _earlier_with_same_views(self, node: Node, ux_map: Node, context: RuleCheckContext) -> Node | None:
        views = self._views(node, context)
        if not views or len(views) < len(self._regions(node, context)):
            return None
        for screen in self._screens(ux_map, context):
            if screen is node:
                return None
            if self._views(screen, context) == views:
                return screen
        return None

    def _views(self, screen: Node, context: RuleCheckContext) -> frozenset[str]:
        return frozenset(region.get_fact("view") for region in self._regions(screen, context) if region.get_fact("view"))

    @staticmethod
    def _screens(ux_map: Node, context: RuleCheckContext) -> list[Node]:
        return [screen for screen in context.targets(ux_map, "screens")]

    @staticmethod
    def _regions(screen: Node, context: RuleCheckContext) -> list[Node]:
        return context.targets(screen, "regions")
