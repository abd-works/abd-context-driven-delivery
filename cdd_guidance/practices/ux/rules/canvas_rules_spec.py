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
from cdd_guidance.practices.ux.rules.canvas_rules import (  # noqa: E402
    EveryScenarioHasAState,
    EveryScenarioInScopeReachesAScreen,
    EveryScenarioOfAShownStoryReachesAScreen,
)
from cdd_guidance.practices.ux.rules.screen_rules import InteractionNamesAreUnique, ScreenIsACombinationOfViews  # noqa: E402
from cdd_guidance.practices.ux.rules.canvas_source_rules import ColoursFromTheTheme, colours_in  # noqa: E402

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

    # Card 1a452b144575: 166 plays on 53 stories never changed screen, and the rule saw none of them.
    with context("whose story's scenarios set off no interaction at all"):
        with it("should report each scenario on its own, carrying the When no interaction carries"):
            expect(_found({})).to(equal([
                "Screen 'Cart' shows Add Line To Cart › Add the first line, whose When sets off no interaction that keeps a state: "
                "the Customer adds a line. Give each When an interaction that carries out its When→Then pair and keeps where the "
                "screen is (screen.new_interaction or control.new_interaction), or the screen stays as it was at every step.",
                "Screen 'Cart' shows Add Line To Cart › Add one more line, whose When sets off no interaction that keeps a state: "
                "the Customer adds one more line. Give each When an interaction that carries out its When→Then pair and keeps "
                "where the screen is (screen.new_interaction or control.new_interaction), or the screen stays as it was at every step."]))

    with context("whose second scenario's interaction keeps a state whose act is 'none'"):
        with it("should name the When, as an act of 'none' leaves the screen as it was"):
            found = _found({"Add the first line": {"lines": 1}, "Add one more line": {"act": "none"}})
            expect(found).to(have_len(1))
            expect(found[0]).to(contain("Add Line To Cart › Add one more line, whose When sets off no interaction that keeps a state: "
                                        "the Customer adds one more line (its interaction's act is 'none')"))

    with context("on the graph a restarted server or a worker build opens from its save, holding plain nodes"):
        with before.all:
            written = {canvas.UX_MAP: canvas.paired_ux_map_json({"Add the first line": {"lines": 1}})}
            self.found_on_save = canvas.CanvasExample(written).violations_on_its_save(EveryScenarioHasAState())

        with it("should still reach the shown story's scenarios through the graph's links and name the When no interaction carries"):
            expect(self.found_on_save).to(have_len(1))
            expect(self.found_on_save[0]).to(contain("Add Line To Cart › Add one more line"))


def _in_scope(shown: str = "", scope: str = canvas.SCOPE, saved: bool = False) -> list[str]:
    example = canvas.CanvasExample({canvas.UX_MAP: canvas.scoped_ux_map_json(shown, scope)})
    rule = EveryScenarioInScopeReachesAScreen()
    return example.violations_on_its_save(rule) if saved else example.violations(rule)


_UNSHOWN = ["The canvas's scope holds Add Line To Cart › {0} (choose-lines/choose-lines/add-line-to-cart/{1}), which shows on no "
            "screen, so the story explorer plays it on none: show it, or its story, on the screen that carries it out."]


def _unshown(*scenarios: str) -> list[str]:
    return [_UNSHOWN[0].format(scenario, scenario.lower().replace(" ", "-")) for scenario in scenarios]


# Card 1a452b144575: 8 scenarios the canvas lists, such as Decouple UIs › Refactor Kanban Board, showed on no screen.
with description("a UX map checked against the every-scenario-in-scope-reaches-a-screen rule"):
    with context("whose scope reaches a story no screen shows"):
        with it("should name each of its scenarios by its path"):
            expect(_in_scope()).to(equal(_unshown(*canvas.SCENARIOS)))

    with context("whose screen shows the story"):
        with it("should pass"):
            expect(_in_scope("story")).to(equal([]))

    with context("whose screen shows one scenario of the story"):
        with it("should pass, leaving the story's other scenario to every-scenario-of-a-shown-story-reaches-a-screen"):
            expect(_in_scope("scenario")).to(equal([]))

    with context("whose scope links nothing"):
        with it("should pass, as the canvas draws no story then"):
            expect(_in_scope(scope="")).to(equal([]))

    with context("whose scope links a path that names nothing"):
        with it("should say the scope reaches nothing"):
            expect(_in_scope(scope="[Gone](#gone)")[0]).to(contain("The UX map's scope links #gone, which names no epic and no increment"))

    with context("on the graph opened from its save, holding plain nodes"):
        with before.all:
            self.in_scope_on_save = _in_scope(saved=True)

        with it("should name each scenario of the story no screen shows"):
            expect(self.in_scope_on_save).to(equal(_unshown(*canvas.SCENARIOS)))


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


# Card b5f1327aa861, fix-plan step 12 (a): the guidance page was split into a screen for each story and step, though "a
# screen is not a page, it is a unique combination of views". Each region links its view component by its path, and
# screens are compared by the views linked, never by the regions' names.
def _combined(screens: dict, files: dict | None = None) -> list[str]:
    written = {**canvas.VIEW_FILES, canvas.UX_MAP: canvas.viewed_ux_map_json(screens), **(files or {})}
    return canvas.CanvasExample(written).violations(ScreenIsACombinationOfViews())


_LINES = "views/LinesView.dc.html"
_TOTAL = "views/TotalView.dc.html"


with description("a screen checked against the screen-is-a-combination-of-views rule"):
    with context("on a map no region of which links a view, as at the ia fidelity"):
        with it("should pass"):
            expect(_combined({"Cart": {"Lines": ""}, "Cart Totals": {"Lines": ""}})).to(equal([]))

    with context("whose regions draw the same views as an earlier screen's, under other region names"):
        with it("should name the earlier screen it repeats"):
            found = _combined({"Cart": {"Lines": _LINES, "Total": _TOTAL}, "Cart Totals": {"Rows": _LINES, "Sum": _TOTAL}})
            expect(found).to(equal([f"Screen 'Cart Totals' draws the same views as screen 'Cart' ({_LINES}, {_TOTAL}): it is that screen at "
                                    "another step, so keep its steps as states on the interactions of that screen and take this screen out."]))

    with context("whose regions bear an earlier screen's region names but draw other views"):
        with it("should pass, as screens are compared by their views"):
            expect(_combined({"Cart": {"Lines": _LINES, "Total": _TOTAL}, "Cart Totals": {"Lines": _LINES, "Total": _LINES}})).to(equal([]))

    with context("with a region that links no view on a map whose other regions link theirs"):
        with it("should name the region"):
            found = _combined({"Cart": {"Lines": _LINES, "Total": ""}})
            expect(found).to(equal(["Screen 'Cart' has regions that link no view: Total; link each one's view component by its path from "
                                    "the UX map's folder (region.edit_field view)."]))

    with context("with a region whose view names no file"):
        with it("should name the region and the view it links"):
            found = _combined({"Cart": {"Lines": "views/GoneView.dc.html"}})
            expect(found[0]).to(contain("Region 'Lines' of screen 'Cart' links the view 'views/GoneView.dc.html', which names no file"))

    # Card e2fc71b7fec8: five screens of the canvas had no regions, so the rule had no views to compare them by.
    with context("with no regions on a map whose other screens' regions link their views"):
        with it("should ask for the regions that draw its views"):
            found = _combined({"Cart": {"Lines": _LINES}, "Checkout": {}})
            expect(found).to(equal(["Screen 'Checkout' has no regions, so it draws no views: add a region for each view it draws "
                                    "(screen.new_region) and link each one's view component by its path from the UX map's folder "
                                    "(region.edit_field view)."]))


# Card b5f1327aa861, fix-plan step 12 (c): the page "completely ignores the abd-branding design system". The UX map names
# its theme's design tokens (theme_tokens), and each screen's colours are checked against them; no tokens, no check.
def _coloured(screen: str, ux_map: str | None = None, tokens: str | None = canvas.TOKENS_TEXT, explorer: str | None = None) -> list[str]:
    written = {canvas.UX_MAP: ux_map or canvas.themed_ux_map_json(), canvas.THEME_TOKENS: tokens, canvas.SCREEN_ARTBOARD: screen,
               **({canvas.EXPLORER_PAGE: explorer} if explorer else {})}
    return canvas.CanvasExample(written).violations(ColoursFromTheTheme())


with description("the colours a stylesheet or a screen's markup writes"):
    with it("should read one colour however it is written"):
        expect(colours_in("color: #e5531a; border: 1px solid #E5531A; background: rgba(229, 83, 26, 0.5); fill: #fff")).to(
            equal(["E5531A", "FFFFFF"]))


with description("a canvas checked against the colours-from-the-theme rule"):
    with context("whose UX map names no theme tokens"):
        with it("should pass, holding the screens to no colours"):
            expect(_coloured(canvas.STRAY_COLOURED_SCREEN, ux_map=canvas.ux_map_json())).to(equal([]))

    with context("whose screen draws with a colour the tokens hold, written another way"):
        with it("should pass"):
            expect(_coloured(canvas.TOKEN_COLOURED_SCREEN)).to(equal([]))

    with context("whose screen draws with a colour the tokens do not hold"):
        with it("should name the screen's artboard and the colour"):
            expect(_coloured(canvas.STRAY_COLOURED_SCREEN)).to(equal([
                "screens/cart.dc.html draws with colours the theme's tokens (brand.css) do not hold: #4D96FF; draw it with the "
                "tokens' colours, through their variables."]))

    # Card e2fc71b7fec8: most colours the canvas was reported for were the practices' own, which mark each practice's
    # nodes as a session board marks its chips.
    with context("whose screen draws with the colour a practice declares"):
        with it("should pass"):
            expect(_coloured(canvas.PRACTICE_COLOURED_SCREEN)).to(equal([]))

    with context("whose story explorer draws with a colour the tokens do not hold"):
        with it("should name the explorer's page too"):
            found = _coloured(canvas.TOKEN_COLOURED_SCREEN, explorer=canvas.STRAY_COLOURED_EXPLORER)
            expect(found).to(equal([
                "screens/explorer.dc.html draws with colours the theme's tokens (brand.css) do not hold: #4D96FF; draw it with the "
                "tokens' colours, through their variables."]))

    with context("whose UX map names tokens that are no file"):
        with it("should say no screen's colours are checked"):
            found = _coloured(canvas.STRAY_COLOURED_SCREEN, tokens=None)
            expect(found[0]).to(contain("theme_tokens names 'brand.css', which is no file in the map's folder"))


# Card e2fc71b7fec8: seven screens of the canvas held interactions of one name, written before new_interaction refused
# a name taken, and a tool that names an interaction by its name cannot tell which of them it means.
with description("a screen checked against the interaction-names-are-unique rule"):
    with context("whose interactions each have a name of their own"):
        with it("should pass"):
            written = {canvas.UX_MAP: canvas.paired_ux_map_json(_BOTH_KEPT)}
            expect(canvas.CanvasExample(written).violations(InteractionNamesAreUnique())).to(equal([]))

    with context("with two interactions of one name"):
        with it("should name the name and how many share it"):
            written = {canvas.UX_MAP: canvas.same_named_interactions_json()}
            expect(canvas.CanvasExample(written).violations(InteractionNamesAreUnique())).to(equal([
                "Screen 'Cart' has 2 interactions called 'Add the first line, the line added': take each out by the path of the "
                "When that sets it off (screen.remove_interaction) and put it back under a name of its own (screen.new_interaction), "
                "since a tool that names an interaction by its name cannot tell which is meant."]))
