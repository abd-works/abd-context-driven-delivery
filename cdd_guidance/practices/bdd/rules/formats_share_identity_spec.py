"""formats-share-identity on a spec: two it blocks that carry one identity in one file are two nodes claiming to be one,
which a copied line makes, so the rule flags the copy and passes a spec whose blocks each carry their own."""

from mamba import description, it

from cdd_guidance.practices.bdd.rules.rule_examples import assert_bdd_source_pair

_SPEC = '''
from mamba import description, it


with description("a cart"):  # id:de-000001
    with it("should total the book's price"):  # id:ob-000002
        pass  # BDD: SIGNATURE

    with it("should hold one line for the book"):  # id:ob-{line}
        pass  # BDD: SIGNATURE
'''


with description("formats-share-identity on a spec"):
    with it("should flag a block that carries another block's identity, and pass one that carries its own"):
        assert_bdd_source_pair("formats-share-identity", _SPEC.format(line="000002"), _SPEC.format(line="000003"), filename="cart_spec.py")
