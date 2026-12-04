"""formats-share-identity on a UX map: two screens that carry one identity in one ux.json are two nodes claiming to be
one, which a copied record makes, so the rule flags the copy and passes a map whose screens each carry their own."""

import json

from mamba import description, it

from cdd_guidance.practices.ux.rules import BY_SLUG
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.rule_fixture import RuleFixture, RulePair


def _map(cart: str) -> str:
    screens = [{"identity": "sc-000001", "name": "Catalog", "regions": []}, {"identity": f"sc-{cart}", "name": "Cart", "regions": []}]
    return json.dumps({"name": "ordering", "screens": screens}, indent=2)


with description("formats-share-identity on a UX map"):
    with it("should flag a screen that carries another screen's identity, and pass one that carries its own"):
        RulePair(
            BY_SLUG["formats-share-identity"],
            RuleFixture(Ux, {"ux/ux.json": _map("000001")}),
            RuleFixture(Ux, {"ux/ux.json": _map("000002")}),
        ).check()
