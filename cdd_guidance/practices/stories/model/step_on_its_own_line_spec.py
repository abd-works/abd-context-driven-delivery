"""Two scenarios of one file say a step in the same words, and one of them links a term in it. Each step stands on the line
of its own scenario. Looked for by its words, the linked one was found on the other's line, where every screen then opened
it and a comment on its own line found no step."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, SCENARIOS, Shop

_STORY = "sell-books/fill-cart/add-book-to-cart"
_LINK = "[Cart](../../../.context/domain-model.md#cart-aggregate-root-entity)"
_LINKED = f"*When* the Customer opens the {_LINK}"
_TEXT = FILES[SCENARIOS].replace("*When* the Customer adds Tiny Tales", "*When* the Customer opens the Cart", 1).replace(
    "#### Scenario: Open the Cart\n\n*When* the Customer opens the Cart", f"#### Scenario: Open the Cart\n\n{_LINKED}", 1
)

with description("a step that links a term, said in plain words by another scenario of its file"):
    with before.all:
        self.shop = Shop({**FILES, SCENARIOS: _TEXT})
        self.shop.graph.reads.open_files([self.shop.root / SCENARIOS])
        lines = _TEXT.splitlines()
        nodes = self.shop.graph.practices.named("stories").reading.in_graph
        self.said = {path: lines[nodes.node_at_path(f"{_STORY}/{path}").source.start_line - 1].strip() for path in ("add-one-book/step-2", "open-the-cart/step-1")}
        self.shop.call("step.unlink", file=SCENARIOS, read_path=f"{_STORY}/open-the-cart/step-1", relation="names", target="ordering/cart/cart")
        self.shop.call("step.rename", file=SCENARIOS, read_path=f"{_STORY}/open-the-cart/step-1", name="the Customer looks in the Cart")

    with it("should stand on the line of its own scenario"):
        expect(self.said).to(equal({"add-one-book/step-2": "*When* the Customer opens the Cart", "open-the-cart/step-1": _LINKED}))

    with it("should be edited there, the other scenario left as it was"):
        expect(self.shop.text(SCENARIOS)).to(equal(_TEXT.replace(_LINKED, "*When* the Customer looks in the Cart")))
