import json

from expects import be_empty, be_false, be_true, contain, equal, expect, have_len, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401  (registers the practices the fixture reads)
from cdd_guidance.practices.stories.model.test_runs import TestRunUnreadable
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture
from harness.graph.saved_graph import SavedGraph

_MAP = ("# (E) Sell Books <!-- id:ep-000001 -->\n## (E) Take Orders <!-- id:ep-000002 -->\n"
        "### (S) Customer --> Gift Order <!-- id:st-000003 -->\n### (S) Customer --> Return Order <!-- id:st-000008 -->\n")
_FOLDER = "story_tests/sell-books/take-orders"
_SCENARIOS = ("# Sub-epic: Take Orders\n\n## Story: Gift Order <!-- id:st-000003 -->\n\n#### Scenario: Gift an order <!-- id:sc-000004 -->\n\n"
              "*Given* a Customer <!-- id:gi-000005 -->\n*When* the Customer gifts it <!-- id:wh-000006 -->\n*Then* it ships <!-- id:th-000007 -->\n")
_UI_SPEC = """import { step, test } from './story-ui'

test.describe('Gift Order', () => {
  test('Gift an order', async ({ page }) => {  // id:sc-000004
    await step(page, 'Given a Customer', () => { seedCustomer() })
    await step(page, 'When the Customer gifts it', async () => { await page.click('x') })
    await step(page, 'Then it ships', async () => { await expect(page).toHaveTitle('y') })
  })
})
"""
_RUNS = ".sessions/local/e2e-test-results/sell-books/take-orders"


def _entry(key: str, line: int, **kept: str) -> dict:
    return {"key": key, "step": key.split(" › ")[-1], "screenshot": f"screens/{line}.png", "by": "run by a test", "result": "pass",
            "place": f"{_FOLDER}/take-orders.story.ui.spec.ts:{line}", **kept}


_RUN_1 = [_entry("Gift Order › Gift an order › 1 Given a Customer", 5), _entry("Gift Order › Gift an order › 2 When the Customer gifts it", 6)]
# The When renamed since run-1, and kept with the path its review gave it; a step that ran from no step's line.
_RUN_2 = [_entry("Gift Order › Gift an order › 2 When the Customer gifts it now", 99, path="sell-books/take-orders/gift-order/gift-an-order/step-2"),
          _entry("Gift Order › Gift an order › 9 Then nowhere", 40)]
_FILES = {"story-map.md": _MAP, f"{_FOLDER}/take_orders_story.test.md": _SCENARIOS, f"{_FOLDER}/take-orders.story.ui.spec.ts": _UI_SPEC,
          f"{_RUNS}/run-1/results.json": json.dumps(_RUN_1), f"{_RUNS}/run-2/results.json": json.dumps(_RUN_2),
          f"{_RUNS}/baseline.json": json.dumps({"run": "run-1"})}


with description("the test runs of the stories in the knowledge graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, _FILES)
        self.graph = self.fixture.practice.reading.graph
        self.part = self.fixture.practice.reading.in_graph

    def _result(self, run: str, number: int):
        return self.graph.node(f"stories:TestRun:{_RUNS}/{run}/results.json:{number}")

    with context("with the working copy read whole"):
        with it("should hold no test run"):
            expect(self.part.nodes("TestRun")).to(be_empty)

    with context("that is asked for its test runs"):
        with before.all:
            self.runs = self.graph.practices.load_on_demand("TestRun")

        with it("should hold a test run for each run folder"):
            expect([run.name for run in self.runs]).to(equal(["run-1", "run-2"]))

        with it("should hold a test result for each step a run took"):
            expect(self.part.nodes("TestResult")).to(have_len(4))

        with it("should name the run's report"):
            expect(self.runs[0].get_fact("report")).to(equal(f"{_RUNS}/run-1/report.html"))

        with it("should say which run its sub-epic accepted"):
            expect([run.get_fact("accepted") for run in self.runs]).to(equal([True, False]))

        with it("should give a result the path of the step written where it ran from"):
            expect(self._result("run-1", 2).get_fact("step")).to(equal("sell-books/take-orders/gift-order/gift-an-order/step-2"))

        with it("should give a result the paths of its step's scenario, story, sub-epic and epic"):
            result = self._result("run-1", 2)
            expect([result.get_fact(name) for name in ("scenario", "story", "sub_epic", "epic")]).to(equal(["sell-books/take-orders/gift-order/gift-an-order", "sell-books/take-orders/gift-order", "sell-books/take-orders", "sell-books"]))

        with it("should keep a renamed step's result with the step whose path it kept"):
            expect(self._result("run-2", 1).get_fact("step")).to(equal("sell-books/take-orders/gift-order/gift-an-order/step-2"))

        with it("should give a result that ran from no step's line no step"):
            expect(self._result("run-2", 2).has_fact("step")).to(be_false)

        with it("should keep the screen on the result"):
            expect(self._result("run-1", 1).get_fact("screen")).to(equal(f"{_RUNS}/run-1/screens/5.png"))

        with it("should put no screen on the step"):
            expect(self.part.node_at_path("sell-books/take-orders/gift-order/gift-an-order/step-1").has_fact("screen")).to(be_false)

        with it("should link a result to the step it tested"):
            expect([edge.child.path for edge in self.graph.edges.from_parent("tested", self._result("run-1", 1))]).to(equal(["sell-books/take-orders/gift-order/gift-an-order/step-1"]))

        with it("should hold each run's results under it"):
            expect(self.graph.edges.from_parent("results", self.runs[0])).to(have_len(2))

        with it("should read the runs again in place of those read before"):
            self.graph.practices.load_on_demand("TestRun")
            expect(self.part.nodes("TestRun")).to(have_len(2))

        with it("should keep no test run in the saved graph"):
            saved = SavedGraph.from_graph(self.graph).practices["stories"]
            expect([node for node in saved.nodes if node.type in ("TestRun", "TestResult")]).to(be_empty)

    with context("with a run whose results cannot be read"):
        with it("should refuse, naming the file"):
            broken = RuleFixture(Stories, {**_FILES, f"{_RUNS}/run-3/results.json": "{not json"})
            expect(lambda: broken.practice.reading.graph.practices.load_on_demand("TestRun")).to(raise_error(TestRunUnreadable, contain("run-3")))

    with context("with a node type no practice loads on demand"):
        with it("should load nothing"):
            expect(self.graph.practices.load_on_demand("Story")).to(be_empty)

    with it("should not take a story to be loaded on demand"):
        expect(self.fixture.practice.reading.is_on_demand("Story")).to(be_false)

    with it("should take a test run to be loaded on demand"):
        expect(self.fixture.practice.reading.is_on_demand("TestRun")).to(be_true)
