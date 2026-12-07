import json
import shutil
import tempfile
from pathlib import Path

from expects import be_empty, contain, equal, expect, have_len
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401  (registers the practices the fixture reads)
from cdd_guidance.practices.stories.stories import Stories
from harness.e2e_review.e2e_story_tree import E2eStoryTree
from harness.graph.rule_fixture import RuleFixture

_MAP = ("# (E) Sell Books <!-- id:ep-000001 -->\n## (E) Take Orders <!-- id:ep-000002 -->\n"
        "### (S) Customer --> Gift Order <!-- id:st-000003 -->\n### (S) Customer --> Return Order <!-- id:st-000008 -->\n")
_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"
_SCENARIOS = ("# Sub-epic: Take Orders\n\n## Story: Gift Order <!-- id:st-000003 -->\n\n#### Scenario: Gift an order <!-- id:sc-000004 -->\n\n"
              "*Given* a Customer <!-- id:gi-000005 -->\n*When* the Customer gifts it <!-- id:wh-000006 -->\n*Then* it ships <!-- id:th-000007 -->\n")
_UI_SPEC_FILE = "story_tests/sell-books/take-orders/take-orders.story.ui.spec.ts"
_UI_SPEC = """import { step, test } from './story-ui'

test.describe('Gift Order', () => {  // id:st-000003
  test('Gift an order', async ({ page }) => {  // id:sc-000004
    await step(page, 'Given a Customer', () => { seedCustomer() })
    await step(page, 'When the Customer gifts it', async () => { await page.click('x') })
    await step(page, 'Then it ships', async () => { await expect(page).toHaveTitle('y') })
  })
})
"""
_RUN = ".sessions/local/e2e-test-results/sell-books/take-orders/run-1/results.json"
_RESULTS = json.dumps([{"key": "Gift Order › Gift an order › 2 When the Customer gifts it", "step": "When the Customer gifts it", "screenshot": "screens/2.png",
                        "by": "run by a test", "result": "pass", "place": f"{_UI_SPEC_FILE}:6"}])


with description("the story tree of the end-to-end runs, read from the knowledge graph") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {"story-map.md": _MAP, _SCENARIOS_FILE: _SCENARIOS, _UI_SPEC_FILE: _UI_SPEC, _RUN: _RESULTS})
        self.graph = self.fixture.practice.reading.graph
        in_graph = self.fixture.practice.reading.in_graph
        self.step = next(node for node in in_graph.nodes("When"))
        self.graph.edges.relate("shownOn", self.step, next(node for node in in_graph.nodes("Story") if node.name == "Return Order"))
        self.results = Path(tempfile.mkdtemp(prefix="e2e-tree-"))
        self.written = E2eStoryTree(self.graph, self.fixture.root).write(self.results)
        self.tree = json.loads(self.written.read_text(encoding="utf-8"))
        self.sub_epic = self.tree["sub_epics"][0]

    with after.all:
        shutil.rmtree(self.results, ignore_errors=True)

    with context("with a sub-epic whose story tests sit in its folder"):
        with it("should write the tree beside the runs"):
            expect(self.written).to(equal(self.results / "story-tree.json"))

        with it("should name the sub-epic by its folder under story_tests"):
            expect(self.sub_epic["folder"]).to(equal("sell-books/take-orders"))

        with it("should name the sub-epic as the story map does"):
            expect([self.sub_epic["epic"]["name"], self.sub_epic["name"]]).to(equal(["Sell Books", "Take Orders"]))

        with it("should keep a story that has no scenario yet"):
            expect([story["name"] for story in self.sub_epic["stories"]]).to(equal(["Gift Order", "Return Order"]))

        with it("should give each step its path"):
            expect([step["path"] for step in self._steps()]).to(equal(["sell-books/take-orders/gift-order/gift-an-order/step-1", "sell-books/take-orders/gift-order/gift-an-order/step-2", "sell-books/take-orders/gift-order/gift-an-order/step-3"]))

        with it("should place each step at its line in its scenarios file"):
            expect(self._steps()[1]["place"]).to(equal(f"{_SCENARIOS_FILE}:8"))

        with it("should give each test run of the sub-epic its report"):
            expect(self.sub_epic["runs"][0]["report"]).to(equal(".sessions/local/e2e-test-results/sell-books/take-orders/run-1/report.html"))

        with it("should give each result the path of the step it tested"):
            expect(self.sub_epic["runs"][0]["results"]).to(equal([{"key": "Gift Order › Gift an order › 2 When the Customer gifts it", "step": "sell-books/take-orders/gift-order/gift-an-order/step-2"}]))

        with it("should link a step to what its relationship edges reach"):
            expect(self._steps()[1]["links"]).to(contain({"kind": "shownOn", "type": "Story", "name": "Return Order", "owner": "", "place": "story-map.md:4"}))

        with it("should link a step with no relationship edge to nothing"):
            expect(self._steps()[0]["links"]).to(be_empty)

    with context("with no story tests on the graph"):
        with it("should write no sub-epic"):
            empty = RuleFixture(Stories, {"story-map.md": _MAP})
            written = E2eStoryTree(empty.practice.reading.graph, empty.root).write(self.results / "empty")
            expect(json.loads(written.read_text(encoding="utf-8"))["sub_epics"]).to(have_len(0))

    def _steps(self) -> list[dict]:
        return self.sub_epic["stories"][0]["scenarios"][0]["steps"]
