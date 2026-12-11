"""The story canvas rules that read the UX map's interactions on the graph: each When of a scenario a screen shows is
followed by its path to the interaction that carries out its pair, never matched by the scenario's name."""

import sys
from pathlib import Path

from expects import contain, equal, expect, have_len
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import cdd_guidance.practices  # noqa: F401,E402
from cdd_guidance.practices.ux.rules import canvas_rule_examples as canvas  # noqa: E402
from cdd_guidance.practices.ux.rules.canvas_rules import EveryScenarioHasAState, EveryScenarioOfAShownStoryReachesAScreen  # noqa: E402

_BOTH_KEPT = {"Add the first line": {"lines": 1}, "Add one more line": {"lines": 2}}


def _found(states: dict, shown_scenario: str = "", files: dict | None = None) -> list[str]:
    written = {canvas.UX_MAP: canvas.paired_ux_map_json(states, shown_scenario), **(files or {})}
    return canvas.CanvasExample(written).violations(EveryScenarioHasAState())


with description("a screen checked against the every-scenario-has-a-state rule"):
    with before.all:
        # The first live load of the two practices imports and warms the readers; each example after it reads its files.
        self.both_kept = _found(_BOTH_KEPT)

    with context("whose story's two scenarios each set off an interaction keeping a state"):
        with it("should pass"):
            expect(self.both_kept).to(equal([]))

    with context("whose second scenario's When sets off no interaction"):
        with it("should name the When no interaction carries, by its scenario"):
            found = _found({"Add the first line": {"lines": 1}})
            expect(found).to(have_len(1))
            expect(found[0]).to(contain("Add Line To Cart › Add one more line"))

    with context("whose second scenario's interaction keeps no state"):
        with it("should name the When whose interaction leaves the screen as it was"):
            found = _found({"Add the first line": {"lines": 1}, "Add one more line": None})
            expect(found[0]).to(contain("Add Line To Cart › Add one more line"))

    with context("whose artboard's text names every scenario but whose second When sets off no interaction"):
        with it("should still name that When, as words on the screen are no state"):
            found = _found({"Add the first line": {"lines": 1}}, files={canvas.SCREEN_ARTBOARD: canvas.FOLLOWING_SCREEN})
            expect(found[0]).to(contain("Add Line To Cart › Add one more line"))

    with context("that shows one scenario, which sets off an interaction keeping a state"):
        with it("should pass, leaving the story's other scenario to the screens that show it"):
            expect(_found({"Add the first line": {"lines": 1}}, shown_scenario="Add the first line")).to(equal([]))


def _reached(shown_scenario: str = "") -> list[str]:
    written = {canvas.UX_MAP: canvas.paired_ux_map_json(_BOTH_KEPT, shown_scenario)}
    return canvas.CanvasExample(written).violations(EveryScenarioOfAShownStoryReachesAScreen())


with description("a screen checked against the every-scenario-of-a-shown-story-reaches-a-screen rule"):
    with before.all:
        self.story_shown = _reached()

    with context("that shows the whole story"):
        with it("should pass, as each scenario shows on the story's screen"):
            expect(self.story_shown).to(equal([]))

    with context("that shows one scenario of a story no screen shows"):
        with it("should name the story's other scenario, which shows on no screen"):
            found = _reached(shown_scenario="Add the first line")
            expect(found).to(have_len(1))
            expect(found[0]).to(contain("Add Line To Cart › Add one more line"))
