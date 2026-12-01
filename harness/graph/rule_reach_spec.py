"""The rules a refresh runs again: a refresh of a file checks the node rules again only on the nodes the change reaches,
the nodes read from the files it read and those one edge away from them, before the change and after it, and each
node whose facts or place changed; every other node keeps the violations found on it before. CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_empty, contain, equal, expect  # noqa: E402
from mamba import before, context, description, it  # noqa: E402

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files  # noqa: E402
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall  # noqa: E402
from harness.graph.rule_fixture import RuleFixture  # noqa: E402

_PRICE_LIST = "class PriceList:\n    def price(self, sku: str) -> int:\n        return len(sku)\n"
# A shop whose cart holds the price list it is handed, and a ledger nothing uses, whose operation takes five parameters.
_SHOP = {
    "shop/price_list.py": _PRICE_LIST,
    "shop/cart.py": (
        "from shop.price_list import PriceList\n\n\n"
        "class Cart:\n"
        "    def __init__(self, prices: PriceList) -> None:\n        self.prices = prices\n\n"
        "    def total(self, sku: str) -> int:\n        return self.prices.price(sku)\n"
    ),
    "shop/ledger.py": "class Ledger:\n    def record(self, day, amount, payer, payee, note):\n        return day\n",
}
_PRICE_LIST_IN_CENTS = _PRICE_LIST + "\n# priced in cents\n"


def _violations(fixture: RuleFixture) -> list[tuple[str, str, str]]:
    """Every violation on the fixture's nodes, as the node, the rule and the message, sorted."""
    nodes = fixture.practice.reading.in_graph.nodes()
    return sorted((node.node_id, violation.rule, violation.message) for node in nodes for violation in node.rules.violations)


def _checked_nodes(lines: list[str]) -> list[str]:
    """The names of the nodes whose rules a refresh's progress says it checked: ``clean_engineering · rules · 2/9 ·
    OoadClass Cart``."""
    return [line.rsplit(" ", 1)[-1] for line in lines if " · rules · " in line]


with description("a graph refreshed with one changed file") as self:
    with before.all:
        self.held = practice_from_files(_SHOP)
        price_list = self.held.root / "shop/price_list.py"
        price_list.write_text(_PRICE_LIST_IN_CENTS, encoding="utf-8")
        self.progress: list[str] = []
        with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.progress.append)):
            self.held.practice.reading.graph.refresh([str(price_list)])
        self.fresh = practice_from_files({**_SHOP, "shop/price_list.py": _PRICE_LIST_IN_CENTS})

    with it("should check the rules again on the nodes read from that file"):
        expect(_checked_nodes(self.progress)).to(contain("PriceList", "price"))

    with it("should check the rules again on a node one edge away from them"):
        expect(_checked_nodes(self.progress)).to(contain("Cart"))

    with it("should not check the rules again on a node the change does not reach"):
        expect([name for name in _checked_nodes(self.progress) if name in {"Ledger", "record"}]).to(be_empty)

    with it("should keep the violation found before on a node it does not check again"):
        expect([rule for node_id, rule, message in _violations(self.held) if node_id.endswith(":record:Ledger")]).to(contain("limit-operation-parameters"))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))
