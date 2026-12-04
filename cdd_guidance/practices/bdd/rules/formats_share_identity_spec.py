"""formats-share-identity on a spec: two it blocks that carry one identity in one file are two nodes claiming to be one,
which a copied line makes, so the rule flags the copy and passes a spec whose blocks each carry their own."""

from mamba import description, it

from cdd_guidance.practices.bdd.rules.rule_examples import EXAMPLE_PAIRS


with description("formats-share-identity on a spec"):
    with it("should flag a block that carries another block's identity, and pass one that carries its own"):
        EXAMPLE_PAIRS["formats-share-identity"]()
