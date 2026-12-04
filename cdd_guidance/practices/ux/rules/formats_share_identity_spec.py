"""formats-share-identity on a UX map: two screens that carry one identity in one ux.json are two nodes claiming to be
one, which a copied record makes, so the rule flags the copy and passes a map whose screens each carry their own."""

from mamba import description, it

from cdd_guidance.practices.ux.rules.rule_examples import EXAMPLE_PAIRS


with description("formats-share-identity on a UX map"):
    with it("should flag a screen that carries another screen's identity, and pass one that carries its own"):
        EXAMPLE_PAIRS["formats-share-identity"]()
