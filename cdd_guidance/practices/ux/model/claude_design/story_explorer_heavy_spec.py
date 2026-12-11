"""The story explorer as a screen drives it: a screen's go(story, scenario, row, group) moves the explorer to that step
group, each named by path or place, so an action on the screen moves the reader on to the step it leads to. Runs the
rendered explorer's logic in Node."""

import json
import re
import subprocess

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, LINE_CARD, OUTLINE, OUTLINE_PATH, LinkedTermsProject
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.claude_design.story_canvas import NodeLink
from cdd_guidance.practices.ux.model.nodes import Interaction, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import linked, path_of

# The identities the explorer and the fixtures bundle know Add Line To Cart and its scenarios by.
_ADD_LINE = path_of("choose-lines/choose-lines", "Add Line To Cart")
_ONE_MORE = path_of("choose-lines/choose-lines", "Add Line To Cart › Add one more line")
_TWO_ACTIONS = path_of("choose-lines/choose-lines", "Add Line To Cart › Add a line, then remove one")
_CREDENTIALS = path_of("create-account", "Create Credentials")
_INVALID = path_of("create-account", "Create Credentials › Enter Invalid credentials")


# The path of the epics the spec's stories are under.
_LINE_EPICS = "choose-lines/choose-lines"
# The paths of the linked terms project's scenarios an example's label opens.
_SEE_THE_CATALOG = OUTLINE_PATH.replace("pick-a-cart", "see-the-plan-catalog")
_KEEP_THE_CARTS = OUTLINE_PATH.replace("pick-a-cart", "keep-the-carts")

def _rows_of(scenario: str, *names: str) -> str:
    """The fixtures bundle's scenarios(story) for one outline: each row it ran, under the outline's path, by place."""
    return json.dumps([{"id": scenario, "name": name, "row": place} for place, name in enumerate(names)])


# Runs the explorer's Component in Node with a stub DCLogic, calls go with its arguments, and prints the step it shows.
_RUN = """
const code = require('fs').readFileSync(0, 'utf8');
const ctx = { window: { location: { hash: '' }, localStorage: { getItem() { return null; } } }, document: {} };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } }
const Component = new Function('DCLogic', 'window', 'document', code + '; return Component;')(DCLogic, ctx.window, ctx.document);
const explorer = new Component();
JSON.parse(process.argv[1]).forEach((call) => explorer.renderVals().goToStory(...call));
const shown = explorer.renderVals();
console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));
"""


def _opened_from_outside(name: str, at: int) -> str:
    """The start of _RUN's window as the canvas frame shows it once opened from a link at #name: its own address carries
    the canvas page's #page- name, and its navigation entry the address it was opened at, at time at."""
    return ("window: { location: { hash: '#page-7f9f63c84884' }, performance: { getEntriesByType() { return [{ name: "
            f"'https://canvas.frame.example/_f/1/#{name}' }}]; }}, timeOrigin: {at} }},")


def _story_map() -> StoryMap:
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    story.actors.append("Customer")
    scenario = Scenario("Add one more line", 1)
    scenario.steps.append(Step("the Customer has a cart with one Atlas line", StepType.GIVEN, 1))
    scenario.steps.append(Step("the Customer adds one more line on plan Ace", StepType.WHEN, 2))
    scenario.steps.append(Step("the cart holds Atlas and Ace", StepType.THEN, 3))
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _two_actions_map() -> StoryMap:
    """A scenario with two actions, each with its outcome: Given, When, Then, When, Then."""
    story_map = StoryMap()
    epic = Epic("Choose Lines", 1)
    sub_epic = Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("Add a line, then remove one", 1)
    scenario.steps.append(Step("the Customer has a cart with one Atlas line", StepType.GIVEN, 1))
    scenario.steps.append(Step("the Customer adds a line on plan Ace", StepType.WHEN, 2))
    scenario.steps.append(Step("the cart holds Atlas and Ace", StepType.THEN, 3))
    scenario.steps.append(Step("the Customer removes the Atlas line", StepType.WHEN, 4))
    scenario.steps.append(Step("the cart holds only Ace", StepType.THEN, 5))
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _carrying_out(scenario: str, *pairs: tuple) -> UxMap:
    """A UX map whose one screen, Cart, shows Add Line To Cart and carries out each When→Then pair of its scenario
    (``Story › Scenario``), each pair its When and its Then, each a step's place and words, through an interaction of its
    own, so each pair is a step group of the explorer, ending on its Then."""
    screen = Screen("Cart", 1)
    screen.prototype = "screens/add-line-to-cart.dc.html"
    screen.show_story(linked(_LINE_EPICS, "Add Line To Cart"))
    for when, then in pairs:
        interaction = Interaction(f"carry out {when[1]}", len(screen.interactions))
        interaction.pair_with(linked(_LINE_EPICS, f"{scenario} › {when[1]}", when[0]), [linked(_LINE_EPICS, f"{scenario} › {then[1]}", then[0])])
        screen.append_interaction(interaction)
    ux_map = UxMap.create()
    ux_map.append_screen(screen)
    return ux_map


def _two_actions_ux_map() -> UxMap:
    """The screen carries out both When→Then pairs of the scenario with two actions, so each pair is a step group: the
    Given, the first When and its Then; then the second When and its Then."""
    return _carrying_out("Add Line To Cart › Add a line, then remove one",
                         ((2, "the Customer adds a line on plan Ace"), (3, "the cart holds Atlas and Ace")),
                         ((4, "the Customer removes the Atlas line"), (5, "the cart holds only Ace")))


# An outline of two actions whose second When is only a placeholder, which its "keep both" row leaves empty.
_MAYBE_REMOVE = path_of(_LINE_EPICS, "Add Line To Cart › Add a line, maybe remove one")


def _replaced(script: str, old: str, new: str) -> str:
    """script with old written as new, refusing a script that does not hold old, so a run edited from _RUN never runs
    unedited once _RUN's lines change."""
    if old not in script:
        raise AssertionError(f"the script run in Node no longer holds {old!r}")
    return script.replace(old, new)


def _maybe_remove_steps(row: int) -> list:
    """The step lines the explorer shows for the outline "Add a line, maybe remove one" once the example at place row is
    picked, its steps carried out as step groups: the Given alone, then each When with its Then. Each line is given as
    its text and whether it stands apart as the first line of a group after the first (sm-pair)."""
    story_map = _two_actions_map()
    outline = story_map.epics[0].epics[0].stories[0].scenarios[0]
    outline.name = "Add a line, maybe remove one"
    outline.steps[3].text = "{second action}"
    outline.steps[4].text = "the cart holds {left}"
    outline.examples["remove one"] = {"second action": "the Customer removes the Atlas line", "left": "only Ace"}
    outline.examples["keep both"] = {"second action": "", "left": "Atlas and Ace"}
    ux_map = _carrying_out("Add Line To Cart › Add a line, maybe remove one",
                           ((2, "the Customer adds a line on plan Ace"), (3, "the cart holds Atlas and Ace")),
                           ((4, "{second action}"), (5, "the cart holds {left}")))
    run = _replaced(_RUN, "const explorer = new Component();",
                    "globalThis.CanvasFixtures = { scenarios: () => " + _rows_of(_MAYBE_REMOVE, "Add a line, maybe remove one: remove one", "Add a line, maybe remove one: keep both") + " };\nconst explorer = new Component();")
    run = _replaced(run, "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
                    "console.log(JSON.stringify(shown.rows.filter((row) => / sm-k4/.test(row.cls)).map((row) => [row.label, / sm-pair/.test(row.cls)])));")
    files = GraphCanvas.of(story_map, ux_map).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", run, json.dumps([[_ADD_LINE, _MAYBE_REMOVE, row]])], input=code, capture_output=True, text=True, check=True)
    return [tuple(one) for one in json.loads(answer.stdout)]


def _explored(story_map: StoryMap, ux_map: UxMap, *calls: list) -> dict:
    files = GraphCanvas.of(story_map, ux_map).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", _RUN, json.dumps(list(calls))], input=code, capture_output=True, text=True, check=True)
    return json.loads(answer.stdout)


def _shown_step(*arguments) -> str:
    return _explored(_story_map(), _ux_map(), list(arguments))["step"]


def _rows(story_map: StoryMap, open_all: bool = False) -> list:
    """The rows the explorer's tree draws for story_map, each as (label, indent), every row opened when open_all."""
    run = _RUN.replace("const shown = explorer.renderVals();", (
        "for (let round = 0; OPEN && round < 10; round += 1) explorer.renderVals().rows.filter((row) => row.mark === '›' && row.markCls === 'sm-chev').forEach((row) => row.pick());\n"
        "const shown = explorer.renderVals();").replace("OPEN", "true" if open_all else "false")).replace(
        "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
        "console.log(JSON.stringify(shown.rows.filter((row) => row.is_epic || row.is_subEpic || row.is_story).map((row) => [row.label, row.indent])));")
    files = GraphCanvas.of(story_map, UxMap.create()).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
    return [tuple(row) for row in json.loads(answer.stdout)]


def _every_row(story_map: StoryMap) -> list:
    """Every row the explorer's tree draws for story_map, every row opened, each as its label, its level in the tree, the
    indent it is drawn with, whether it is set in as an And or But, and the path ids it ends with."""
    run = _RUN.replace("const shown = explorer.renderVals();", (
        "for (let round = 0; round < 10; round += 1) explorer.renderVals().rows.filter((row) => row.mark === '›' && row.markCls === 'sm-chev').forEach((row) => row.pick());\n"
        "const shown = explorer.renderVals();")).replace(
        "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
        "console.log(JSON.stringify(shown.rows.map((row) => [row.label, row.level, row.indent, / sm-and/.test(row.cls), row.anchor])));")
    files = GraphCanvas.of(story_map, UxMap.create()).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
    return [tuple(row) for row in json.loads(answer.stdout)]


def _continued_map() -> StoryMap:
    """Add Line To Cart under Choose Lines › Choose Lines, its scenario's Given continued by an And and its Then by a
    But."""
    story_map = StoryMap()
    epic, sub_epic = Epic("Choose Lines", 1), Epic("Choose Lines", 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("Add one more line", 1)
    given = Step("the Customer has a cart", StepType.GIVEN, 1)
    given.keyword = "Given"
    given.continue_with("And", "the cart holds one Atlas line")
    when = Step("the Customer adds one more line on plan Ace", StepType.WHEN, 2)
    when.keyword = "When"
    then = Step("the cart holds Atlas and Ace", StepType.THEN, 3)
    then.keyword = "Then"
    then.continue_with("But", "the cart holds no Data Freedom line")
    scenario.steps.extend([given, when, then])
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _story_with_a_scenario(name: str) -> Story:
    story = Story(name, 1)
    scenario = Scenario(f"Use {name}", 1)
    scenario.steps.append(Step("the Customer opens the screen", StepType.WHEN, 1))
    story.scenarios.append(scenario)
    return story


def _ux_map() -> UxMap:
    """The screen carries out Add one more line's one When→Then pair, so the scenario is one step group: its Given, its
    When and its Then."""
    return _carrying_out("Add Line To Cart › Add one more line",
                         ((2, "the Customer adds one more line on plan Ace"), (3, "the cart holds Atlas and Ace")))


def _outline_map() -> StoryMap:
    """Create Credentials with an outline whose steps name its columns, and two rows in its Examples table."""
    story_map = StoryMap()
    epic = Epic("Create Account", 1)
    story = Story("Create Credentials", 1)
    outline = Scenario("Enter Invalid credentials", 1)
    outline.steps.append(Step("the Customer has entered {example}", StepType.GIVEN, 1))
    outline.steps.append(Step("the Customer registers the credentials", StepType.WHEN, 2))
    then = Step("the {message} message is shown", StepType.THEN, 3)
    then.keyword = "Then"
    then.continue_with("And", "{hint}")
    outline.steps.append(then)
    outline.examples["missing email"] = {"message": "++email required++", "hint": ""}
    outline.examples["password missing letters"] = {"message": "password rule", "hint": "the password rule is shown under the field"}
    story.scenarios.append(outline)
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map


def _outline_steps(*calls: list, rows: bool = True) -> dict:
    """The step rows and the step text the explorer shows for the outline after calls, its rows listed by the fixtures
    bundle when rows."""
    listed = _rows_of(_INVALID, "Enter Invalid credentials: missing email", "Enter Invalid credentials: password missing letters") if rows else "[]"
    run = _RUN.replace("const explorer = new Component();", f"globalThis.CanvasFixtures = {{ scenarios: () => {listed} }};\nconst explorer = new Component();").replace(
        "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
        "console.log(JSON.stringify({ steps: shown.rows.filter((row) => /^(Given|Then)/.test(row.label || '')).map((row) => row.label), every: shown.rows.filter((row) => / sm-k4/.test(row.cls)).map((row) => [row.label, / sm-box-bottom/.test(row.cls)]), step: shown.stepText, example: shown.example }));")
    files = GraphCanvas.of(_outline_map(), UxMap.create()).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", run, json.dumps(list(calls))], input=code, capture_output=True, text=True, check=True)
    return json.loads(answer.stdout)


# Runs the explorer's Component in Node in a window that keeps its listeners, with click(cls, card) making a click whose
# target sits inside an element of class cls, then runs ACT and prints what it answers.
_CLICK = """
const code = require('fs').readFileSync(0, 'utf8');
const listeners = {};
const win = { location: { hash: '' }, localStorage: { getItem() { return null; } }, innerHeight: 900,
  addEventListener(name, listener) { listeners[name] = listener; }, removeEventListener(name) { delete listeners[name]; } };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } }
const Component = new Function('DCLogic', 'window', 'document', code + '; return Component;')(DCLogic, win, {});
const explorer = new Component();
const click = (cls, card) => ({ stopPropagation() {}, target: { closest: (selector) => selector.split(',').some((one) => one.trim() === '.' + cls)
  ? { classList: { contains: (name) => name === cls }, getAttribute: () => card } : null } });
globalThis.CanvasFixtures = { scenarios: () => [{ id: 'OUTLINE_PATH', name: 'OUTLINE: one line', row: 0 }, { id: 'OUTLINE_PATH', name: 'OUTLINE: two lines', row: 1 }] };
const boxes = () => explorer.renderVals().boxes;
const titles = () => boxes().map((box) => box.title);
const rowsOf = (box) => box.tables.map((table) => [table.title, table.cells.filter((cell) => cell.cls !== 'sm-ex-h').map((cell) => cell.text)]);
const row = (label) => explorer.renderVals().rows.find((one) => one.label === label);
const plain = { stopPropagation() {}, target: { closest: () => null } };
const steps = () => explorer.renderVals().rows.filter((row) => String(row.cls).indexOf('sm-k4') >= 0);
console.log(JSON.stringify((() => { ACT })()));
"""


class _Page(str):
    """An explorer page with the graph script the canvas carries beside it, which the page loads before its logic."""

    graph = ""


def _with_graph(page: str, graph: str) -> _Page:
    shown = _Page(page)
    shown.graph = graph
    return shown


def _clicked(explorer: str, act: str):
    """What act answers, run on the explorer page's logic in Node, after the graph script the page loads, which sets the
    page's global CanvasGraph."""
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', explorer).group(1)
    graph = getattr(explorer, "graph", "")
    code = graph.replace("window.CanvasGraph = ", "globalThis.CanvasGraph = ", 1) + code
    answer = subprocess.run(["node", "-e", _CLICK.replace("OUTLINE_PATH", OUTLINE_PATH).replace("OUTLINE", OUTLINE).replace("ACT", act)], input=code, capture_output=True, text=True, check=True)
    return json.loads(answer.stdout)


with description("a story explorer that a screen moves") as self:
    with it("should move to the step group at the place a screen names, after the screen's action"):
        expect(_explored(_two_actions_map(), _two_actions_ux_map(), [_ADD_LINE, _TWO_ACTIONS, -1, 2])["step"]).to(equal("When the Customer removes the Atlas line\nThen the cart holds only Ace"))

    with it("should open a scenario at its first step when the screen names no step group"):
        expect(_shown_step(_ADD_LINE, _ONE_MORE).startswith("Given")).to(equal(True))

    with it("should refuse a story named by its name, naming the path to write in its place"):
        files = GraphCanvas.of(_story_map(), _ux_map()).files()
        code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
        refused = subprocess.run(["node", "-e", _RUN, json.dumps([["Add Line To Cart"]])], input=code, capture_output=True, text=True)
        expect(refused.stderr).to(contain(f'no story at the path "Add Line To Cart"; that is the name of the story whose path is {_ADD_LINE}, so write {_ADD_LINE}'))

    with it("should refuse a scenario the story does not hold, naming its path"):
        files = GraphCanvas.of(_story_map(), _ux_map()).files()
        code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
        refused = subprocess.run(["node", "-e", _RUN, json.dumps([[_ADD_LINE, "Add one more line"]])], input=code, capture_output=True, text=True)
        expect(refused.stderr).to(contain('no scenario at the path "Add one more line" in the story Add Line To Cart'))

    with context("opened from a link that names its story and scenario by path and its step by place"):
        with it("should open at the step group holding that step"):
            files = GraphCanvas.of(_two_actions_map(), _two_actions_ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            run = _RUN.replace("hash: ''", "hash: '#story=" + _ADD_LINE + "&scenario=" + _TWO_ACTIONS + "&step=4'", 1)
            answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)["step"]).to(equal("When the Customer removes the Atlas line\nThen the cart holds only Ace"))

        with it("should open at the step group of the step a plain-name link names by its key, from the address the canvas frame above it was opened at"):
            files = GraphCanvas.of(_two_actions_map(), _two_actions_ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            run = _RUN.replace("window: { location: { hash: '' },", _opened_from_outside(NodeLink(_TWO_ACTIONS + "/step-4").name, 1000), 1)
            answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)["step"]).to(equal("When the Customer removes the Atlas line\nThen the cart holds only Ace"))

        with it("should open at a link clicked inside the canvas after the canvas was opened from outside"):
            files = GraphCanvas.of(_two_actions_map(), _two_actions_ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            clicked = f"story={_ADD_LINE}&scenario={_TWO_ACTIONS}&step=1&at=5000"
            run = _RUN.replace("window: { location: { hash: '' },", _opened_from_outside(NodeLink(_TWO_ACTIONS + "/step-4").name, 1000), 1).replace(
                "localStorage: { getItem() { return null; } } }", "localStorage: { getItem() { return '" + clicked + "'; } } }", 1)
            answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)["step"].startswith("Given")).to(equal(True))

        with it("should not open a story the link names by its name"):
            files = GraphCanvas.of(_story_map(), _ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            run = _RUN.replace("hash: ''", "hash: '#story=Add%20Line%20To%20Cart&scenario=Add%20one%20more%20line&step=3'", 1)
            answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)["step"].startswith("Given")).to(equal(True))

    with context("whose step rows a reader picks, one row for each step of a When→Then pair"):
        with it("should show the Givens' state from the Given's row, and the pair's screen state from either row of each pair"):
            run = _RUN.replace("const shown = explorer.renderVals();", (
                "const picked = explorer.renderVals().rows.filter((row) => / sm-k4/.test(row.cls)).map((row) => { row.pick(); return explorer.renderVals().stepIndex; });\n"
                "const shown = explorer.renderVals();")).replace(
                "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));", "console.log(JSON.stringify(picked));")
            files = GraphCanvas.of(_two_actions_map(), _two_actions_ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            answer = subprocess.run(["node", "-e", run, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)).to(equal([0, 1, 1, 2, 2]))

    with context("whose outline's example rows run as '<outline>: <row>'"):
        with it("should list each row under the outline, so the screen loads that row's fixture"):
            run = _RUN.replace("const explorer = new Component();", "globalThis.CanvasFixtures = { scenarios: () => " + _rows_of(_ONE_MORE, "Add one more line: Ace", "Add one more line: Atlas") + " };\nconst explorer = new Component();").replace(
                "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
                "console.log(JSON.stringify({ rows: shown.rows.filter((row) => row.is_example).map((row) => row.label), scenario: shown.scenarioName }));")
            files = GraphCanvas.of(_story_map(), _ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            answer = subprocess.run(["node", "-e", run, json.dumps([[_ADD_LINE, _ONE_MORE]])], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)).to(equal({"rows": ["Ace", "Atlas"], "scenario": "Add one more line: Ace"}))

        with it("should keep the row picked when a step group of the outline is picked"):
            run = _RUN.replace("const explorer = new Component();", "globalThis.CanvasFixtures = { scenarios: () => " + _rows_of(_ONE_MORE, "Add one more line: Ace", "Add one more line: Atlas") + " };\nconst explorer = new Component();").replace(
                "const shown = explorer.renderVals();",
                "explorer.renderVals().rows.filter((row) => /^Then/.test(row.label || ''))[0].pick();\nconst shown = explorer.renderVals();").replace(
                "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
                "console.log(JSON.stringify(shown.scenarioName));")
            files = GraphCanvas.of(_story_map(), _ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            answer = subprocess.run(["node", "-e", run, json.dumps([[_ADD_LINE, _ONE_MORE, 1]])], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)).to(equal("Add one more line: Atlas"))

    with context("whose outline ran two rows under one name"):
        with it("should keep the row a screen picks by its place, not by the name it ran under"):
            run = _RUN.replace("const explorer = new Component();", "globalThis.CanvasFixtures = { scenarios: () => " + _rows_of(_ONE_MORE, "Add one more line", "Add one more line") + " };\nconst explorer = new Component();").replace(
                "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
                "console.log(JSON.stringify({ row: shown.row, on: shown.rows.filter((row) => row.is_example).map((row) => / sm-step-on/.test(row.cls)) }));")
            files = GraphCanvas.of(_story_map(), _ux_map()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            answer = subprocess.run(["node", "-e", run, json.dumps([[_ADD_LINE, _ONE_MORE, 1]])], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)).to(equal({"row": 1, "on": [False, True]}))

    with context("whose scenario has two When→Then pairs, each carried out by an interaction of its screen"):
        with before.each:
            self.scenario = [_ADD_LINE, _TWO_ACTIONS]

        with it("should list the Givens as a step group of their own, showing where the scenario starts"):
            shown = _explored(_two_actions_map(), _two_actions_ux_map(), self.scenario + [-1, 0])
            expect(shown).to(equal({"step": "Given the Customer has a cart with one Atlas line", "index": 0}))

        with it("should list each pair as a step group of its own after the Givens, ending on its Then"):
            shown = _explored(_two_actions_map(), _two_actions_ux_map(), self.scenario + [-1, 1])
            expect(shown).to(equal({"step": "When the Customer adds a line on plan Ace\nThen the cart holds Atlas and Ace", "index": 1}))

        with it("should move to the second pair after the first pair's action"):
            expect(_explored(_two_actions_map(), _two_actions_ux_map(), self.scenario, self.scenario + [-1, 1], self.scenario + [-1, 2])["index"]).to(equal(2))

        with it("should stay on the last pair after its action, not go back to the first"):
            shown = _explored(_two_actions_map(), _two_actions_ux_map(), self.scenario, self.scenario + [-1, 2], self.scenario + [-1, 3])
            expect(shown).to(equal({"step": "When the Customer removes the Atlas line\nThen the cart holds only Ace", "index": 2}))

    with context("whose story map holds stories directly under an epic"):
        with it("should draw the epic once and its stories under it, with no repeated row"):
            story_map = StoryMap()
            epic = Epic("Choose Lines", 1)
            epic.stories.append(_story_with_a_scenario("Display Plans"))
            epic.stories.append(_story_with_a_scenario("View Cart"))
            story_map.epics.append(epic)
            expect(_rows(story_map)).to(equal([("Choose Lines", "margin-left: 0px"), ("Display Plans", "margin-left: 16px"), ("View Cart", "margin-left: 16px")]))

    with context("whose story map nests epics three deep"):
        with it("should draw each level once, each one indent further than the level above it, and open and close at every level"):
            story_map = StoryMap()
            epic, sub_epic, inner = Epic("Onboard A Customer", 1), Epic("Choose Lines", 1), Epic("Pick Plans", 1)
            inner.stories.append(_story_with_a_scenario("Display Plans"))
            sub_epic.epics.append(inner)
            epic.epics.append(sub_epic)
            story_map.epics.append(epic)
            expect(_rows(story_map)).to(equal([("Onboard A Customer", "margin-left: 0px"), ("Choose Lines", "margin-left: 16px"),
                                               ("Pick Plans", "margin-left: 32px"), ("Display Plans", "margin-left: 48px")]))

    with context("whose scenario continues its Given with an And and its Then with a But"):
        with before.all:
            self.rows = _every_row(_continued_map())
            self.scenario = path_of(_LINE_EPICS, "Add Line To Cart › Add one more line")

        with it("should set each level of the tree one level further in than the level above it: epic, sub-epic, story, scenario, step, then an And or But under its step"):
            expect([(row[0], row[1]) for row in self.rows]).to(equal([
                ("Choose Lines", 0), ("Choose Lines", 1), ("Add Line To Cart", 2), ("Add one more line", 3),
                ("Given the Customer has a cart", 4), ("And the cart holds one Atlas line", 5),
                ("When the Customer adds one more line on plan Ace", 4),
                ("Then the cart holds Atlas and Ace", 4), ("But the cart holds no Data Freedom line", 5)]))

        with it("should draw the epic, sub-epic, story and scenario rows one indent further each, and the step rows inside the scenario's box"):
            expect([row[2] for row in self.rows]).to(equal(
                ["margin-left: 0px", "margin-left: 16px", "margin-left: 32px"] + ["margin-left: 48px"] * 6))

        with it("should give each step a row of its own, ending with its own step's path"):
            expect([row[4] for row in self.rows[4:]]).to(equal([f"id:{self.scenario}/{step}" for step in ("step-1", "step-1/step-1", "step-2", "step-3", "step-3/step-1")]))

        with it("should set an And or But in under the step it continues, by its path"):
            expect([row[3] for row in self.rows[4:]]).to(equal([False, True, False, False, True]))

        with it("should close a nested epic's stories away when that epic is closed"):
            story_map = StoryMap()
            epic, sub_epic, inner = Epic("Onboard A Customer", 1), Epic("Choose Lines", 1), Epic("Pick Plans", 1)
            inner.stories.append(_story_with_a_scenario("Display Plans"))
            sub_epic.epics.append(inner)
            epic.epics.append(sub_epic)
            story_map.epics.append(epic)
            closed = _RUN.replace("const shown = explorer.renderVals();",
                                  "explorer.renderVals().rows.filter((row) => row.label === 'Pick Plans')[0].pick();\nconst shown = explorer.renderVals();").replace(
                "console.log(JSON.stringify({ step: shown.stepText, index: shown.stepIndex }));",
                "console.log(JSON.stringify(shown.rows.map((row) => row.label)));")
            files = GraphCanvas.of(story_map, UxMap.create()).files()
            code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
            answer = subprocess.run(["node", "-e", closed, "[]"], input=code, capture_output=True, text=True, check=True)
            expect(json.loads(answer.stdout)).to(equal(["Onboard A Customer", "Choose Lines", "Pick Plans"]))

    with context("whose outline has a row picked"):
        with it("should show the picked row's values in the steps, as its Examples table gives them"):
            shown = _outline_steps([_CREDENTIALS, _INVALID, 1])
            expect({"steps": shown["steps"], "step": shown["step"]}).to(equal({"steps": ["Given the Customer has entered password missing letters", "Then the password rule message is shown"], "step": "Given the Customer has entered password missing letters"}))

        with it("should hand the screen the picked row's values, as its Examples table gives them, so the screen starts from them"):
            expect(_outline_steps([_CREDENTIALS, _INVALID, 1])["example"]).to(equal({"example": "password missing letters", "message": "password rule", "hint": "the password rule is shown under the field"}))

        # Review of card 09e20e51b3b8: the gap between step groups sat only on a group's first line, so it went when that
        # line was left out.
        with it("should set the first line still shown of a step group apart when the row leaves the group's first line empty"):
            expect(_maybe_remove_steps(1)).to(equal([("Given the Customer has a cart with one Atlas line", False), ("When the Customer adds a line on plan Ace", True),
                                                     ("Then the cart holds Atlas and Ace", False), ("Then the cart holds Atlas and Ace", True)]))

        with it("should set a step group's first line apart when the row fills it"):
            expect(_maybe_remove_steps(0)[3]).to(equal(("When the Customer removes the Atlas line", True)))

        with it("should show a step line the picked row fills"):
            expect(_outline_steps([_CREDENTIALS, _INVALID, 1])["every"][-1]).to(equal(["And the password rule is shown under the field", True]))

        # Canvas comments 80ab5649 and 81f34b1d (version 7): an And whose placeholder the row leaves empty read as a
        # blank line under the Then.
        with it("should leave out a step line the picked row leaves empty, closing the scenario's box on the line before it"):
            expect(_outline_steps([_CREDENTIALS, _INVALID, 0])["every"][-1]).to(equal(["Then the email required message is shown", True]))

    with context("whose outline has no row to pick"):
        with it("should hand the screen no values"):
            expect(_outline_steps([_CREDENTIALS, _INVALID], rows=False)["example"]).to(equal({}))

        with it("should show the outline's placeholders"):
            shown = _outline_steps([_CREDENTIALS, _INVALID], rows=False)
            expect(shown["step"]).to(equal("Given the Customer has entered {example}"))


with description("a story explorer whose steps link domain terms to their classes") as self:
    with before.all:
        self.project = LinkedTermsProject()
        self.explorer = _with_graph(self.project.explorer(), self.project.graph_script())

    with after.all:
        self.project.remove()

    with it("should draw each linked term in a step as a part naming the class card its own link names, and a word said without a link as plain words"):
        parts = _clicked(self.explorer, "return steps().slice(2).flatMap((step) => step.parts).filter((part) => part.isTerm).map((part) => [part.text, part.card]);")
        expect([tuple(part) for part in parts]).to(equal([("cart", CART_CARD), ("line", LINE_CARD), ("cart", LINE_CARD), ("cart", CART_CARD)]))

    with it("should draw an epic, story or scenario name as plain words, with no term"):
        counts = _clicked(self.explorer, "return explorer.renderVals().rows.filter((row) => String(row.cls).indexOf('sm-k4') < 0).map((row) => row.parts.filter((part) => part.isTerm).length);")
        expect(set(counts)).to(equal({0}))

    with context("that a reader clicks a term in a step"):
        with before.all:
            self.shown = _clicked(self.explorer, (
                "const before = explorer.renderVals().stepIndex; steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const shown = explorer.renderVals();"
                "return { open: shown.boxesOpen, titles: titles(), style: shown.dockStyle, before: before, after: shown.stepIndex };"))

        with it("should open that term's class box in the dock"):
            expect((self.shown["open"], self.shown["titles"])).to(equal((True, ["Cart «Aggregate Root» «Entity»"])))

        with it("should leave the step on show as it was, not select the step clicked"):
            expect(self.shown["after"]).to(equal(self.shown["before"]))

        with it("should open the dock 240px tall"):
            expect(self.shown["style"]).to(equal("height: 240px"))

        with it("should show the class's language and its model in the box apart"):
            box = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const box = boxes()[0]; return [box.language.map((line) => line.parts.map((part) => part.text).join('')).join(''), box.sections[0].members[0].parts.map((part) => part.text).join('')];")
            expect(box).to(equal(["A cart holds the lines a Customer picks.", "+ add(line)"]))

        # The filter starts on and hides lines, a member the step does not use, so it is switched off to show every member.
        with it("should draw the class a member's own type edge names as a term naming that class's box"):
            parts = _clicked(self.explorer, "explorer.renderVals().toggleScope(); steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return boxes()[0].sections[0].members[1].parts.filter((part) => part.isTerm).map((part) => [part.text, part.card]);")
            expect([tuple(part) for part in parts]).to(equal([("Line", LINE_CARD)]))

        with it("should draw a class a member's line only says, with no edge of the member's own, as plain words"):
            parts = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const box = boxes()[0]; return box.sections[0].members[0].parts.concat(box.language).filter((part) => part.isTerm).length;")
            expect(parts).to(equal(0))

    with context("that a reader clicks one term, then another"):
        with it("should open the second term's box to the right of the first"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); return titles();")
            expect(shown).to(equal(["Cart «Aggregate Root» «Entity»", "Line «Entity»"]))

        with it("should keep one box for a term clicked twice, where it is"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return titles();")
            expect(shown).to(equal(["Cart «Aggregate Root» «Entity»", "Line «Entity»"]))

    with context("that a reader clicks a class inside a box"):
        with it("should open that class's box to the right, as a click on it in a step would"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-term', '" + LINE_CARD + "')); return titles();")
            expect(shown).to(equal(["Cart «Aggregate Root» «Entity»", "Line «Entity»"]))

    with context("that a reader closes a box"):
        with it("should close that box alone, with its ×"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-close', '" + CART_CARD + "')); return titles();")
            expect(shown).to(equal(["Line «Entity»"]))

        with it("should close the dock with its last box"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-close', '" + CART_CARD + "')); return explorer.renderVals().boxesOpen;")
            expect(shown).to(equal(False))

    with context("whose box's sections are folded"):
        # The person (2026-12-11): a class box opens with only its Summary unfolded, every other section folded.
        with it("should open each box with only its Summary unfolded, and its Language, Examples and Model folded"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const box = boxes()[0]; return [box.summaryOpen, box.languageOpen, box.examplesOpen, box.modelOpen, box.summaryMark, box.examplesMark];")
            expect(shown).to(equal([True, False, False, False, "▾", "▸"]))

        with it("should unfold only the section whose heading is clicked"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-section', 'examples " + CART_CARD + "')); const box = boxes()[0]; return [box.summaryOpen, box.languageOpen, box.examplesOpen, box.modelOpen, box.examplesMark];")
            expect(shown).to(equal([True, False, True, False, "▾"]))

        with it("should fold an unfolded section when its heading is clicked again"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const fold = () => explorer.renderVals().pickInDock(click('sm-card-section', 'model " + CART_CARD + "')); fold(); fold(); return boxes()[0].modelOpen;")
            expect(shown).to(equal(False))

        with it("should leave the same section of another box as it was"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-section', 'language " + CART_CARD + "')); return boxes().map((box) => box.languageOpen);")
            expect(shown).to(equal([True, False]))

        # Review of card 4c6d34df69a4: a box opened again showed its concepts and members as the reader left them.
        with it("should open a box closed and opened again with each concept unfolded and each member's lines folded, as a fresh box shows them"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-fold-line', boxes()[0].sections[0].members[0].fold)); "
                             "explorer.renderVals().pickInDock(click('sm-fold-line', boxes()[0].sections[0].fold)); explorer.renderVals().pickInDock(click('sm-card-close', '" + CART_CARD + "')); "
                             "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const section = boxes()[0].sections[0]; return [section.open, section.members[0].open];")
            expect(shown).to(equal([True, False]))

        with it("should open a box closed and opened again with only its Summary unfolded"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-section', 'model " + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-card-close', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return boxes()[0].modelOpen;")
            expect(shown).to(equal(False))

    with context("whose box's model has concepts and members"):
        with it("should show each concept unfolded and each member's lines folded at first"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); const concept = boxes()[0].sections[0]; return [concept.name, concept.open, concept.mark, concept.members[0].hasDetail, concept.members[0].open, concept.members[0].mark];")
            expect(shown).to(equal(["Lines", True, "▾", True, False, "▸"]))

        with it("should fold a concept when its heading is clicked"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-fold-line', boxes()[0].sections[0].fold)); return boxes()[0].sections[0].open;")
            expect(shown).to(equal(False))

        with it("should unfold a member's lines when the member is clicked"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-fold-line', boxes()[0].sections[0].members[0].fold)); const member = boxes()[0].sections[0].members[0]; return [member.open, member.mark, member.detail.map((part) => part.text).join('')];")
            expect(shown).to(equal([True, "▾", "    // the total grows by the line's price"]))

    with context("whose box's right-hand edge is dragged"):
        with it("should open each box 360px wide"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return boxes()[0].style;")
            expect(shown).to(equal("width: 360px; flex-basis: 360px"))

        with it("should make the box wider by as much as its edge is dragged right"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); boxes()[0].startResize({ clientX: 500, preventDefault() {} }); listeners.pointermove({ clientX: 640 }); return boxes()[0].style;")
            expect(shown).to(equal("width: 500px; flex-basis: 500px"))

        with it("should keep the box no narrower than 240px"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); boxes()[0].startResize({ clientX: 500, preventDefault() {} }); listeners.pointermove({ clientX: 0 }); return boxes()[0].style;")
            expect(shown).to(equal("width: 240px; flex-basis: 240px"))

        with it("should widen only the box whose edge is dragged"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); boxes()[1].startResize({ clientX: 500, preventDefault() {} }); listeners.pointermove({ clientX: 540 }); listeners.pointerup(); return boxes().map((box) => box.style);")
            expect(shown).to(equal(["width: 360px; flex-basis: 360px", "width: 400px; flex-basis: 400px"]))

    with context("whose dock's divider is dragged"):
        with it("should make the dock taller by as much as the divider is dragged up"):
            style = _clicked(self.explorer, "explorer.renderVals().startDockResize({ clientY: 500, preventDefault() {} }); listeners.pointermove({ clientY: 400 }); return explorer.renderVals().dockStyle;")
            expect(style).to(equal("height: 340px"))

        with it("should keep the dock no taller than the window less 160px"):
            style = _clicked(self.explorer, "explorer.renderVals().startDockResize({ clientY: 500, preventDefault() {} }); listeners.pointermove({ clientY: 0 }); return explorer.renderVals().dockStyle;")
            expect(style).to(equal("height: 740px"))

        with it("should keep the dock no shorter than 80px"):
            style = _clicked(self.explorer, "explorer.renderVals().startDockResize({ clientY: 500, preventDefault() {} }); listeners.pointermove({ clientY: 900 }); return explorer.renderVals().dockStyle;")
            expect(style).to(equal("height: 80px"))

        with it("should stop resizing once the pointer is let go"):
            shown = _clicked(self.explorer, "explorer.renderVals().startDockResize({ clientY: 500, preventDefault() {} }); listeners.pointerup(); return [Boolean(listeners.pointermove), explorer.renderVals().dockStyle];")
            expect(shown).to(equal([False, "height: 240px"]))

    with context("whose filter shows everything"):
        with it("should list every example of the class across all stories, each table titled by the story or outline it is in, whatever step the term is clicked in"):
            shown = _clicked(self.explorer, "explorer.renderVals().toggleScope(); steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return [boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["in every story", [["Choose Plan", ["empty cart", "cart", "none", "one Atlas line", "cart", "Line 1 - Atlas"]], [OUTLINE, ["one line", "cart", "Line 1", "two lines", "cart", "Line 1, Line 2"]]]]))

        with it("should say a class has no examples in any story"):
            shown = _clicked(self.explorer, "explorer.renderVals().toggleScope(); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); const box = boxes()[0]; return [box.noExamples, box.examplesNote];")
            expect(shown).to(equal([True, "No examples of Line in any story"]))

    # Card 786ec81ea814 (pml-web's story explorer request d): a term clicked in a step opens its class, whose examples
    # are those of what the reader picked from the start; each example is labelled by its rationale, else its name, and
    # its label opens the scenario it validates.
    with context("whose filter is on, as it starts, so the box shows the examples of what the reader picked"):
        with it("should show the examples a step names when its term is clicked in it"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return [boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["in this step", [["Choose Plan", ["empty cart", "cart", "none"]]]]))

        with it("should show the examples that validate the step's scenario when the step names none of its own, saying so"):
            shown = _clicked(self.explorer, "steps()[0].pick(click('sm-term', '" + CART_CARD + "')); return [boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["in See the plan catalog, since this step names none", [["Choose Plan", ["empty cart", "cart", "none"]]]]))

        with it("should label each example by its rationale, else its name, before its values, the label naming the first scenario it validates"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); return boxes()[0].tables[0].cells.map((cell) => [cell.text, cell.cls, cell.scenario]);")
            expect(shown).to(equal([["example", "sm-ex-h", ""], ["cart", "sm-ex-h", ""], ["lines", "sm-ex-h", ""], ["empty cart", "sm-ex-r", _SEE_THE_CATALOG], ["cart", "sm-ex-v", ""], ["none", "sm-ex-v", ""]]))

        with it("should move to the scenario an example validates when its label is clicked, showing the examples that validate it"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().pickInDock(click('sm-ex-r', '" + _KEEP_THE_CARTS + "')); return [explorer.renderVals().scenarioName, boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["Keep the carts", "in Keep the carts", [["Choose Plan", ["empty cart", "cart", "none", "one Atlas line", "cart", "Line 1 - Atlas"]]]]))

        with it("should show every example of the story when the story is picked"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); row('Choose Plan').pick(); return [boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["in Choose Plan", [["Choose Plan", ["empty cart", "cart", "none", "one Atlas line", "cart", "Line 1 - Atlas"]], [OUTLINE, ["one line", "cart", "Line 1", "two lines", "cart", "Line 1, Line 2"]]]]))

        with it("should show only the outline's row picked when an outline's example is picked"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + CART_CARD + "')); row('" + OUTLINE + "').pick(); row('two lines').pick(); return [boxes()[0].scope, rowsOf(boxes()[0])];")
            expect(shown).to(equal(["for two lines", [[OUTLINE, ["two lines", "cart", "Line 1, Line 2"]]]]))

        with it("should follow Reset to the step it shows, not keep the outline's step and row picked before"):
            shown = _clicked(self.explorer, "row('" + OUTLINE + "').pick(); row('two lines').pick(); steps().find((one) => one.label.indexOf('Line 1, Line 2') >= 0).pick(click('sm-term', '" + CART_CARD + "')); const picked = boxes()[0].scope; explorer.renderVals().reset(); return [picked, boxes()[0].scope];")
            expect(shown).to(equal(["in this step", "in See the plan catalog, since this step names none"]))

        with it("should say a class has no examples where the reader picked none of its"):
            shown = _clicked(self.explorer, "steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); const box = boxes()[0]; return [box.noExamples, box.examplesNote];")
            expect(shown).to(equal([True, "No examples of Line in Choose Plan, since this step names none"]))

    # The person's request (2026-12-01, from the pml-web chat): a filter toggle; when on, each class box shows only what
    # is in scope for the story or step clicked, the rows, properties and operations it uses; when off, everything.
    with context("whose filter shows only what is in scope"):
        with it("should start on, showing only the members of a class the picked step uses, none of Cart's for the Given"):
            shown = _clicked(self.explorer, "steps()[0].pick(click('sm-term', '" + CART_CARD + "')); const shown = explorer.renderVals(); return [shown.scopedOnly, boxes()[0].sections.map((s) => s.members.length)];")
            expect(shown).to(equal([True, []]))

        with it("should show the members the picked step invokes: the When's realization calls Cart.add"):
            shown = _clicked(self.explorer, "steps()[1].pick(plain); steps()[1].pick(click('sm-term', '" + CART_CARD + "')); return boxes()[0].sections.map((s) => s.members.map((m) => m.parts.map((p) => p.text).join('')));")
            expect(shown).to(equal([["+ add(line)"]]))

        with it("should hide a member the picked step does not use, and say so"):
            shown = _clicked(self.explorer, "steps()[2].pick(plain); steps()[2].pick(click('sm-term', '" + LINE_CARD + "')); const box = boxes()[0]; return [box.sections.length, box.noMembers, box.membersNote];")
            expect(shown).to(equal([0, True, "No member of Line used in this step"]))

        with it("should hide every member of a class the picked step neither invokes nor reads through its examples, as the Givens use none of Cart's"):
            shown = _clicked(self.explorer, "steps()[0].pick(plain); steps()[0].pick(click('sm-term', '" + CART_CARD + "')); const box = boxes()[0]; return [box.sections.length, box.noMembers];")
            expect(shown).to(equal([0, True]))

        with it("should show every member again once switched off"):
            shown = _clicked(self.explorer, "steps()[0].pick(plain); steps()[0].pick(click('sm-term', '" + CART_CARD + "')); explorer.renderVals().toggleScope(); return boxes()[0].sections.map((s) => s.members.length);")
            expect(shown).to(equal([2]))

    with context("whose steps have a realization"):
        with it("should show each step's own realization in that step's row"):
            shown = _clicked(self.explorer, "return steps().slice(0, 2).map((step) => step.realization);")
            expect(shown).to(equal(["Cart.create()", "Catalog.open()\n  -> Plan.list()\n  -> Cart.add(line)"]))

        with it("should show a closed realization toggle under the step"):
            shown = _clicked(self.explorer, "const step = steps()[0]; return [step.hasRealization, step.realizationToggle, step.realizationOpen];")
            expect(shown).to(equal([True, "▸ realization", False]))

        with it("should open the realization on a click of the toggle"):
            shown = _clicked(self.explorer, "steps()[0].pick(click('sm-real-toggle')); const step = steps()[0]; return [step.realizationOpen, step.realizationToggle];")
            expect(shown).to(equal([True, "▾ realization"]))

        with it("should not select the step on a click of the toggle"):
            shown = _clicked(self.explorer, "steps()[2].pick(plain); steps()[0].pick(click('sm-real-toggle')); return explorer.renderVals().stepIndex;")
            expect(shown).to(equal(1))

        with it("should close the realization on a second click"):
            shown = _clicked(self.explorer, "steps()[0].pick(click('sm-real-toggle')); steps()[0].pick(click('sm-real-toggle')); return steps()[0].realizationOpen;")
            expect(shown).to(equal(False))

        with it("should not select the step on a click inside the open realization"):
            shown = _clicked(self.explorer, "steps()[2].pick(plain); steps()[0].pick(click('sm-real-toggle')); steps()[0].pick(click('sm-real')); return [explorer.renderVals().stepIndex, steps()[0].realizationOpen];")
            expect(shown).to(equal([1, True]))

    with context("whose step has no realization"):
        with it("should show no realization toggle"):
            expect(_clicked(self.explorer, "return steps()[2].hasRealization;")).to(equal(False))


# Runs the explorer's Component in Node with the test build stood in for (CanvasTests answering mode's results, or no
# test build at all for "none"), presses the scenario's test button, and prints the marks and checks it then draws. The
# Test controls are hidden until they run Thens reliably (the person, 2026-12-02), so a mode other than "hidden" shows
# them, as the explorer will once they do; "hidden" prints whether the scenario's row offers them as it renders today.
_TESTED = """
const code = require('fs').readFileSync(0, 'utf8');
const mode = process.argv[1];
const document = { createElement() { return {}; }, head: { appendChild(script) { setTimeout(() => script.onerror(), 0); } } };
const window = { location: { hash: '' }, localStorage: { getItem() { return null; } } };
// The Then is the scenario's third step; the test build words it as the Given is worded, so only its place finds its
// step group.
const then = { step: 'Then the Customer has a cart with one Atlas line', place: 3, passed: mode === 'pass', message: mode === 'pass' ? '' : 'expected [ Atlas ] to deeply equal [ Atlas, Ace ]' };
if (mode !== 'none') globalThis.CanvasTests = { test: async () => [then] };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } }
const Component = new Function('DCLogic', 'window', 'document', code + '; return Component;')(DCLogic, window, document);
const explorer = new Component();
if (mode === 'hidden') console.log(JSON.stringify({ canTest: explorer.renderVals().rows.find((row) => row.is_scenario).canTest }));
else (async () => {
  explorer.testsShown = true;
  const untested = explorer.renderVals().rows.find((row) => row.is_scenario);
  await untested.test();
  const rows = explorer.renderVals().rows;
  const scenario = rows.find((row) => row.is_scenario);
  console.log(JSON.stringify({ untested: untested.resultMark, story: rows.find((row) => row.is_story).resultMark,
    scenario: [scenario.resultMark, scenario.resultTitle], kept: Object.keys(explorer.state.tests), checks: rows.filter((row) => row.checks.length).map((row) => [row.label, row.checks.map((check) => check.text)]) }));
})();
"""


def _tested(mode: str) -> dict:
    files = GraphCanvas.of(_story_map(), _ux_map()).files()
    code = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)
    answer = subprocess.run(["node", "-e", _TESTED, mode], input=code, capture_output=True, text=True, check=True)
    return json.loads(answer.stdout)


with description("a story explorer whose scenarios a reader tests") as self:
    with it("should offer no Test button or result mark until the Test controls are shown"):
        expect(_tested("hidden")["canTest"]).to(equal(False))

    with it("should mark a scenario not yet tested as having no result"):
        expect(_tested("pass")["untested"]).to(equal("no result"))

    with context("that a reader tests, whose Thens pass"):
        with before.all:
            self.tested = _tested("pass")

        with it("should mark the scenario passed"):
            expect(self.tested["scenario"][0]).to(equal("✓"))

        with it("should mark its story passed"):
            expect(self.tested["story"]).to(equal("✓"))

        with it("should show each Then passed under the step group that holds the step at its place, whatever its words"):
            expect(self.tested["checks"]).to(equal([["Then the cart holds Atlas and Ace", ["✓ Then the Customer has a cart with one Atlas line"]]]))

        with it("should keep the scenario's result by the scenario's path"):
            expect(self.tested["kept"]).to(equal([_ONE_MORE]))

    with context("that a reader tests, whose Then fails"):
        with before.all:
            self.tested = _tested("fail")

        with it("should mark the scenario failed"):
            expect(self.tested["scenario"][0]).to(equal("✗"))

        with it("should show the failing Then with its assertion's message under its step group"):
            expect(self.tested["checks"]).to(equal([["Then the cart holds Atlas and Ace",
                                                     ["✗ Then the Customer has a cart with one Atlas line: expected [ Atlas ] to deeply equal [ Atlas, Ace ]"]]]))

    with context("that a reader tests on a canvas with no test build"):
        with before.all:
            self.tested = _tested("none")

        with it("should mark the scenario as having no result, saying why"):
            expect(self.tested["scenario"]).to(equal(["no result", "This canvas has no test build (fixtures/canvas-tests.js): render the canvas again to build it"]))
