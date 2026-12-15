"""Which link of a building block its tools take, as the DDD schema says: the one relation of its kind, and no edit that
leaves a block without a link the schema requires, such as the root a repository keeps."""

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import DOCUMENT, DomainOnGraph, refusal_of

_REPOSITORY, _ROOT = "ordering/order/order-repository", "ordering/order/order"


with description("the links of a building block") as self:
    with before.all:
        self.shop = DomainOnGraph()

    with after.all:
        self.shop.removed()

    with context("with the root a repository keeps linked no more"):
        with it("should refuse it, giving the relink that has it keep another, writing no line"):
            expect(refusal_of(self.shop, _REPOSITORY, "unlink", "accesses", _ROOT)).to(equal(
                f"cannot unlink DomainClass 'OrderRepository' from '{_ROOT}' by accesses: it is the last, and the ddd schema requires one; to lead it to another "
                f'Entity root, relink it: domain-class.relink {{"file": "{DOCUMENT}", "read_path": "{_REPOSITORY}", "relation": "accesses", "old": "{_ROOT}", '
                '"new": "<the path of another Entity root>"}'
            ))

    with context("with a link of a relation blocks of another kind have"):
        with it("should refuse it, naming the relations of its kind, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/order-factory", "link", "judges", _ROOT)).to(equal(
                f"cannot link DomainClass 'OrderFactory' to '{_ROOT}' by judges: the ddd schema gives a Factory no judges; it gives it dependsOn and creates"
            ))
