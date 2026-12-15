"""The walk of a story canvas's screens: each screen the explorer plays, rendered in Node at the step before its
scenario's first Then and at its last Then, with the values each step names found or left out. Heavy: runs Node."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.claude_design.fixture_screen import FixtureScreen, ScenarioSource
from cdd_guidance.practices.ux.model.claude_design.screen_walk import STILL, UNCHANGING, StoryCanvasWalk
from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.nodes import Interaction, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import linked, path_of
from harness.design_canvas.versions import CanvasVersions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A component the screen imports from the global scope, as a design system's bundle defines one: it uses hooks.
_SHOP_JS = """
window.Shop = {
  LineRow: function (props) {
    const opened = React.useState(false)[0];
    const id = React.useId();
    return React.createElement('div', { id: id, 'aria-label': 'Line ' + props.plan }, props.plan + ' ' + props.price + (opened ? ' open' : ''));
  }
};
"""

# A screen that follows the explorer: it reads the scenario and the step, and shows the Then state at a Then.
_FOLLOWS = """class Component extends DCLogic {
  scenarioStates() { return {"Add one more line": {"given": {"lines": [{"plan": "Atlas", "price": 193}]}, "then": {"lines": [{"plan": "Atlas", "price": 193}, {"plan": "Ace", "price": 153}]}}}; }
  renderVals() {
    const scenario = this.scenarioStates()[this.props.scenario || ''];
    const atThen = /(^|\\n)\\s*Then\\b/.test(this.props.step || '');
    const state = scenario ? (atThen ? scenario.then : scenario.given) : { lines: [] };
    const total = state.lines.reduce((sum, line) => sum + line.price, 0);
    return { lines: state.lines.map((line) => ({ plan: line.plan, price: '$' + line.price + '/mo' })), total: '$' + total + '/mo' };
  }
}"""

# The same screen frozen at one state: it ignores the scenario and the step the explorer hands it.
_FROZEN = """class Component extends DCLogic {
  renderVals() { return { lines: [{ plan: 'Atlas', price: '$193/mo' }], total: '$193/mo' }; }
}"""

_BROKEN = """class Component extends DCLogic {
  renderVals() { return { lines: Missing.lines, total: '' }; }
}"""


# A screen whose fixtures bundle could not load its story, as the LERN bundle warns when a story has no shared story.
_WARNS = """class Component extends DCLogic {
  renderVals() {
    console.warn('Canvas fixtures: story "Add Line To Cart" not loaded', new Error('Story registry: unknown story "Add Line To Cart"'));
    return { lines: [], total: '' };
  }
}"""

# A screen with a state for each step group of a scenario with two When→Then pairs, picked by the group's position:
# where the first pair leaves the cart, then where the second does.
_FOLLOWS_EACH_GROUP = """class Component extends DCLogic {
  scenarioStates() { return {"Add a line, then remove one": [
    {"lines": [{"plan": "Atlas", "price": 193}]},
    {"lines": [{"plan": "Atlas", "price": 193}, {"plan": "Ace", "price": 153}]},
    {"lines": [{"plan": "Ace", "price": 153}]}]}; }
  renderVals() {
    const states = this.scenarioStates()[this.props.scenario || ''] || [{ lines: [] }];
    const state = states[Math.min(Number(this.props.stepIndex) || 0, states.length - 1)];
    const total = state.lines.reduce((sum, line) => sum + line.price, 0);
    return { lines: state.lines.map((line) => ({ plan: line.plan, price: '$' + line.price + '/mo' })), total: '$' + total + '/mo' };
  }
}"""

# The same screen knowing only a before and an after: every Then shows the last outcome.
_BEFORE_AND_AFTER_ONLY = """class Component extends DCLogic {
  renderVals() {
    const atThen = /(^|\\n)\\s*Then\\b/.test(this.props.step || '');
    const lines = atThen ? [{ plan: 'Ace', price: '$153/mo' }] : [{ plan: 'Atlas', price: '$193/mo' }];
    return { lines: lines, total: atThen ? '$153/mo' : '$193/mo' };
  }
}"""


# The path of the epics the spec's stories are under.
_LINE_EPICS = "choose-lines/choose-lines"

def _artboard(logic: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Cart</title>
<script src="./support.js"></script>
<script src="../shop.js"></script>
</head>
<body>
<x-dc>
<helmet><style>body{{margin:0}}</style></helmet>
<div class="cart">
<h1>Your cart</h1>
<sc-for list="{{{{lines}}}}" as="line"><x-import component-from-global-scope="Shop.LineRow" plan="{{{{line.plan}}}}" price="{{{{line.price}}}}"></x-import></sc-for>
<p>Total {{{{total}}}}</p>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"story":{{"editor":null}},"scenario":{{"editor":null}},"step":{{"editor":null}},"go":{{"editor":null}}}}'>
{logic}
</script>
</body>
</html>
"""


def _story_map() -> StoryMap:
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("Add one more line", 1)
    given = Step('the Customer has a cart with one "Atlas" line at $193/mo', StepType.GIVEN, 1)
    given.keyword = "Given"
    when = Step("the Customer adds one more line", StepType.WHEN, 2)
    when.keyword = "When"
    then = Step('the cart holds "Atlas" and "Ace"', StepType.THEN, 3)
    then.keyword = "Then"
    then.continue_with("And", "the total is $346/mo")
    scenario.steps.extend([given, when, then])
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _step(text: str, step_type: StepType, order: int) -> Step:
    step = Step(text, step_type, order)
    step.keyword = step_type.name.title()
    return step


def _two_actions_map() -> StoryMap:
    """A scenario with two actions, each with its outcome: Given, When, Then, When, Then."""
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("Add a line, then remove one", 1)
    scenario.steps.extend([_step('the Customer has a cart with one "Atlas" line', StepType.GIVEN, 1),
                           _step('the Customer adds a line', StepType.WHEN, 2),
                           _step('the cart holds "Atlas" and "Ace" at $346/mo', StepType.THEN, 3),
                           _step('the Customer removes a line', StepType.WHEN, 4),
                           _step('the cart holds only "Ace" at $153/mo', StepType.THEN, 5)])
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _ux_map(scenario: str = "", *pairs: tuple) -> UxMap:
    """The Cart screen showing Add Line To Cart and carrying out each of pairs of scenario (``Story › Scenario``), each
    pair its When and its Then, each a step's words and its place in the scenario, through an interaction of its own.
    With no pairs the screen carries out none, so the explorer derives the scenario's groups for it."""
    screen = Screen("Cart", 1)
    screen.prototype = "screens/cart.dc.html"
    screen.show_story(linked(_LINE_EPICS, "Add Line To Cart"))
    for (when, when_place), (then, then_place) in pairs:
        interaction = Interaction(f"carry out {when}", len(screen.interactions))
        interaction.pair_with(linked(_LINE_EPICS, f"{scenario} › {when}", when_place), [linked(_LINE_EPICS, f"{scenario} › {then}", then_place)])
        screen.append_interaction(interaction)
    ux_map = UxMap.create()
    ux_map.append_screen(screen)
    return ux_map


def _two_actions_ux_map() -> UxMap:
    """The screen carries out both When→Then pairs, so each pair is a step group ending on its Then: the Given, the
    first When and its Then; then the second When and its Then."""
    return _ux_map("Add Line To Cart › Add a line, then remove one",
                   (("the Customer adds a line", 2), ('the cart holds "Atlas" and "Ace" at $346/mo', 3)),
                   (("the Customer removes a line", 4), ('the cart holds only "Ace" at $153/mo', 5)))


def _named_after_its_value_map() -> StoryMap:
    """A scenario named after the plan its steps quote, as scenarios often are: "Add the Ace line"."""
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("Add the Ace line", 1)
    scenario.steps.extend([_step("the Customer has an empty cart", StepType.GIVEN, 1),
                           _step("the Customer adds a line", StepType.WHEN, 2),
                           _step('the cart holds "Ace"', StepType.THEN, 3)])
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


# The identities the fixtures bundle knows Add Line To Cart and its one scenario with a fixture by.
_ADD_LINE = path_of(_LINE_EPICS, "Add Line To Cart")
_ACE_LINE = path_of(_LINE_EPICS, "Add Line To Cart › Add the Ace line")
# A fixtures bundle holding a fixture for the one scenario "Add the Ace line"; loading any other is refused, as the
# LERN bundle refuses a scenario its shared story does not hold.
_FIXTURES_JS = """
window.CanvasFixtures = {
  scenarios: function (story) { return [{ id: 'ACE', name: 'Add the Ace line', row: -1 }]; },
  actions: function () { return 1; },
  pasteFor: function () { return null; },
  load: function (story, scenario) {
    if (scenario === 'ACE') return Promise.resolve({});
    return Promise.reject(new Error('Canvas fixtures: no scenario ' + scenario + ' in story ' + story));
  }
};
""".replace("ACE", _ACE_LINE)
_WITH_FIXTURES = '<script src="../fixtures.js"></script>'


def _fixture_screen(scenario: str = "Add the Ace line", head: str = _WITH_FIXTURES) -> str:
    """A fixture screen that never draws a line, opening on scenario: only its fixture bar names the scenario."""
    return FixtureScreen(title="Cart", head=head, root_class="cart", body="<h1>Your cart</h1>",
                         source=ScenarioSource("Add Line To Cart", _ADD_LINE, scenario, "/cart"),
                         own_methods="fromFixture() { return {}; }\n", vals="").html


def _one_scenario_map(name: str) -> StoryMap:
    """The story Add Line To Cart holding one scenario, called name, that quotes no value."""
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario(name, 1)
    scenario.steps.extend([_step("the Customer has an empty cart", StepType.GIVEN, 1),
                           _step("the Customer views the cart", StepType.WHEN, 2),
                           _step("the cart shows no lines", StepType.THEN, 3)])
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _walk(root: Path, logic: str, story_map: StoryMap = None, ux_map: UxMap = None, beside: dict = None, artboard: str = None):
    story_map = story_map or _story_map()
    version = CanvasVersions(root).start_next()
    project = version.folder / "project"
    # The walk is handed the story map drawn from the graph, as a render hands it, whose scenarios carry their nodes' ids.
    drawn = GraphCanvas.of(story_map, ux_map or _ux_map()).canvas()
    for name, text in drawn.files().items():
        (version.folder / name).parent.mkdir(parents=True, exist_ok=True)
        (version.folder / name).write_text(text, encoding="utf-8")
    (project / "shop.js").write_text(_SHOP_JS, encoding="utf-8")
    (project / "fixtures.js").write_text(_FIXTURES_JS, encoding="utf-8")
    (project / "screens" / "cart.dc.html").write_text(artboard or _artboard(logic), encoding="utf-8")
    return StoryCanvasWalk(version).walk(drawn, beside)


with description("a walk of a story canvas's screens") as self:
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name) / "design-canvas"

    with after.each:
        self.folder.cleanup()

    with context("whose screen follows the scenario and the step the explorer hands it"):
        with before.each:
            self.report = _walk(self.root, _FOLLOWS)

        with it("should find every value the steps name"):
            expect(self.report.misses).to(equal([]))

        with it("should report each step it walked with the values it found"):
            expect(self.report.markdown()).to(contain('| Add Line To Cart › Add one more line | cart | Then the cart holds "Atlas" and "Ace" | "Atlas", "Ace" |  |'))

    with context("whose screen is frozen at one state"):
        with it("should name each value of the Then that the screen leaves out"):
            expect(_walk(self.root, _FROZEN).misses[:2]).to(equal(['Add Line To Cart › Add one more line › "Ace"', "Add Line To Cart › Add one more line › $346"]))

        # Card 1a452b144575: a scenario of one action whose screen never changed was never reported.
        with it("should name the play as the same at every step, though its only action opens the screen"):
            expect(_walk(self.root, _FROZEN).misses[2:]).to(equal(["Add Line To Cart › Add one more line › (screen is the same at every step)"]))

        with it("should name a play of two actions once, as the same at every step, not each action"):
            report = _walk(self.root, _FROZEN, _two_actions_map(), _two_actions_ux_map())
            expect([miss for miss in report.misses if STILL in miss or UNCHANGING in miss]).to(
                equal(["Add Line To Cart › Add a line, then remove one › (screen is the same at every step)"]))

    with context("whose scenario has two actions, each with its outcome"):
        with it("should find every value, and a change after each action, when the screen shows a state for each step group"):
            expect(_walk(self.root, _FOLLOWS_EACH_GROUP, _two_actions_map(), _two_actions_ux_map()).misses).to(equal([]))

        with it("should name the first outcome's values when the screen knows only a before and an after"):
            report = _walk(self.root, _BEFORE_AND_AFTER_ONLY, _two_actions_map(), _two_actions_ux_map())
            expect(report.misses).to(equal(['Add Line To Cart › Add a line, then remove one › "Atlas"',
                                            "Add Line To Cart › Add a line, then remove one › $346",
                                            "Add Line To Cart › Add a line, then remove one › (screen stays as it was after): When the Customer removes a line"]))

    with context("whose fixture bar lists a scenario named after a value its screen never draws"):
        with it("should name the value as left out, since the bar is the canvas's control and not the screen"):
            report = _walk(self.root, "", _named_after_its_value_map(), artboard=_fixture_screen())
            expect(report.misses[:1]).to(equal(['Add Line To Cart › Add the Ace line › "Ace"']))

    with context("whose scenario the fixtures bundle holds no fixture for"):
        with before.each:
            self.report = _walk(self.root, "", _one_scenario_map("View an empty cart"), artboard=_fixture_screen("View an empty cart"))

        with it("should name the scenario's screen as not drawn, though its steps quote no value"):
            expect(self.report.misses).to(equal(["Add Line To Cart › View an empty cart › (screen did not render)"]))

        with it("should say in the report that the bundle could not load the scenario"):
            expect(self.report.markdown()).to(contain(f'no scenario {path_of(_LINE_EPICS, "Add Line To Cart › View an empty cart")} in story {_ADD_LINE}'))

        with it("should keep the failure among the warnings"):
            expect(self.report.warnings[0]).to(contain('Add Line To Cart › View an empty cart'))

    with context("whose screen finds no fixtures bundle at all"):
        with it("should name the scenario's screen as not drawn"):
            report = _walk(self.root, "", _one_scenario_map("Add the Ace line"), artboard=_fixture_screen(head=""))
            expect(report.misses).to(equal(["Add Line To Cart › Add the Ace line › (screen did not render)"]))

    with context("whose screen warns while it renders"):
        with it("should keep the warning, naming why the screen draws no data"):
            report = _walk(self.root, _WARNS)
            expect(report.warnings).to(equal(['Canvas fixtures: story "Add Line To Cart" not loaded Error: Story registry: unknown story "Add Line To Cart"']))

    with context("whose screen fails to render"):
        with before.each:
            self.report = _walk(self.root, _BROKEN)

        with it("should name the screen as left out"):
            expect(self.report.misses).to(equal(["Add Line To Cart › Add one more line › (screen did not render)"]))

        with it("should say why in the report"):
            expect(self.report.markdown()).to(contain("Missing is not defined"))


with description("a walk of a production view beside the prototype it stands in for") as self:
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name) / "design-canvas"

    with after.each:
        self.folder.cleanup()

    with context("where the prototype shows the same text"):
        with it("should report no difference"):
            expect(_walk(self.root, _FOLLOWS, beside={"cart": _artboard(_FOLLOWS)}).differences).to(equal([]))

    with context("where the prototype shows other text at a step"):
        with before.each:
            self.report = _walk(self.root, _FOLLOWS, beside={"cart": _artboard(_FROZEN)})

        with it("should name the screen and the step, with the text only each shows"):
            first = self.report.differences[0]
            expect((len(self.report.differences), first.screen, first.step, first.only_in_production, first.only_in_prototype)).to(
                equal((1, "cart", "And the total is $346/mo", ("Line Ace", "Ace $153/mo", "Total $346/mo"), ("Total $193/mo",))))

        with it("should list it in walk.md"):
            expect(self.report.markdown()).to(contain("Production views beside the prototype they stand in for"))

        with it("should leave no prototype artboard in the canvas"):
            expect(list((self.root / "version-1" / "project" / "screens").glob("*.beside.dc.html"))).to(equal([]))
