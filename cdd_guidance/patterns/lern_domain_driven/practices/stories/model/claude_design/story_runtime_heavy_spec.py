"""Heavy mamba spec: the story runtime the LERN pattern ships, bundled for real with esbuild into canvas fixtures and
run in Node, replays a scenario's Givens and its first action and hands a screen what the steps bound; its test build,
bundled with a real expect, runs the scenario's Thens and answers each passed or with its failing assertion's message,
and the story explorer's Test button loads that build into the page and marks the scenario and each Then with it."""

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from mamba import description, context, it, before, after
from expects import equal, expect

from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.fixtures import LernCanvasFixtures
from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.story_runtime import StoryRuntimeContract
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.claude_design.borrowed_node_modules import node_modules_with_esbuild
from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.ux_map import UxMap

_REPO = Path(__file__).resolve().parents[7]
# An esbuild the repository already installs for one of its apps; the throwaway workspace borrows its node_modules.
_NODE_MODULES = node_modules_with_esbuild(_REPO)

REPOSITORIES = """
const plans: Array<{ name: string }> = [];
export const planRepository = {
  save(plan: { name: string }) { plans.push(plan); },
  all() { return [...plans]; },
  _reset() { plans.length = 0; },
};
export function domainRepositories() { return { planRepository }; }
"""

SHARED_STORY = """
import { expect } from 'vitest';
import { ctx, scenario, shareStory } from '../../test-utils/story-test/story-test';

shareStory('Place Order', () => {  // id:st-plcord
  scenario('Customer places an order', ({ given, when, then }) => {  // id:sc-plcord
    given('the Ace plan is in the catalog', () => { (ctx.planRepository as any).save({ name: 'Ace' }); });
    when('the customer orders the Ace plan', () => { ctx.order = { plan: 'Ace' }; });
    then('the order holds the Ace plan', () => { expect(ctx.order).toEqual({ plan: 'Ace' }); })
      .and('the catalog holds the Ace plan once', () => { expect((ctx.planRepository as any).all()).toEqual([{ name: 'Ace' }]); })
      .and('the order holds the Atlas plan', () => { expect(ctx.order).toEqual({ plan: 'Atlas' }); });
  });
  scenario('Customer registers credentials', ({ when, then }) => {  // id:sc-regcrd
    when('the customer registers valid credentials', () => { ctx.registered = ctx.credentials; },
      () => ({ credentials: { email: 'sam@example.com' } }));
    then('the credentials are registered', () => {});
  });
  ['Ace', 'Atlas'].forEach((plan) => {
    scenario(`Customer orders ${plan}`, ({ when, then }) => {  // id:sc-ordpln
      when(`the customer orders ${plan}`, () => { ctx.order = { plan }; });
      then('the order holds the plan', () => {});
    });
  });
  scenario('Customer places an order', ({ given, then }) => {  // id:sc-plcor2
    given('the Atlas plan is in the catalog', () => { (ctx.planRepository as any).save({ name: 'Atlas' }); });
    then('the catalog holds the Atlas plan', () => {});
  });
});
"""

# Another story written with the same name, registered after the first: the bundle plays a story by its identity.
SAME_NAMED_STORY = """
import { scenario, shareStory } from '../../test-utils/story-test/story-test';

shareStory('Place Order', () => {  // id:st-plcor2
  scenario('Customer cancels an order', ({ given, then }) => {  // id:sc-cancel
    given('nothing is ordered', () => {});
    then('nothing is cancelled', () => {});
  });
});
"""

RUN_BUNDLE = """
const fs = require('fs');
const vm = require('vm');
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), sandbox);
const fixtures = sandbox.CanvasFixtures;
(async () => {
  const story = 'st-plcord';
  const scenario = 'sc-plcord';
  const before = (await fixtures.load(story, scenario, 0)).planRepository.all();
  const beforeOrder = fixtures.bindings().order ?? null;
  const after = (await fixtures.load(story, scenario, 1)).planRepository.all();
  const afterOrder = fixtures.bindings().order;
  await fixtures.load(story, 'sc-regcrd', 0);
  const entered = { credentials: fixtures.bindings().credentials ?? null, registered: fixtures.bindings().registered ?? null };
  await fixtures.load(story, 'sc-regcrd', 1);
  const applied = fixtures.bindings().registered ?? null;
  await fixtures.load(story, 'sc-ordpln', 1, 1);
  const rowOrder = fixtures.bindings().order;
  const sameName = (await fixtures.load(story, 'sc-plcor2', 0)).planRepository.all();
  let unknownRow = null;
  try { await fixtures.load(story, 'sc-ordpln', 0, 2); } catch (problem) { unknownRow = problem.message; }
  console.log(JSON.stringify({ scenarios: fixtures.scenarios(story), actions: fixtures.actions(story, scenario),
    before, beforeOrder, after, afterOrder, entered, applied, rowOrder, sameName, unknownRow }));
})();
"""


RUN_TESTS = """
const fs = require('fs');
const vm = require('vm');
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), sandbox);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), sandbox);
(async () => {
  const thens = await sandbox.CanvasTests.test('st-plcord', 'sc-plcord');
  let refused = null;
  try { await sandbox.CanvasFixtures.test('st-plcord', 'sc-plcord'); } catch (problem) { refused = problem.name; }
  console.log(JSON.stringify({ thens, canTest: sandbox.CanvasTests.canTest, screensCanTest: sandbox.CanvasFixtures.canTest, refused }));
})();
"""


# Runs the rendered explorer's Component in one page with the screens' bundle loaded, as the canvas loads it, presses
# the scenario's Test button, shown first since the canvas hides it for now, and answers each script the press adds to the page from the canvas's fixtures folder.
PRESS_TEST = """
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const fixtures = path.dirname(process.argv[1]);
const added = [];
const document = { createElement() { return {}; }, head: { appendChild(script) {
  added.push(script.src);
  setTimeout(() => {
    const file = path.join(fixtures, path.basename(script.src));
    if (!fs.existsSync(file)) { script.onerror(); return; }
    vm.runInContext(fs.readFileSync(file, 'utf8'), page);
    script.onload();
  }, 0);
} } };
const window = { location: { hash: '' }, localStorage: { getItem() { return null; } } };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } }
const page = vm.createContext({ console, document, window, DCLogic });
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), page);
const explorer = vm.runInContext(fs.readFileSync(0, 'utf8') + '; new Component();', page);
// The Test button is hidden on the canvas until it runs Thens reliably (testControls); the press shows it first.
explorer.testsShown = true;
(async () => {
  await explorer.renderVals().rows.find((row) => row.is_scenario).test();
  const rows = explorer.renderVals().rows;
  const scenario = rows.find((row) => row.is_scenario);
  console.log(JSON.stringify({ added, story: rows.find((row) => row.is_story).resultMark, scenario: [scenario.resultMark, scenario.resultTitle],
    checks: rows.reduce((all, row) => all.concat(row.checks.map((check) => check.text)), []) }));
})();
"""


def _place_order_map() -> StoryMap:
    """The shared story's scenario as the story map writes it, for the explorer to list."""
    story_map = StoryMap()
    epic = Epic("Order", 1)
    story = Story("Place Order", 1)
    story.identity = "st-plcord"
    scenario = Scenario("Customer places an order", 1)
    scenario.identity = "sc-plcord"
    for line, (text, kind) in enumerate([("the Ace plan is in the catalog", StepType.GIVEN), ("the customer orders the Ace plan", StepType.WHEN),
                                         ("the order holds the Ace plan", StepType.THEN), ("the catalog holds the Ace plan once", StepType.THEN),
                                         ("the order holds the Atlas plan", StepType.THEN)], start=1):
        scenario.steps.append(Step(text, kind, line))
    story.scenarios.append(scenario)
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map


def _explorer_code() -> str:
    files = GraphCanvas.of(_place_order_map(), UxMap.create()).files()
    return re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', files["project/screens/explorer.dc.html"]).group(1)


def link_folder(link: Path, target: Path) -> None:
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


with description("the LERN story runtime bundled into canvas fixtures") as self:
    with before.all:
        self.folder = tempfile.mkdtemp()
        root = Path(self.folder)
        link_folder(root / "node_modules", _NODE_MODULES)
        write(root, "tsconfig.json", json.dumps({"compilerOptions": {"target": "es2020", "module": "esnext"}}))
        write(root, "test-utils/story-test/story-test.ts", StoryRuntimeContract.template().read_text(encoding="utf-8"))
        write(root, "test-utils/story-test/repositories.ts", REPOSITORIES)
        write(root, "tests/order/order.story.shared.ts", SHARED_STORY)
        write(root, "tests/order2/order_again.story.shared.ts", SAME_NAMED_STORY)
        bundle = LernCanvasFixtures(root).build(["st-plcord"], root / "out" / "canvas-fixtures.js")
        run = subprocess.run(["node", "-e", RUN_BUNDLE, str(bundle)], capture_output=True, text=True, check=True)
        self.result = json.loads(run.stdout.strip().splitlines()[-1])
        tests = subprocess.run(["node", "-e", RUN_TESTS, str(bundle), str(bundle.with_name("canvas-tests.js"))],
                               capture_output=True, text=True, check=True)
        self.tests = json.loads(tests.stdout.strip().splitlines()[-1])
        pressed = subprocess.run(["node", "-e", PRESS_TEST, str(bundle)], input=_explorer_code(), capture_output=True, text=True, check=True)
        self.pressed = json.loads(pressed.stdout.strip().splitlines()[-1])

    with after.all:
        # Remove the link first, so the cleanup never reaches into the repository's own node_modules.
        link = Path(self.folder) / "node_modules"
        if os.name == "nt":
            os.rmdir(link)
        else:
            os.unlink(link)
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("a scenario with one Given and one When"):
        with it("lists each scenario by the identity its call carries, and the scenario's one action"):
            expect(self.result["scenarios"][:2]).to(equal([{"id": "sc-plcord", "name": "Customer places an order", "row": -1},
                                                           {"id": "sc-regcrd", "name": "Customer registers credentials", "row": -1}]))
            expect(self.result["actions"]).to(equal(1))

        with it("replays the Givens alone before the action"):
            expect(self.result["before"]).to(equal([{"name": "Ace"}]))
            expect(self.result["beforeOrder"]).to(equal(None))

        with it("replays the action on fresh repositories and hands the screen what it bound"):
            expect(self.result["after"]).to(equal([{"name": "Ace"}]))
            expect(self.result["afterOrder"]).to(equal({"plan": "Ace"}))

    with context("an outline whose one call runs a row for each plan"):
        with it("lists each row by the outline's identity and the row's place"):
            expect(self.result["scenarios"][2:4]).to(equal([{"id": "sc-ordpln", "name": "Customer orders Ace", "row": 0},
                                                            {"id": "sc-ordpln", "name": "Customer orders Atlas", "row": 1}]))

        with it("loads the row at the place it is asked for"):
            expect(self.result["rowOrder"]).to(equal({"plan": "Atlas"}))

        with it("refuses a row the outline did not run, naming it"):
            expect(self.result["unknownRow"]).to(equal("Canvas fixtures: no scenario sc-ordpln row 2 in story st-plcord"))

    with context("two scenarios written with the same name, each with its own identity"):
        with it("lists the second by its own identity"):
            expect(self.result["scenarios"][4]).to(equal({"id": "sc-plcor2", "name": "Customer places an order", "row": -1}))

        with it("loads the second's own Givens, not the first's"):
            expect(self.result["sameName"]).to(equal([{"name": "Atlas"}]))

    with context("a When that names what the Customer enters"):
        with it("binds what it enters before the When runs, so the When's screen shows it"):
            expect(self.result["entered"]).to(equal({"credentials": {"email": "sam@example.com"}, "registered": None}))

        with it("binds it again when the When runs, so its action applies it"):
            expect(self.result["applied"]).to(equal({"email": "sam@example.com"}))

    with context("a scenario's Thens run by the test build, with a real expect"):
        with it("passes a Then whose assertion holds"):
            expect(self.tests["thens"][0]).to(equal({"step": "Then the order holds the Ace plan", "place": 3, "passed": True, "message": ""}))

        with it("answers each Then with its place among the scenario's steps, counted from 1, which finds its step"):
            expect([then["place"] for then in self.tests["thens"]]).to(equal([3, 4, 5]))

        with it("runs each Then from empty repositories, after the Givens and the Whens before it"):
            expect(self.tests["thens"][1]["passed"]).to(equal(True))

        with it("fails a Then whose assertion does not hold, with the assertion's own message"):
            expect(self.tests["thens"][2]).to(equal({"step": "And the order holds the Atlas plan", "place": 5, "passed": False,
                                                     "message": "expected { plan: 'Ace' } to deeply equal { plan: 'Atlas' }"}))

    with context("the screens' bundle, built with the no-op expect"):
        with it("refuses to test the Thens, which its expect would pass whatever they hold"):
            expect([self.tests["screensCanTest"], self.tests["refused"]]).to(equal([False, "CanvasBuiltWithoutExpect"]))

    with context("the story explorer's Test button, pressed on a scenario"):
        with it("loads the test build beside the screens' bundle"):
            expect(self.pressed["added"]).to(equal(["../fixtures/canvas-tests.js"]))

        with it("marks the scenario failed, saying how many of its Thens failed"):
            expect(self.pressed["scenario"]).to(equal(["✗", "1 of 3 Thens failed"]))

        with it("marks its story failed"):
            expect(self.pressed["story"]).to(equal("✗"))

        with it("shows each Then passed or failed, the failing one with its assertion's message"):
            expect(self.pressed["checks"]).to(equal(["✓ Then the order holds the Ace plan", "✓ And the catalog holds the Ace plan once",
                                                     "✗ And the order holds the Atlas plan: expected { plan: 'Ace' } to deeply equal { plan: 'Atlas' }"]))
