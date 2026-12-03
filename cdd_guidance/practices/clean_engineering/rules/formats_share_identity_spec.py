"""formats-share-identity on code: two classes that carry one identity in one file are two nodes claiming to be one,
which a copied declaration makes, so the rule flags the copy and passes code whose classes each carry their own."""

from mamba import description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from harness.graph.rule_fixture import RuleFixture, RulePair

_LEDGER = (
    "class Ledger:  # id:cl-000001\n"
    "    def total(self) -> int:\n"
    "        return 1\n"
    "\n"
    "\n"
    "class Entry:  # id:cl-{entry}\n"
    "    def amount(self) -> int:\n"
    "        return 2\n"
)


with description("formats-share-identity on code"):
    with it("should flag a class that carries another class's identity, and pass one that carries its own"):
        RulePair(
            BY_SLUG["formats-share-identity"],
            RuleFixture(CleanEngineering, {"shop/ledger.py": _LEDGER.format(entry="000001")}),
            RuleFixture(CleanEngineering, {"shop/ledger.py": _LEDGER.format(entry="000002")}),
        ).check()
