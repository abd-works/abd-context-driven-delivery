"""formats-share-identity on a domain model: two aggregates that carry one identity in one document are two nodes
claiming to be one, which a copied heading makes, so the rule flags the copy and passes a model whose aggregates each
carry their own."""

from mamba import description, it

from cdd_guidance.practices.ddd.rules.rule_examples import EXAMPLE_PAIRS


with description("formats-share-identity on a domain model"):
    with it("should flag an aggregate that carries another aggregate's identity, and pass one that carries its own"):
        EXAMPLE_PAIRS["formats-share-identity"]()
