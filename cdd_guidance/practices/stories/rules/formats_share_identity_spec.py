"""formats-share-identity on a story map: two stories that carry one identity in one file are two nodes claiming to be
one, which a copied line makes, so the rule flags the copy and passes a map whose stories each carry their own."""

from mamba import description, it

from cdd_guidance.practices.stories.rules.rule_examples import EXAMPLE_PAIRS


with description("formats-share-identity on a story map"):
    with it("should flag a story that carries another story's identity, and pass one that carries its own"):
        EXAMPLE_PAIRS["formats-share-identity"]()
