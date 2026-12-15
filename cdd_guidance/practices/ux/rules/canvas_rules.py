"""The story canvas rules, at the mockup fidelity: a UX map's screens ported to the Claude Design canvas beside it
(``<ux root>/design-canvas/``) are prototypes that follow the scenario and step the story explorer hands them, with a
state for every scenario they show, and the explorer lists each scenario once. Each rule reads the canvas version the
map's own file leads to (*PortedCanvas*); a map with no canvas beside it has no screens ported yet, so these rules find
nothing on it."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR, StoryTree
from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, WHEN_STEP
from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import CanvasExplorer
from cdd_guidance.practices.ux.model.claude_design.screen_artboard import PortedCanvas
from cdd_guidance.practices.ux.model.claude_design.story_canvas_graph import ScopeLinkReachesNothing, StoryCanvasGraph

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The props the story explorer hands a screen, and the ones the screen must read to follow it.
EXPLORER_PROPS = ("story", "scenario", "step", "go")
FOLLOWED_PROPS = ("scenario", "step")


def ported_canvas(node: Node) -> Optional[PortedCanvas]:
    """The canvas version node's UX map is ported to, found from the file the map was read from."""
    source = node.source
    if not source.root or not source.file:
        return None
    return PortedCanvas.of_map_file(Path(source.root, source.file), Path(source.root))


class ScreenIsAPrototype(PracticeGraphRule):
    """A screen on the canvas is the prototype's own screen ported to an artboard, not a screenshot of it."""

    slug = "screen-is-a-prototype"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        canvas = ported_canvas(node)
        if canvas is None:
            return []
        prototype, image = getattr(node, "prototype", ""), getattr(node, "image", "")
        if not prototype:
            return [Finding(node, f"Screen {node.name!r} shows only its screenshot ({image}) on the canvas; it has no prototype artboard.")] if image else []
        artboard = canvas.artboard(prototype)
        if artboard is None:
            return [Finding(node, f"Screen {node.name!r} names the prototype {prototype}, which the canvas version does not hold.")]
        if artboard.shows_only_a_picture:
            return [Finding(node, f"Screen {node.name!r} is only a screenshot on the canvas ({prototype}); port the prototype's own markup and logic.")]
        return []


class ScreenFollowsScenario(PracticeGraphRule):
    """A screen's artboard declares the story, scenario, step and go props the explorer hands it, and its logic reads
    the scenario and the step."""

    slug = "screen-follows-scenario"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        canvas = ported_canvas(node)
        artboard = canvas.artboard(getattr(node, "prototype", "")) if canvas is not None else None
        if artboard is None:
            return []
        undeclared = [prop for prop in EXPLORER_PROPS if prop not in artboard.declared_props]
        unread = [f"props.{prop}" for prop in FOLLOWED_PROPS if not artboard.reads_prop(prop)]
        problems = ([f"does not declare {', '.join(undeclared)} in data-props"] if undeclared else []) + (
            [f"its logic never reads {', '.join(unread)}"] if unread else [])
        if not problems:
            return []
        return [Finding(node, f"Screen {node.name!r} ({node.prototype}) {'; '.join(problems)}, so it cannot show the scenario and step the explorer selects.")]


class EveryScenarioHasAState(PracticeGraphRule):
    """Every When of each scenario a screen shows sets off an interaction that keeps where the screen is while its pair
    runs (its state, or an outline example's own). The scenarios are reached through the graph's links: those the
    screen shows itself (``shows_scenarios``), and those of each story it shows (the story's ``scenarios`` edges), so a
    graph opened from its save, whose story nodes are plain nodes, reaches them too. The When is followed to its
    interaction by the pair's path (the interaction's ``whenStep`` edge), never by the scenario's name, so words on the
    screen never stand for a state; each scenario with a When that no interaction carries, or whose interaction keeps no
    state or one whose act is 'none', leaves the screen as it was, and is named on its own with those Whens. A scenario
    another screen shows is that screen's to carry."""

    slug = "every-scenario-has-a-state"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tree = StoryTree.of_graph(context.graph)
        if tree is None:
            return []
        findings = []
        for scenario in self._scenarios(node, context, tree):
            stateless = [stateless for step in tree.steps(scenario) if tree.step_phase(step) == "when"
                         for stateless in [self._stateless(step, context, tree)] if stateless]
            if stateless:
                findings.append(Finding(node, f"Screen {node.name!r} shows {StoryTree.key_of(scenario)}, whose When sets off no interaction "
                                              f"that keeps a state: {', '.join(stateless)}. Give each When an interaction that carries out "
                                              "its When→Then pair and keeps where the screen is (screen.new_interaction or "
                                              "control.new_interaction), or the screen stays as it was at every step."))
        return findings

    @staticmethod
    def _stateless(when: Node, context: RuleCheckContext, tree: StoryTree) -> str:
        """The When's words when no interaction its pair sets off keeps a state, saying so when one keeps an act of
        'none'; empty when one keeps a state, or an outline example's own."""
        carrying = [interaction for interaction in context.targets(when, PAIRED_ON)
                    if any(step is when for step in context.targets(interaction, WHEN_STEP))]
        if any(_keeps(interaction.get_fact("state")) or _keeps_an_example_state(interaction.get_fact("example_states"))
               for interaction in carrying):
            return ""
        acts_none = any(_acts_none(interaction.get_fact("state")) for interaction in carrying)
        return tree.step_text(when) + (f" (its interaction's act is {NO_ACT!r})" if acts_none else "")

    @staticmethod
    def _scenarios(node: Node, context: RuleCheckContext, tree: StoryTree) -> list[Node]:
        """Each scenario the screen shows: those it shows itself, and those of the stories it shows that no other screen
        shows."""
        shown = list(context.targets(node, "shows_scenarios"))
        for story in context.targets(node, "shows"):
            for scenario in tree.scenarios(story):
                elsewhere = [screen for screen in context.targets(scenario, "shownOn") if screen is not node]
                if not elsewhere and not any(scenario is held for held in shown):
                    shown.append(scenario)
        return shown


# The act a state names when its pair changes nothing on the screen.
NO_ACT = "none"


def _acts_none(state: object) -> bool:
    return isinstance(state, dict) and state.get("act") == NO_ACT


def _keeps(state: object) -> bool:
    """Whether state is one the screen moves to: any state but none, and none whose act is 'none'."""
    return bool(state) and not _acts_none(state)


def _keeps_an_example_state(example_states: object) -> bool:
    return isinstance(example_states, dict) and any(_keeps(state) for state in example_states.values())


class EveryScenarioOfAShownStoryReachesAScreen(PracticeGraphRule):
    """A screen that shows only some scenarios of a story no screen shows whole leaves the story's other scenarios on no
    screen unless another screen shows them: each scenario of that story shows on a screen, through a screen's
    ``shows_scenarios`` edge or its story's ``shows`` edge, so no scenario of a story on the canvas is left without one."""

    slug = "every-scenario-of-a-shown-story-reaches-a-screen"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tree = StoryTree.of_graph(context.graph)
        if tree is None:
            return []
        stories: list[Node] = []
        for scenario in context.targets(node, "shows_scenarios"):
            story = tree.story_of(scenario)
            if story is not None and not context.targets(story, "shownOn") and not any(story is held for held in stories):
                stories.append(story)
        unplaced = [StoryTree.key_of(scenario) for story in stories for scenario in tree.scenarios(story)
                    if not context.targets(scenario, "shownOn")]
        if not unplaced:
            return []
        return [Finding(node, f"Screen {node.name!r} shows part of a story no screen shows whole; these of its scenarios "
                              f"show on no screen: {', '.join(unplaced)}.")]


class EveryScenarioInScopeReachesAScreen(PracticeGraphRule):
    """Each scenario of the stories the canvas draws, those the UX map's ``scope`` reaches by its links to epics and
    increments, shows on a screen, so the story explorer has a screen to play it on. A story no screen shows, whole or in
    part, has each of its scenarios named by its path; a story a screen shows part of is left to
    ``every-scenario-of-a-shown-story-reaches-a-screen``, so no scenario is named twice. A map whose scope links nothing
    draws no canvas, so it has nothing to check."""

    slug = "every-scenario-in-scope-reaches-a-screen"
    node_types = ("UxMap",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tree = StoryTree.of_graph(context.graph)
        scope = str(node.get_fact("scope") or "")
        if tree is None or not scope:
            return []
        try:
            stories = StoryCanvasGraph(context.graph, scope).stories_in_scope
        except ScopeLinkReachesNothing as unreached:
            return [Finding(node, str(unreached))]
        return [Finding(node, f"The canvas's scope holds {StoryTree.key_of(scenario)} ({scenario.path}), which shows on no screen, so "
                              "the story explorer plays it on none: show it, or its story, on the screen that carries it out.")
                for story in stories if not self._shown(story, context, tree) for scenario in tree.scenarios(story)]

    @staticmethod
    def _shown(story: Node, context: RuleCheckContext, tree: StoryTree) -> bool:
        """Whether a screen or a control shows story whole or one of its scenarios."""
        return bool(context.targets(story, "shownOn")) or any(context.targets(scenario, "shownOn") for scenario in tree.scenarios(story))


class ScenarioListedOnce(PracticeGraphRule):
    """The canvas's story explorer lists each scenario once under its story."""

    slug = "scenario-listed-once"
    node_types = ("UxMap",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        canvas = ported_canvas(node)
        explorer = CanvasExplorer(canvas.project) if canvas is not None else None
        if explorer is None or not explorer.exists():
            return []
        findings = []
        for story, scenarios in explorer.stories():
            for name, times in Counter(scenario.name for scenario in scenarios).items():
                if times > 1:
                    findings.append(Finding(node, f"The story explorer lists {story}{KEY_SEPARATOR}{name} {times} times."))
        return findings
