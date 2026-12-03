"""formats-share-identity on a story map: two stories that carry one identity in one file are two nodes claiming to be
one, which a copied line makes, so the rule flags the copy and passes a map whose stories each carry their own."""

from mamba import description, it

from cdd_guidance.practices.stories.rules import BY_SLUG
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture, RulePair

_MAP = (
    "# (E) Sell Books <!-- id:ep-000001 -->\n"
    "## (E) Take Orders <!-- id:ep-000002 -->\n"
    "### (S) Customer --> Place Order <!-- id:st-000003 -->\n"
    "### (S) Customer --> Cancel Order <!-- id:st-{cancel} -->\n"
)


with description("formats-share-identity on a story map"):
    with it("should flag a story that carries another story's identity, and pass one that carries its own"):
        RulePair(
            BY_SLUG["formats-share-identity"],
            RuleFixture(Stories, {".context/story-map.md": _MAP.format(cancel="000003")}),
            RuleFixture(Stories, {".context/story-map.md": _MAP.format(cancel="000004")}),
        ).check()

