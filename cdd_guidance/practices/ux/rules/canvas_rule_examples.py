"""Spec support: the story canvas rules on a UX map whose screens are ported to a design canvas beside it, read from
files the way a live load reads a working copy: a story map with one story of two scenarios, the UX map at
``ux/ux.json`` with one Cart screen that shows the story, and the canvas version at ``ux/design-canvas/version-1``."""

from __future__ import annotations

import json
from typing import Optional

from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import RuleFixture
from harness.annotations.name import Name

from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Interaction, Region, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.ux import Ux

# The story file sits at its sub-epic's path on the story map, which joins the two.
_STORY_MAP = "# (E) Choose Lines\n## (E) Choose Lines\n### (S) Customer --> Add Line To Cart\n"
_STORY_FILE = "story_tests/choose-lines/choose-lines/choose_lines_story.test.md"
# The path of Add Line To Cart on the story map, which a screen's link names.
_ADD_LINE = "choose-lines/choose-lines/add-line-to-cart"
_STORIES = (
    "# Sub-epic: Choose Lines\n\n## Story: Add Line To Cart\n\n"
    "#### Scenario: Add the first line\n\n*Given* the Customer has an empty cart\n*When* the Customer adds a line\n"
    "*Then* the cart holds one line\n\n"
    "#### Scenario: Add one more line\n\n*Given* the Customer has a cart with one line\n*When* the Customer adds one more line\n"
    "*Then* the cart holds two lines\n"
)
SCENARIOS = ("Add the first line", "Add one more line")
CANVAS_PROJECT = "ux/design-canvas/version-1/project"
SCREEN_ARTBOARD = f"{CANVAS_PROJECT}/screens/cart.dc.html"
EXPLORER_PAGE = f"{CANVAS_PROJECT}/screens/explorer.dc.html"
UX_MAP = "ux/ux.json"
_FOLLOWING_PROPS = '{"story":{"editor":null},"scenario":{"editor":null},"step":{"editor":null},"go":{"editor":null}}'


def artboard(template: str, logic: str, props: str = _FOLLOWING_PROPS) -> str:
    """A screen artboard as a story canvas holds it: its x-dc template and its DCLogic."""
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<title>Cart</title>\n<script src="./support.js"></script>\n</head>\n<body>\n'
            f"<x-dc>\n<helmet><style>body{{margin:0}}</style></helmet>\n{template}\n</x-dc>\n"
            f"<script type=\"text/x-dc\" data-dc-script data-props='{props}'>\n{logic}\n</script>\n</body>\n</html>\n")


_CART = '<div class="cart"><dc-import name="shop" lines="{{shown.lines}}"></dc-import></div>'
# A screen that follows the explorer: a state for each scenario, the Then state at a Then.
FOLLOWING_SCREEN = artboard(_CART, r"""class Component extends DCLogic {
  scenarioStates() { return {"Add the first line": {"given": {"lines": 0}, "then": {"lines": 1}}, "Add one more line": {"given": {"lines": 1}, "then": {"lines": 2}}}; }
  renderVals() {
    const scenario = this.scenarioStates()[this.props.scenario || ''];
    const atThen = /(^|\n)\s*Then\b/.test(this.props.step || '');
    return { shown: scenario ? (atThen ? scenario.then : scenario.given) : { lines: 0 } };
  }
}""")
# A screen frozen at one state per story: it never reads the scenario or the step the explorer hands it.
FROZEN_SCREEN = artboard(_CART, "class Component extends DCLogic {\n  renderVals() { return { shown: { lines: 3 } }; }\n}",
                         '{"story":{"editor":null},"scenario":{"editor":null},"go":{"editor":null}}')
# A screenshot standing in for the screen.
SCREENSHOT_SCREEN = artboard('<div style="width: 100%"><img src="../shots/cart.png" alt="Cart"></div>',
                             "class Component extends DCLogic {\n  renderVals() { return {}; }\n}")


def explorer_page(*scenarios: str) -> str:
    """An explorer page listing Add Line To Cart with scenarios, each playing the cart screen."""
    listed = [{"n": name, "b": False, "p": "cart", "t": [], "f": ""} for name in scenarios]
    tree = [{"n": "Choose Lines", "e": [], "s": [{"n": "Add Line To Cart", "f": "", "c": listed}]}]
    return f'<x-dc></x-dc>\n<script type="text/x-dc" data-dc-script>\nclass Component extends DCLogic {{\ntree() {{\nreturn {json.dumps(tree)};\n}}\n}}\n</script>\n'



# The story explorer's page, drawn with a colour neither the theme's tokens nor any practice holds.
STRAY_COLOURED_EXPLORER = explorer_page().replace("<x-dc></x-dc>", '<x-dc style="color: #4D96FF"></x-dc>', 1)

def ux_map_json(prototype: str = "screens/cart.dc.html", image: str = "shots/cart.png", scenario: str = "",
                position_settings: tuple = ()) -> str:
    """The UX map: one Cart screen, ported to prototype, with image as its screenshot, that shows Add Line To Cart, or
    only its scenario when one is named; it keeps position_settings as positions though they hold text."""
    screen = Screen("Cart", 1)
    screen.prototype = prototype
    screen.image = image
    if scenario:
        screen.show_scenario(f"[Add Line To Cart › {scenario}](#{_ADD_LINE}/{Name(scenario).kebab})")
    else:
        screen.show_story(f"[Add Line To Cart](#{_ADD_LINE})")
    ux_map = UxMap.create(name="shop")
    ux_map.position_settings = list(position_settings)
    ux_map.append_screen(screen)
    return JsonUxMap.create().copy_of(ux_map).save()


def paired_ux_map_json(states: dict, shown_scenario: str = "") -> str:
    """The UX map with the Cart screen showing Add Line To Cart, or only shown_scenario when one is named, and for each
    scenario named in states an interaction on the screen carrying out that scenario's When→Then pair (its When, step 2,
    answered by its Then, step 3), each step linked by its path, keeping the state states gives it (None keeps none)."""
    screen = Screen("Cart", 1)
    screen.prototype = "screens/cart.dc.html"
    if shown_scenario:
        screen.show_scenario(f"[Add Line To Cart › {shown_scenario}](#{_ADD_LINE}/{Name(shown_scenario).kebab})")
    else:
        screen.show_story(f"[Add Line To Cart](#{_ADD_LINE})")
    for order, (scenario, state) in enumerate(states.items(), start=1):
        path = f"{_ADD_LINE}/{Name(scenario).kebab}"
        interaction = Interaction(f"{scenario}, the line added", order)
        interaction.pair_with(f"[Add Line To Cart › {scenario} › the line added](#{path}/step-2)",
                              [f"[Add Line To Cart › {scenario} › the cart shows it](#{path}/step-3)"])
        interaction.state = state
        screen.append_interaction(interaction)
    ux_map = UxMap.create(name="shop")
    ux_map.append_screen(screen)
    return JsonUxMap.create().copy_of(ux_map).save()


# The view components a screen's regions draw, kept in a folder beside the UX map as the guidance page's are.
LINES_VIEW = "ux/views/LinesView.dc.html"
TOTAL_VIEW = "ux/views/TotalView.dc.html"
VIEW_FILES = {LINES_VIEW: "<x-dc><div>view</div></x-dc>\n", TOTAL_VIEW: "<x-dc><div>view</div></x-dc>\n"}


def viewed_ux_map_json(screens: dict) -> str:
    """The UX map with a screen for each name in screens, each with a region for each of its region names, linking the
    view its value names by its path from the UX map's folder (an empty one links none)."""
    ux_map = UxMap.create(name="shop")
    for order, (name, regions) in enumerate(screens.items(), start=1):
        screen = Screen(name, order)
        for region_order, (region_name, view) in enumerate(regions.items(), start=1):
            region = Region(region_name, region_order)
            region.view = view
            screen.append_region(region)
        ux_map.append_screen(screen)
    return JsonUxMap.create().copy_of(ux_map).save()


# The theme's design tokens, in a stylesheet beside the UX map, and a screen drawn with one of their colours or with
# one they do not hold.
THEME_TOKENS = "ux/brand.css"
TOKENS_TEXT = ":root {\n  --accent: #E5531A;\n  --text: #111113;\n}\n"
TOKEN_COLOURED_SCREEN = artboard('<div class="cart" style="color: #e5531a"><dc-import name="shop" lines="{{shown.lines}}"></dc-import></div>',
                                 "class Component extends DCLogic {\n  renderVals() { return { shown: { lines: 0 } }; }\n}")
STRAY_COLOURED_SCREEN = artboard('<div class="cart" style="color: #4D96FF"><dc-import name="shop" lines="{{shown.lines}}"></dc-import></div>',
                                 "class Component extends DCLogic {\n  renderVals() { return { shown: { lines: 0 } }; }\n}")
# A screen drawn with the colour the Stories practice declares, which a session board draws its chips in.
PRACTICE_COLOURED_SCREEN = artboard('<div class="cart" style="color: #6bcb77"><dc-import name="shop" lines="{{shown.lines}}"></dc-import></div>',
                                    "class Component extends DCLogic {\n  renderVals() { return { shown: { lines: 0 } }; }\n}")


def themed_ux_map_json(tokens: str = "brand.css") -> str:
    """The UX map, naming tokens, from the map's folder, as the stylesheet of its theme's design tokens."""
    document = json.loads(ux_map_json())
    document["theme_tokens"] = tokens
    return json.dumps(document, indent=2) + "\n"


def answered_by_a_given_json() -> str:
    """The UX map whose one interaction pairs the first scenario's When with its Given (step 1), which answers no When,
    so its pair is no When→Then pair."""
    whole = paired_ux_map_json({"Add the first line": {"lines": 1}})
    return whole.replace("add-the-first-line/step-3", "add-the-first-line/step-1")


def same_named_interactions_json() -> str:
    """The UX map whose Cart screen holds two interactions of one name, each carrying out its own scenario's pair."""
    both = paired_ux_map_json({"Add the first line": {"lines": 1}, "Add one more line": {"lines": 2}})
    return both.replace('"name": "Add one more line, the line added"', '"name": "Add the first line, the line added"')


def stale_shown_link_json() -> str:
    """The UX map whose Cart screen shows the first scenario on an old path, as a rename left it."""
    shown = paired_ux_map_json({"Add the first line": {"lines": 1}}, "Add the first line")
    return shown.replace(f"#{_ADD_LINE}/add-the-first-line)", f"#{_ADD_LINE}/add-a-first-line)")


SCOPE = "[Choose Lines](#choose-lines)"


def scoped_ux_map_json(shown: str = "", scope: str = SCOPE) -> str:
    """The UX map whose scope links scope, the epic of Add Line To Cart by its path, with one Cart screen that shows
    the story when shown is "story", only its first scenario when shown is "scenario", and nothing else otherwise."""
    if shown == "story":
        document = json.loads(paired_ux_map_json({}))
    elif shown == "scenario":
        document = json.loads(paired_ux_map_json({}, SCENARIOS[0]))
    else:
        document = json.loads(viewed_ux_map_json({"Cart": {}}))
    document["scope"] = scope
    return json.dumps(document, indent=2) + "\n"


def step_served_alone_json() -> str:
    """The UX map whose Cart screen still links the first scenario's When on its own, in an old record's step_keys."""
    document = json.loads(paired_ux_map_json({"Add the first line": {"lines": 1}}))
    document["screens"][0]["step_keys"] = [f"[Add Line To Cart › Add the first line › the line added](#{_ADD_LINE}/add-the-first-line/step-2)"]
    return json.dumps(document, indent=2) + "\n"


class CanvasExample:
    """The story map, the UX map, and the canvas, with files set over the defaults (a file set to None is left out),
    read by a live load of the UX practice beside Stories."""

    def __init__(self, files: dict[str, Optional[str]]) -> None:
        written = {"story-map.md": _STORY_MAP, _STORY_FILE: _STORIES, UX_MAP: ux_map_json(), EXPLORER_PAGE: explorer_page(*SCENARIOS),
                   SCREEN_ARTBOARD: FOLLOWING_SCREEN, **files}
        self.files = {path: text for path, text in written.items() if text is not None}

    def violations(self, rule) -> list[str]:
        """What the rule reports where validate runs it."""
        return RuleFixture(Ux, self.files, beside=(Stories,)).hits(rule)

    def violations_on_its_save(self, rule) -> list[str]:
        """What the rule finds when it checks the graph a restarted server opens from its save, as a worker build
        checks it too: each node a plain node with only its saved facts and edges. The rule checks each node of its
        types afresh, since the save keeps what the live load found."""
        fixture = RuleFixture(Ux, self.files, beside=(Stories,))
        fixture.practice.reading.graph.save_json()
        reopened = Graph()
        reopened.reads.open_saved(fixture.root)
        context = RuleCheckContext(reopened.practices.named("ux"))
        return [finding.message for kind in rule.node_types for node in context.nodes(kind) for finding in rule.check(node, context)]


def stale_step_link_slices() -> tuple[str, str]:
    """The paired UX map kept as the knowledge graph's slice twice: first with its When link written as before edges
    kept their step's place, under an id whose checksum names no step, as a rewording leaves it; then as the graph
    writes it, each link reaching its step."""
    from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

    fixture = RuleFixture(Ux, CanvasExample({UX_MAP: paired_ux_map_json({"Add the first line": {"lines": 1}})}).files, beside=(Stories,))
    held = UxGraphSlice(fixture.practice.reading.graph).of_file(UX_MAP)
    stale = json.loads(json.dumps(held))
    when = next(edge for edge in stale["practices"]["ux"]["edges"] if edge["kind"] == "whenStep")
    when["child"] = f"{when['child'].rsplit(':', 1)[0]}:0"
    when.pop("facts", None)
    return json.dumps(stale, indent=2), json.dumps(held, indent=2)


class CanvasPair:
    """One story canvas rule with the canvas files it flags and the files it passes."""

    def __init__(self, rule, failing: dict[str, Optional[str]], repaired: dict[str, Optional[str]]) -> None:
        self._rule = rule
        self._failing = failing
        self._repaired = repaired

    def check(self) -> None:
        if not CanvasExample(self._failing).violations(self._rule):
            raise AssertionError(f"{self._rule.slug}: expected a finding on the failing canvas, got none")
        found = CanvasExample(self._repaired).violations(self._rule)
        if found:
            raise AssertionError(f"{self._rule.slug}: expected the repaired canvas to pass, got {found!r}")


SCREEN_SOURCES = f"{CANVAS_PROJECT}/screen-sources.json"
COMPONENT_ARTBOARD = f"{CANVAS_PROJECT}/screens/shop.dc.html"


def loading_screen(*links: str) -> str:
    """The cart screen loading each of links from its head."""
    head = "".join(f'<script src="{link}"></script>\n' for link in links)
    return FOLLOWING_SCREEN.replace('<script src="./support.js"></script>\n', f'<script src="./support.js"></script>\n{head}')


def screen_sources(sources: dict) -> str:
    """A screen-sources.json recording, for each path in the project folder, the file it was copied from."""
    return json.dumps({path: {"from": source, "kind": "copy"} for path, source in sources.items()})


def positioned_screen(positions: dict) -> str:
    """The cart screen keeping positions for its scenarios and drawing the shop component."""
    logic = ("class Component extends DCLogic {\npositions() {\nreturn " + json.dumps(positions) + ";\n}\n"
             "renderVals() { return { shown: {} }; }\n}")
    return artboard(_CART, logic)


# A screen that mounts the product's own CartScreen view, which takes its position whole.
_MOUNTED = ('<div class="canvas-mount"><x-import component-from-global-scope="Paradise.CanvasMount" view="CartScreen" '
            'bound="{{ bound }}" repositories="{{ repositories }}" position="{{ position }}" go="{{ go }}"></x-import></div>')


def mounted_screen(positions: dict) -> str:
    """The cart screen mounting the product's CartScreen view, keeping positions for its scenarios."""
    logic = ("class Component extends DCLogic {\npositions() {\nreturn " + json.dumps(positions) + ";\n}\n"
             "renderVals() { return {}; }\n}")
    return artboard(_MOUNTED, logic)


# The shop component, whose data-props offer page as a choice of two and demoCartOpen as true or false.
SHOP_COMPONENT = artboard("<div>shop</div>", "class Component extends DCLogic {\n  renderVals() { return {}; }\n}",
                          '{"page":{"editor":"enum","options":["catalog","cart"]},"demoCartOpen":{"editor":"boolean"},"demoCode":{"editor":"text"}}')
