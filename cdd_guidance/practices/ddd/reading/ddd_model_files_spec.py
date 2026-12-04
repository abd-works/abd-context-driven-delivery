"""Which code holds none of DDD's model, as the knowledge graph read it: code Clean Engineering read classes from, in
which DDD found no building block, is no file of a DDD fidelity, though a DDD pattern names its folder. The graph
decides it, so DDD's claim on a file is read from its text only while the graph has not read the file."""

from expects import be_false, be_true, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.ddd import Ddd
from harness.graph.rule_fixture import RuleFixture

_PLAIN = "class Receipt:\n    total: int\n\n    def print_out(self):\n        return self.total\n"
_AGGREGATE_ROOT = '@aggregate_root\nclass Cart:\n    """<<Aggregate Root>>"""\n    id: str\n\n    def check_out(self):\n        return self.id\n'


with description("the code DDD's reading holds none of its model in") as self:
    with before.all:
        # The fixture is kept, since its folder holds the code and goes when it does.
        self.fixture = RuleFixture(Ddd, {"src/receipt.py": _PLAIN, "src/cart.py": _AGGREGATE_ROOT, "notes/todo.py": _PLAIN})
        self.reading = self.fixture.practice.reading

    with it("should hold none of its model in code Clean Engineering read with no building block in it"):
        expect(self.reading.holds_none_of_its_model(self.fixture.root / "src" / "receipt.py")).to(be_true)

    with it("should hold its model in code holding a building block"):
        expect(self.reading.holds_none_of_its_model(self.fixture.root / "src" / "cart.py")).to(be_false)

    with it("should not answer for a file the graph did not read"):
        expect(self.reading.holds_none_of_its_model(self.fixture.root / "docs" / "unread.py")).to(be_false)
