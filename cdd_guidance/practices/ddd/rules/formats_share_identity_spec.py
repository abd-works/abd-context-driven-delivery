"""formats-share-identity on a domain model: two aggregates that carry one identity in one document are two nodes
claiming to be one, which a copied heading makes, so the rule flags the copy and passes a model whose aggregates each
carry their own."""

from mamba import description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.rules import BY_SLUG
from harness.graph.rule_fixture import RuleFixture, RulePair

_MODEL = (
    "# Shop\n"
    "\n"
    "## Ordering | Sales <!-- id:bo-000001 -->\n"
    "\n"
    "Takes orders.\n"
    "\n"
    "### Order <!-- id:ag-000002 -->\n"
    "\n"
    "Keeps its lines priced.\n"
    "\n"
    "### Invoice <!-- id:ag-{invoice} -->\n"
    "\n"
    "Bills a placed order.\n"
)


with description("formats-share-identity on a domain model"):
    with it("should flag an aggregate that carries another aggregate's identity, and pass one that carries its own"):
        RulePair(
            BY_SLUG["formats-share-identity"],
            RuleFixture(Ddd, {".context/domain-model.md": _MODEL.format(invoice="000002")}),
            RuleFixture(Ddd, {".context/domain-model.md": _MODEL.format(invoice="000003")}),
        ).check()
