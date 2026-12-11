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
    runs (its state, or an outline example's own). The When is followed to its interaction by the pair's path (the
    interaction's ``whenStep`` edge), never by the scenario's name, so words on the screen never stand for a state; a
    When that no interaction carries, or one whose interaction keeps no state, leaves the screen as it was and is named.
    A scenario another screen shows is that screen's to carry."""

    slug = "every-scenario-has-a-state"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tree = StoryTree.of_graph(context.graph)
        stateless = [StoryTree.key_of(step) for scenario in self._scenarios(node, context) for step in tree.steps(scenario)
                     if tree.step_phase(step) == "when" and not self._keeps_a_state(step, context)]
        if not stateless:
            return []
        return [Finding(node, f"Screen {node.name!r} has no state for the When of: {', '.join(stateless)}; give each an "
                              "interaction that carries out its When→Then pair and keeps where the screen is.")]

    @staticmethod
    def _keeps_a_state(when: Node, context: RuleCheckContext) -> bool:
        """An interaction whose pair is set off by when keeps a state, or an outline example's own."""
        carrying = [interaction for interaction in context.targets(when, PAIRED_ON)
                    if any(step is when for step in context.targets(interaction, WHEN_STEP))]
        return any(interaction.get_fact("state") or interaction.get_fact("example_states") for interaction in carrying)

    @staticmethod
    def _scenarios(node: Node, context: RuleCheckContext) -> list[Node]:
        """Each scenario the screen shows: those it shows itself, and those of the stories it shows that no other screen
        shows."""
        shown = list(context.targets(node, "showsScenarios"))
        for story in context.targets(node, "shows"):
            for scenario in getattr(story, "scenarios", []) or []:
                elsewhere = [screen for screen in context.targets(scenario, "shownOn") if screen is not node]
                if not elsewhere and not any(scenario is held for held in shown):
                    shown.append(scenario)
        return shown


class EveryScenarioOfAShownStoryReachesAScreen(PracticeGraphRule):
    """A screen that shows only some scenarios of a story no screen shows whole leaves the story's other scenarios on no
    screen unless another screen shows them: each scenario of that story shows on a screen, through a screen's
    ``showsScenarios`` edge or its story's ``shows`` edge, so no scenario of a story on the canvas is left without one."""

    slug = "every-scenario-of-a-shown-story-reaches-a-screen"
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        tree = StoryTree.of_graph(context.graph)
        if tree is None:
            return []
        stories: list[Node] = []
        for scenario in context.targets(node, "showsScenarios"):
            story = tree.story_of(scenario)
            if story is not None and not context.targets(story, "shownOn") and not any(story is held for held in stories):
                stories.append(story)
        unplaced = [StoryTree.key_of(scenario) for story in stories for scenario in tree.scenarios(story)
                    if not context.targets(scenario, "shownOn")]
        if not unplaced:
            return []
        return [Finding(node, f"Screen {node.name!r} shows part of a story no screen shows whole; these of its scenarios "
                              f"show on no screen: {', '.join(unplaced)}.")]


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
