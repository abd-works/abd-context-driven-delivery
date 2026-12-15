import json
import shutil
from pathlib import Path

from expects import be_empty, be_false, contain, equal, expect, have_len
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401  (registers the practices the fixture reads)
from cdd_guidance.practices.stories.stories import Stories
from harness.e2e_review.e2e_story_tree import E2eStoryTree
from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = ("# (E) Sell Books\n## (E) Take Orders\n"
        "### (S) Customer --> Gift Order\n### (S) Customer --> Return Order\n")
_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"
_SCENARIOS = ("# Sub-epic: Take Orders\n\n## Story: Gift Order\n\n#### Scenario: Gift an order\n\n"
              "*Given* a Customer\n*When* the Customer gifts it\n*Then* it ships\n")
_UI_SPEC_FILE = "story_tests/sell-books/take-orders/take-orders.story.ui.spec.ts"
_UI_SPEC = """import { step, test } from './story-ui'

test.describe('Gift Order', () => {
  test('Gift an order', async ({ page }) => {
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
        self.results = Path(SPEC_FOLDERS.made(prefix="e2e-tree-"))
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

    with context("from a graph opened by names, which holds no scenario until its file is read"):
        with before.all:
            folder = SPEC_FOLDERS.temporary()
            root = Path(folder.name).resolve()
            termed = _SCENARIOS.replace("gifts it", "gifts the [Order](../../../.context/domain-model.md#order-aggregate-root-entity)")
            unrun = "story_tests/sell-books/keep-shop/keep_shop_story.test.md"
            files = {".context/story-map.md": _MAP + "## (E) Keep Shop\n### (S) Clerk --> Count Books\n", _SCENARIOS_FILE: termed, _UI_SPEC_FILE: _UI_SPEC, _RUN: _RESULTS,
                     ".context/domain-model.md": "# Shop\n\n## Ordering\n\n### Order\n\n#### Order <<Aggregate Root>> <<Entity>>\n\n- `+total: Number` - what it costs\n",
                     unrun: "# Sub-epic: Keep Shop\n\n## Story: Count Books\n\n#### Scenario: Count them\n\n*Given* a Clerk\n"}
            for file, text in files.items():
                (root / file).parent.mkdir(parents=True, exist_ok=True)
                (root / file).write_text(text, encoding="utf-8")
            graph = Graph(PRACTICE_CATALOGUE.create_all())
            graph.reads.open_names(root)
            self.named = json.loads(E2eStoryTree(graph, root).write(self.results / "named").read_text(encoding="utf-8"))["sub_epics"]
            self.was_unrun_read = graph.reads.has_read(root / unrun)
            folder.cleanup()

        with it("should hold the scenarios and steps of each sub-epic with browser story tests"):
            steps = [step["text"] for step in self.named[0]["stories"][0]["scenarios"][0]["steps"]]
            expect(([sub_epic["folder"] for sub_epic in self.named], steps)).to(equal((["sell-books/take-orders"], ["given a Customer", "when the Customer gifts the Order", "then it ships"])))

        with it("should link a step to the class its term leads to"):
            links = self.named[0]["stories"][0]["scenarios"][0]["steps"][1]["links"]
            expect([(link["kind"], link["name"]) for link in links]).to(contain(("names", "Order")))

        with it("should give the runs of the sub-epic"):
            expect([run["name"] for run in self.named[0]["runs"]]).to(equal(["run-1"]))

        with it("should read no scenarios file of a sub-epic with no browser story test"):
            expect(self.was_unrun_read).to(be_false)

    def _steps(self) -> list[dict]:
        return self.sub_epic["stories"][0]["scenarios"][0]["steps"]
