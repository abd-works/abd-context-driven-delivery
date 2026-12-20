"""The CDD tool's rules on the Clean Engineering practice, each proven through the graph a validate run checks: a failing
example the rule reports and a repaired one it passes. A checked rule's findings are violations; a judged rule's are the
places it lists for a judge, so its failing example is a place listed and its repaired one a place left out. A shelf
of books stands for a domain class, and a shop app of panel/apps/ for the app that draws it."""

from expects import be_empty, contain, equal, expect, have_len
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool among them
from cdd_guidance.patterns.cdd_tool.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun

_PROGRESS = {
    "harness/__init__.py": "",
    "harness/agent_tools/__init__.py": "",
    "harness/agent_tools/progress.py": "def report_progress(message: str) -> None:\n    pass\n",
}

_SHELF = '''from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.progress import report_progress
from harness.installation.data_class import language_adapter
from harness.mcp.mcp_annotations import long_call, mcp, waits_for_news
from store.shop.stock import Stock


@language_adapter(language="typescript")
@agent_toolset
class Shelf:
    @long_call
    @mcp
    @agent_tool
    def restock(self) -> None:
        self._count_each()

    def _count_each(self) -> None:
        {count}

    @mcp
    @agent_tool
    def take(self, stock: Stock) -> None:
        {take}

    @mcp
    @agent_tool
    def show(self) -> None:
        pass

    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    def show_after(self, version: int) -> None:
        pass
'''
_STOCK = "class Stock:\n    def remove(self) -> None:\n        pass\n"
# Each step of a long call reported, and a take that hands the decision to the stock.
_COUNTED = "report_progress('counted')"
_TAKEN = "stock.remove()"
# A long call that never reports, and a take that finds the stock and decides beside it.
_COUNTED_SILENTLY = "pass"
_TAKEN_AND_DECIDED = "if stock:\n            stock.remove()"

_ROOT = '''import {{ ShelfClientGenerated }} from '@cdd/store/shop/shelf'
import {{ CddConnection }} from '@cdd/cdd-connection'

export class ShopRoot {{
  {field}
  shelf(api: string): ShelfClientGenerated {{
    {body}
    return ShelfClientGenerated.named(api, 'front')
  }}
}}
'''
_PAGE = '''import {{ ShelfViewGenerated }} from '@cdd/store/shop/shelf-views'

export function ShopPage(props: {{ client: string, api: {{ post: (path: string, body: object) => void }} }}) {{
  {body}
  return <ShelfViewGenerated client={{props.client}} />
}}
'''
_FAULTY_ROOT = _ROOT.format(field="private readonly cdd = new CddConnection()\n  private readonly books = new Map<string, string>()", body="this.cdd.call('shelf.show', {})")
# A root that holds the generated clients it makes, one in a field it sets, as PanelPanes holds its layout, and one in a
# parameter given a default, as FilesPage holds its fix sending: each field's type is a client the file imports.
_REPAIRED_ROOT = _ROOT.format(field=(
    "private readonly front: ShelfClientGenerated;\n"
    "  constructor(api: string, private readonly back: ShelfClientGenerated = new ShelfClientGenerated(api)) {\n"
    "    this.front = new ShelfClientGenerated(api);\n"
    "  }"
), body="")
_FAULTY_PAGE = _PAGE.format(body=(
    "const [books, setBooks] = useState([])\n"
    "  if (props.client) { props.api.post('/shelf/front/show', {}) }\n"
    "  try { setBooks([]) } catch (failure) { }"
))
_REPAIRED_PAGE = _PAGE.format(body="")


def _files(count: str, take: str, root: str, page: str) -> dict[str, str]:
    return {
        **_PROGRESS,
        "store/__init__.py": "",
        "store/shop/__init__.py": "",
        "store/shop/stock.py": _STOCK,
        "store/shop/shelf.py": _SHELF.format(count=count, take=take),
        "panel/apps/shop_app/shop-root.ts": root,
        "panel/apps/shop_app/shop-page.tsx": page,
    }


def _loaded(files: dict[str, str]) -> RuleFixture:
    fixture = RuleFixture(CleanEngineering, files)
    fixture.practice.reading.graph.set_overlays(["cdd_tool"])
    return fixture


def _hits(fixture: RuleFixture, slug: str) -> list[str]:
    return SchemaRuleRun(BY_SLUG[slug], fixture.context).hits()


with description("the CDD tool's rules on the code") as self:
    with before.all:
        self.faulty = _loaded(_files(_COUNTED_SILENTLY, _TAKEN_AND_DECIDED, _FAULTY_ROOT, _FAULTY_PAGE))
        self.repaired = _loaded(_files(_COUNTED, _TAKEN, _REPAIRED_ROOT, _REPAIRED_PAGE))

    with after.all:
        self.faulty = None
        self.repaired = None

    with context("report-progress-on-long-calls, checked"):
        with it("should report a long call none of whose calls reaches report_progress"):
            expect(_hits(self.faulty, "report-progress-on-long-calls")).to(have_len(1))

        with it("should pass a long call that reports through the operation it calls"):
            expect(_hits(self.repaired, "report-progress-on-long-calls")).to(be_empty)

        with it("should pass a long call that only holds its call open to wait for news, which has no steps to report"):
            expect(" ".join(_hits(self.faulty, "report-progress-on-long-calls"))).not_to(contain("show_after"))

        with it("should be checked"):
            expect(BY_SLUG["report-progress-on-long-calls"].requires_judge).to(equal(False))

    with context("one-class-per-object, checked"):
        with it("should report a root that calls a tool by its name and a page that posts to a route by hand"):
            expect(sorted(hit.split("` ")[1].split(" `")[0] for hit in _hits(self.faulty, "one-class-per-object"))).to(equal(["calls the tool", "posts to the route"]))

        with it("should pass an app that reaches the shelf only through its generated client and view"):
            expect(_hits(self.repaired, "one-class-per-object")).to(be_empty)

        with it("should be checked"):
            expect(BY_SLUG["one-class-per-object"].requires_judge).to(equal(False))

    with context("domain-lives-in-python, judged"):
        with it("should list a page that branches"):
            expect(_hits(self.faulty, "domain-lives-in-python")).to(have_len(1))

        with it("should list no page that only draws"):
            expect(_hits(self.repaired, "domain-lives-in-python")).to(be_empty)

    with context("tool-stays-thin, judged"):
        with it("should list a tool that calls another object and decides as well"):
            expect(_hits(self.faulty, "tool-stays-thin")).to(have_len(1))

        with it("should list no tool that only calls the object it found"):
            expect(_hits(self.repaired, "tool-stays-thin")).to(be_empty)

    with context("state-lives-behind-the-tool, judged"):
        with it("should list the root's field that holds no client and the page's state"):
            expect(_hits(self.faulty, "state-lives-behind-the-tool")).to(have_len(3))

        with it("should list nothing for an app that keeps no state of its own"):
            expect(_hits(self.repaired, "state-lives-behind-the-tool")).to(be_empty)

    with context("fail-loud-on-mcp, judged"):
        with it("should list a page that catches a failure and goes on"):
            expect(_hits(self.faulty, "fail-loud-on-mcp")).to(have_len(1))

        with it("should list no page that catches nothing"):
            expect(_hits(self.repaired, "fail-loud-on-mcp")).to(be_empty)

    with context("calls-answer-in-ten-seconds, judged"):
        with it("should list each operation allowed a long call, and no held wait for news, which is long by its nature"):
            expect(_hits(self.repaired, "calls-answer-in-ten-seconds")).to(equal([
                "`restock` is annotated @long_call, so it may take ten minutes; read whether its work takes minutes by its nature."
            ]))

    with context("views-start-from-the-generated-view, judged"):
        with it("should list an app whose page draws a generated view itself"):
            expect(_hits(self.repaired, "views-start-from-the-generated-view")).to(contain(
                "`ShopPage` draws the generated view ShelfViewGenerated itself; read whether it is placed in a pane of the app's own page or shipped as the app."
            ))

    with context("edits-go-through-operations, judged"):
        with it("should list no generated view, whose editable fields the installer takes from the operations"):
            expect(_hits(self.repaired, "edits-go-through-operations")).to(be_empty)

    with context("every rule of its Shared rules on the code"):
        with it("should say which rules a judge decides"):
            expect(sorted(slug for slug, rule in BY_SLUG.items() if not rule.requires_judge)).to(equal(["one-class-per-object", "report-progress-on-long-calls"]))
