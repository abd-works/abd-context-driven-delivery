"""Spec support: UX screen rules on a screen of a UX map, on a graph that also holds the stories it shows; the story
canvas rules on a canvas read from files (canvas_rule_examples.py)."""

from __future__ import annotations

from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import SchemaRuleRun

from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap
from cdd_guidance.practices.ux.model.nodes import Region, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.rules import BY_SLUG
from cdd_guidance.practices.ux.rules import canvas_rule_examples as canvas

_STORIES = ("Browse Catalog", "Search Catalog", "Filter Catalog", "Compare Products", "Save Product")


class ScreenExample:
    """A story map and a UX map on one graph; the screen lists the first ``shown`` stories, and draws them in one region
    linking view, by its path from the map's folder, when one is given."""

    def __init__(self, screen_name: str, shown: int, view: str = "") -> None:
        self.graph = Graph()
        story_map = StoryMap(self.graph)
        epic = Epic("Shop Online", 1)
        for order, name in enumerate(_STORIES, start=1):
            epic.stories.append(Story(name, order))
        story_map.epics.append(epic)
        ux_map = UxMap.create(self.graph)
        self.screen = Screen(screen_name, 0)
        if view:
            region = Region("content", 1)
            region.view = view
            self.screen.append_region(region)
        ux_map.append_screen(self.screen)
        for story in epic.stories[:shown]:
            self.screen.show_story(story)

    def violations(self, rule) -> list[str]:
        """What the rule reports on the screen where validate runs it."""
        return SchemaRuleRun(rule, RuleCheckContext(self.screen.practice)).node_hits(self.screen)


class ScreenPair:
    """One rule with the screen it flags and the screen it passes."""

    def __init__(self, slug: str, failing: tuple[str, int], repaired: tuple[str, int]) -> None:
        self._slug = slug
        self._failing = failing
        self._repaired = repaired

    def check(self) -> None:
        """The rule flags the failing screen and passes the repaired one."""
        rule = BY_SLUG[self._slug]
        if not ScreenExample(*self._failing).violations(rule):
            raise AssertionError(f"{self._slug}: expected a finding on the screen {self._failing}, got none")
        found = ScreenExample(*self._repaired).violations(rule)
        if found:
            raise AssertionError(f"{self._slug}: expected the screen {self._repaired} to pass, got {found!r}")


class SliceStepLinkPair:
    """``step-links-reach-a-step`` with the UX map kept as the graph's slice whose When link names a step reworded
    since, and the same slice as the graph writes it, each made when the pair is checked, since a slice is written from
    a graph."""

    def check(self) -> None:
        failing, repaired = canvas.stale_step_link_slices()
        canvas.CanvasPair(BY_SLUG["step-links-reach-a-step"], {canvas.UX_MAP: failing}, {canvas.UX_MAP: repaired}).check()


_SCREEN = canvas.SCREEN_ARTBOARD


# What proves each rule flags its failing example and passes its repaired one, for the spec every practice shares: the
# screen rules by the screen's name and how many stories it shows, the story canvas rules by the canvas's files.
EXAMPLE_PAIRS = {
    "screen-story-budget": ScreenPair("screen-story-budget", ("Catalog", 5), ("Catalog", 4)).check,
    "screen-names-use-domain-terms": ScreenPair("screen-names-use-domain-terms", ("Home", 0), ("Catalog", 0)).check,
    "screen-is-a-prototype": canvas.CanvasPair(BY_SLUG["screen-is-a-prototype"], {_SCREEN: canvas.SCREENSHOT_SCREEN}, {}).check,
    "screen-follows-scenario": canvas.CanvasPair(BY_SLUG["screen-follows-scenario"], {_SCREEN: canvas.FROZEN_SCREEN}, {}).check,
    "every-scenario-has-a-state": canvas.CanvasPair(
        BY_SLUG["every-scenario-has-a-state"], {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}})},
        {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}, "Add one more line": {"lines": 2}})}).check,
    "interaction-carries-a-whole-pair": canvas.CanvasPair(
        BY_SLUG["interaction-carries-a-whole-pair"], {canvas.UX_MAP: canvas.answered_by_a_given_json()},
        {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}})}).check,
    "every-scenario-of-a-shown-story-reaches-a-screen": canvas.CanvasPair(
        BY_SLUG["every-scenario-of-a-shown-story-reaches-a-screen"],
        {canvas.UX_MAP: canvas.paired_ux_map_json({}, shown_scenario="Add the first line")}, {canvas.UX_MAP: canvas.paired_ux_map_json({})}).check,
    "every-scenario-in-scope-reaches-a-screen": canvas.CanvasPair(
        BY_SLUG["every-scenario-in-scope-reaches-a-screen"], {canvas.UX_MAP: canvas.scoped_ux_map_json()},
        {canvas.UX_MAP: canvas.scoped_ux_map_json("story")}).check,
    "screen-is-a-combination-of-views": canvas.CanvasPair(
        BY_SLUG["screen-is-a-combination-of-views"],
        {**canvas.VIEW_FILES, canvas.UX_MAP: canvas.viewed_ux_map_json({"Cart": {"Lines": "views/LinesView.dc.html", "Total": "views/TotalView.dc.html"},
                                                                          "Cart Totals": {"Lines": "views/LinesView.dc.html", "Sum": "views/TotalView.dc.html"}})},
        {**canvas.VIEW_FILES, canvas.UX_MAP: canvas.viewed_ux_map_json({"Cart": {"Lines": "views/LinesView.dc.html", "Total": "views/TotalView.dc.html"},
                                                                          "Cart Totals": {"Total": "views/TotalView.dc.html"}})}).check,
    "interaction-names-are-unique": canvas.CanvasPair(
        BY_SLUG["interaction-names-are-unique"], {canvas.UX_MAP: canvas.same_named_interactions_json()},
        {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}, "Add one more line": {"lines": 2}})}).check,
    "steps-reach-a-screen-through-pairs": canvas.CanvasPair(
        BY_SLUG["steps-reach-a-screen-through-pairs"], {canvas.UX_MAP: canvas.step_served_alone_json()},
        {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}})}).check,
    "shown-links-name-a-node": canvas.CanvasPair(
        BY_SLUG["shown-links-name-a-node"], {canvas.UX_MAP: canvas.stale_shown_link_json()},
        {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}}, "Add the first line")}).check,
    "step-links-reach-a-step": SliceStepLinkPair().check,
    "colours-from-the-theme": canvas.CanvasPair(
        BY_SLUG["colours-from-the-theme"],
        {canvas.UX_MAP: canvas.themed_ux_map_json(), canvas.THEME_TOKENS: canvas.TOKENS_TEXT, canvas.SCREEN_ARTBOARD: canvas.STRAY_COLOURED_SCREEN},
        {canvas.UX_MAP: canvas.themed_ux_map_json(), canvas.THEME_TOKENS: canvas.TOKENS_TEXT, canvas.SCREEN_ARTBOARD: canvas.TOKEN_COLOURED_SCREEN}).check,
    "scenario-listed-once": canvas.CanvasPair(
        BY_SLUG["scenario-listed-once"], {canvas.EXPLORER_PAGE: canvas.explorer_page(*canvas.SCENARIOS, canvas.SCENARIOS[0])}, {}).check,
    "screen-files-from-production": canvas.CanvasPair(
        BY_SLUG["screen-files-from-production"],
        {_SCREEN: canvas.loading_screen("../flow.js"), canvas.SCREEN_SOURCES: canvas.screen_sources({"flow.js": "ux/prototype/flow.js"})},
        {_SCREEN: canvas.loading_screen("../flow.js"), canvas.SCREEN_SOURCES: canvas.screen_sources({"flow.js": "packages/app/flow.js"})}).check,
    "positions-hold-no-data": canvas.CanvasPair(
        BY_SLUG["positions-hold-no-data"],
        {_SCREEN: canvas.positioned_screen({"Add the first line": [{"demoCode": "123456"}]}), canvas.COMPONENT_ARTBOARD: canvas.SHOP_COMPONENT},
        {_SCREEN: canvas.positioned_screen({"Add the first line": [{"page": "cart"}]}), canvas.COMPONENT_ARTBOARD: canvas.SHOP_COMPONENT}).check,
}
