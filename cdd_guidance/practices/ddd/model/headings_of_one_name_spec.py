"""A domain model of the bookshop that heads two aggregates, or two nested bounded contexts, by one name. A link opens
the second's heading by its number, `#basket-1`, so each edit keeps every link on the heading it opened. Each edit is
made once for its context, so each example only reads what it wrote."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CONTEXT_FILES, DOCUMENT, ORDER_PY, DomainOnGraph

# Seed: Catalogue has a Basket too; Order integrates with it, and it reacts to OrderPlaced beside Ordering's Basket.
_SHELF_BASKET = "### Basket\n\nBooks put aside.\n\n#### Basket <<Aggregate Root>> <<Entity>>\n\n------\n+ shelfId: ShelfId\n\nconsumes events:\n  - OrderPlaced\n\n"
_TWO_BASKETS = (
    BOOKSHOP.replace("## Event Map", f"{_SHELF_BASKET}## Event Map")
    .replace("→ [Catalogue · Book](#book)", "→ [Catalogue · Basket](#basket-1)")
    .replace("consumed by [Basket](#basket)", "consumed by [Basket](#basket), [Basket](#basket-1)")
)


def _nested(name: str, holder: str) -> str:
    """A context called name, part of the one whose heading the link holder opens, that keeps one aggregate, Bin."""
    return f"## {name} | custom\n\n**Part of:** {holder}\n\nWhere copies are kept.\n\n### Bin\n\n#### Bin <<Aggregate Root>> <<Entity>>\n\n------\n+ binId: BinId\n\n"


# Seed: Ordering and Catalogue each have a Stock nested in them, and each Stock a Depot nested in it.
_TWO_STOCKS = BOOKSHOP.replace(
    "## Catalogue",
    _nested("Stock", "[Ordering](#ordering--custom)") + _nested("Depot", "[Stock](#stock--custom)") + "## Catalogue",
).replace("## Event Map", _nested("Stock", "[Catalogue](#catalogue)") + _nested("Depot", "[Stock](#stock--custom-1)") + "## Event Map")


class _EditedModel:
    """The bookshop with the domain model text once one tool edited the node at path: each line of the domain model the
    edit changed, what the edit refused, if it did, and what the graph holds that a fresh read does not give; beside
    each context's own file and the code of Order when with_own_files."""

    def __init__(self, text: str, path: str, tool: str, *arguments: str, with_own_files: bool = False) -> None:
        self.shop = DomainOnGraph(text=text, **({"code": ORDER_PY, "context_files": CONTEXT_FILES} if with_own_files else {}))
        self.refusal = ""
        try:
            self.shop.edited(path, tool, *arguments)
        except Exception as refused:  # noqa: BLE001 - every refusal a tool gives
            self.refusal = f"{type(refused).__name__}: {refused}"
        held, read = [*self.shop.held, *self.shop.ids], [*self.shop.read_afresh, *self.shop.ids_read_afresh]
        self.unlike_a_fresh_read = [each for each in held if each not in read] + [each for each in read if each not in held]
        self.text = self.shop.texts()[DOCUMENT]
        self.links = [line.strip() for line in self.text.splitlines() if "](#" in line]


with description("a domain model with two headings of one name"):
    with context("with two aggregates of one name"):
        with before.all:
            self.first_renamed = _EditedModel(_TWO_BASKETS, "ordering/basket", "rename", "Cart")
            self.first_removed = _EditedModel(_TWO_BASKETS, "ordering/basket", "remove")
            self.second_renamed = _EditedModel(_TWO_BASKETS, "catalogue/basket", "rename", "Cart")
            self.second_removed = _EditedModel(_TWO_BASKETS, "catalogue/basket", "remove")
            self.every = [self.first_renamed, self.first_removed, self.second_renamed, self.second_removed]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should open the second's heading without its number once the first is renamed or removed"):
            placed = "- OrderPlaced: emitted by [Order](#order); consumed by"
            expect(self.first_renamed.links).to(equal(["- → [Catalogue · Basket](#basket)", f"{placed} [Cart](#cart), [Basket](#basket)"]))
            expect(self.first_removed.links).to(equal(["- → [Catalogue · Basket](#basket)", f"{placed} [Basket](#basket)"]))

        with it("should keep the links to the first when the second is renamed or removed"):
            placed = "- OrderPlaced: emitted by [Order](#order); consumed by"
            expect(self.second_renamed.links).to(equal(["- → [Catalogue · Cart](#cart)", f"{placed} [Basket](#basket), [Cart](#cart)"]))
            expect(self.second_removed.links).to(equal([f"{placed} [Basket](#basket)"]))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([(each.refusal, each.unlike_a_fresh_read) for each in self.every]).to(equal([("", [])] * len(self.every)))

    with context("with two nested bounded contexts of one name"):
        with before.all:
            self.first_renamed = _EditedModel(_TWO_STOCKS, "ordering/stock", "rename", "Store")
            self.first_removed = _EditedModel(_TWO_STOCKS, "ordering/stock", "remove", with_own_files=True)
            self.second_renamed = _EditedModel(_TWO_STOCKS, "catalogue/stock", "rename", "Store", with_own_files=True)
            self.described = _EditedModel(_TWO_STOCKS, "catalogue/stock/bin", "edit_description", "Never over its size.")
            self.added_alike = _EditedModel(BOOKSHOP, "catalogue", "new_bounded_context", "Ordering", "custom", "Where copies are ordered.")
            self.barred = [_EditedModel(BOOKSHOP, "catalogue", tool, "Prices | custom") for tool in ("new_bounded_context", "new_context_after", "rename")]
            # Card 2f2d22bae63b: a context taken out of the one it is nested in stands at the top, at its name alone.
            self.taken_to_top = _EditedModel(self.added_alike.text, "catalogue/ordering", "move_to_top")
            self.unbarred = [self.first_renamed, self.first_removed, self.second_renamed, self.described, self.added_alike]
            self.every = [*self.unbarred, *self.barred, self.taken_to_top]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should keep each context nested in one of them under the one it is part of"):
            def parts(edited: _EditedModel) -> list[str]:
                return [line for line in edited.links if line.startswith("**Part of:**")]

            ordering, catalogue = "**Part of:** [Ordering](#ordering--custom)", "**Part of:** [Catalogue](#catalogue)"
            expect(parts(self.first_renamed)).to(equal([ordering, "**Part of:** [Store](#store--custom)", catalogue, "**Part of:** [Stock](#stock--custom)"]))
            expect(parts(self.first_removed)).to(equal([catalogue, "**Part of:** [Stock](#stock--custom)"]))
            expect(parts(self.second_renamed)).to(equal([ordering, "**Part of:** [Stock](#stock--custom)", catalogue, "**Part of:** [Store](#store--custom)"]))

        with it("should write an edit of the second on the second's own lines"):
            first, second = _TWO_STOCKS.split("## Catalogue")
            expect(self.described.text).to(equal(f"{first}## Catalogue{second.replace('### Bin', '### Bin' + chr(10) * 2 + 'Never over its size.', 1)}"))

        with it("should hold a new one named like a context elsewhere as a node of its own"):
            expect([self.added_alike.shop.node(path).name for path in ("ordering", "catalogue/ordering")]).to(equal(["Ordering", "Ordering"]))
            expect(self.added_alike.text).to(contain("## Ordering | custom\n\n**Part of:** [Catalogue](#catalogue)\n\nWhere copies are ordered.\n"))

        with it("should refuse to take one to the top beside a context of its name, and write nothing"):
            expect(self.taken_to_top.refusal).to(contain("NodeNotMovable", "already holds ordering"))
            expect(self.taken_to_top.text).to(equal(self.added_alike.text))

        with it("should refuse a name that holds an owner after a bar, and write nothing"):
            for each in self.barred:
                expect(each.refusal).to(contain("AggregateRuleBroken", "'Prices | custom' holds `|`"))
                expect(each.text).to(equal(BOOKSHOP))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([(each.refusal, each.unlike_a_fresh_read) for each in self.unbarred]).to(equal([("", [])] * len(self.unbarred)))
