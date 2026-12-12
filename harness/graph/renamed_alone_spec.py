"""Whether two models a drawing draws differ in one node's name alone, so only its cells are drawn again."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from harness.graph.renamed_alone import RenamedAlone
from harness.guidance.practice_formats import DrawnPart

_WAS, _NOW = "sell/add", "sell/put"
_BEFORE = (DrawnPart("sell", "Sell"), DrawnPart(_WAS, "Add", ("user",)), DrawnPart("sell/add/pay", "Pay"), DrawnPart("sell/browse", "Browse"))


def _after(*changed: tuple[int, DrawnPart]) -> tuple[DrawnPart, ...]:
    """_BEFORE with sell/add renamed to Put, and each part of changed, by its turn, in place of the one there."""
    parts = [_BEFORE[0], DrawnPart(_NOW, "Put", ("user",)), DrawnPart("sell/put/pay", "Pay"), _BEFORE[3]]
    for turn, part in changed:
        parts[turn] = part
    return tuple(parts)


with description("a rename of a node between two models a drawing draws") as self:
    with it("should be found when the node's name and the paths of the nodes under it are all that differs"):
        expect(RenamedAlone.between(_BEFORE, _after(), _WAS, _NOW)).to(equal(RenamedAlone(_WAS, _NOW)))

    with it("should not be found when the node shows something else as well"):
        expect(RenamedAlone.between(_BEFORE, _after((1, DrawnPart(_NOW, "Put", ("system",)))), _WAS, _NOW)).to(be_none)

    with it("should not be found when another node changed"):
        expect(RenamedAlone.between(_BEFORE, _after((3, DrawnPart("sell/browse", "Browse", ("user",)))), _WAS, _NOW)).to(be_none)

    with it("should not be found when a node was added"):
        expect(RenamedAlone.between(_BEFORE, (*_after(), DrawnPart("sell/look", "Look")), _WAS, _NOW)).to(be_none)

    with context("where another node has a name of the renamed node"):
        with before.each:
            self.others = [DrawnPart("stock/browse", "Add"), DrawnPart("stock/browse", "Put"), DrawnPart("stock/put", "Browse")]

        with it("should not be found, whether its old name, its new name or the last part of its path"):
            found = [RenamedAlone.between((*_BEFORE[:3], other), _after((3, other)), _WAS, _NOW) for other in self.others]
            expect(found).to(equal([None, None, None]))
