"""The files an edit of an aggregate or a bounded context takes along on the bookshop: the folder of an aggregate's code,
the imports that reach it, the lines of code that name its place and a context's own file. Each edit is made once for its
context, so each example only reads what it wrote."""

import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, CODE, CONTEXT_FILES, DOCUMENT, ORDER_PY, DomainOnGraph, DomainOpenedByNames

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_ORDERING_FILE = "ordering/.context/bounded-context.md"
_CATALOGUE_FILE = "catalogue/.context/bounded-context.md"
# Seed: the bookshop with a third context, Stock, that has no file of its own, and so no folder.
_WITH_STOCK = BOOKSHOP.replace("## Event Map", "## Stock | custom\n\nWhere copies are kept.\n\n### Bin\n\n#### Bin <<Aggregate Root>> <<Entity>>\n\n------\n+ binId: BinId\n\n## Event Map")
# Seed: code beside Order that imports Basket in each way Python has, but by its whole dotted name.
_USES = "ordering/order/uses.py"
_USES_PY = """from ordering import basket, order
from ordering.basket.basket import Basket
from ..basket.basket import (
    Basket as Other,
)
import ordering.basket.basket as b
"""

# Seed: Order in TypeScript, and what imports it through each path alias a tsconfig gives: of the context's folder, of the
# project's, and of the aggregate's own folder; beside a package and an alias that leads elsewhere.
_ORDER_TS = "ordering/order/order.ts"
_BESIDE = {"ui/elsewhere.ts": "import { order } from 'order';\nimport { Basket } from '@ordering/basket/order';\n"}
_SCRIPTS = {
    _ORDER_TS: "/** Module: Ordering | custom / Order */\n@AggregateRoot()\nexport class Order {}\n",
    "ui/in_context.ts": "import { Order } from '@ordering/order/order';\n",
    "ui/in_project.tsx": 'import { Order } from "@/ordering/order/order";\n',
    "ui/in_folder.ts": "import { Order } from '@o/order';\n",
    **_BESIDE,
}
_TSCONFIG = '{"compilerOptions": {"baseUrl": ".", "paths": {"@ordering/*": ["ordering/*"], "@o/*": ["ordering/order/*"], "@/*": ["./*"]}}}\n'


def _importing_after(tool: str, *arguments: str) -> dict[str, str]:
    """Each script beside Order in TypeScript, as it stands once tool edited the aggregate."""
    shop = DomainOnGraph(context_files=CONTEXT_FILES, other_code=_SCRIPTS)
    (shop.root / "tsconfig.json").write_text(_TSCONFIG, encoding="utf-8")
    shop.edited("ordering/order", tool, *arguments)
    importing = {file: (shop.root / file).read_text(encoding="utf-8") for file in _SCRIPTS if file != _ORDER_TS}
    shop.removed()
    return importing


class _EditedCode:
    """The bookshop with the code of Order and Basket beside its domain model and its contexts' own files, and the files
    of beside too, once one tool edited the node at path: what the edit refused, if it did, and what the graph holds that
    a fresh read of every file does not give; the graph opened by names, the code read by none of them yet, when unread."""

    def __init__(self, path: str, tool: str, *arguments: str, beside: dict[str, str] | None = None, unread: bool = False) -> None:
        files = {**CONTEXT_FILES, **(beside or {})}
        self.shop = (DomainOpenedByNames if unread else DomainOnGraph)(code=ORDER_PY, basket_code=BASKET_PY, text=_WITH_STOCK, context_files=files)
        self.before = self._files()
        started, self.refusal = time.perf_counter(), ""
        try:
            self.shop.edited(path, tool, *arguments)
        except Exception as refused:  # noqa: BLE001 - every refusal a tool gives
            self.refusal = f"{type(refused).__name__}: {refused}"
        self.took = time.perf_counter() - started
        self.unlike_a_fresh_read = [] if unread else _unlike_a_fresh_read(self.shop)
        self.after = self._files()

    @property
    def wrote_nothing(self) -> bool:
        return self.after == self.before

    def _files(self) -> dict[str, str]:
        """Every file of the shop, by its path."""
        return {file.relative_to(self.shop.root).as_posix(): file.read_text(encoding="utf-8") for file in self.shop.root.rglob("*") if file.is_file() and file.suffix in (".md", ".py", ".txt")}


def _unlike_a_fresh_read(shop: DomainOnGraph) -> list:
    held, read = [*shop.held, *shop.ids], [*shop.read_afresh, *shop.ids_read_afresh]
    return [each for each in held if each not in read] + [each for each in read if each not in held]


with description("the files that follow an edit of an aggregate or a bounded context"):
    with context("with an aggregate moved to another bounded context"):
        with before.all:
            self.moved = _EditedCode("ordering/basket", "move_under", "catalogue", beside={_USES: _USES_PY})
            self.every = [self.moved]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should move the folder of its code there, each line that names its place naming the new one"):
            expect(self.moved.refusal).to(equal(""))
            expect([self.moved.after.get(file) for file in (BASKET_CODE, "catalogue/basket/basket.py")]).to(equal([None, BASKET_PY.replace("Ordering | custom", "Catalogue")]))
            expect(self.moved.after[CODE]).to(equal(ORDER_PY))

        with it("should answer within the target of one node edit"):
            expect(self.moved.took).to(be_below(_EDIT_TARGET_S))

        with it("should have every file that imports its code import it from there"):
            expect(self.moved.after[_USES]).to(equal("""from ordering import order
from catalogue import basket
from catalogue.basket.basket import Basket
from catalogue.basket.basket import (
    Basket as Other,
)
import catalogue.basket.basket as b
"""))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))

    with context("with an aggregate renamed"):
        with before.all:
            self.renamed = _EditedCode("ordering/basket", "rename", "Shopping Cart", beside={_USES: _USES_PY})
            self.every = [self.renamed]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should rename the folder of its code as Python names folders, each file in it keeping its own name"):
            expect(self.renamed.refusal).to(equal(""))
            expect([self.renamed.after.get(file) for file in (BASKET_CODE, "ordering/shopping_cart/basket.py")]).to(equal([None, BASKET_PY.replace("custom · Basket", "custom · Shopping Cart")]))
            expect(self.renamed.after[_USES]).to(contain("from ordering import order\nfrom ordering import shopping_cart as basket\nfrom ordering.shopping_cart.basket import Basket\n"))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))

    with context("with an aggregate whose code scripts import through a path alias"):
        with before.all:
            self.renamed, self.moved = _importing_after("rename", "Purchase"), _importing_after("move_under", "catalogue")

        with it("should have them import it through the alias where that leads to the new folder, else by a relative path"):
            relative = "import { Order } from '../catalogue/order/order';\n"
            expect([self.renamed, self.moved]).to(
                equal(
                    [
                        {
                            "ui/in_context.ts": "import { Order } from '@ordering/purchase/order';\n",
                            "ui/in_project.tsx": 'import { Order } from "@/ordering/purchase/order";\n',
                            "ui/in_folder.ts": "import { Order } from '../ordering/purchase/order';\n",
                            **_BESIDE,
                        },
                        {"ui/in_context.ts": relative, "ui/in_project.tsx": 'import { Order } from "@/catalogue/order/order";\n', "ui/in_folder.ts": relative, **_BESIDE},
                    ]
                )
            )

    with context("with a bounded context renamed"):
        with before.all:
            self.renamed = _EditedCode("ordering", "rename", "Sales")
            self.unread = _EditedCode("ordering", "rename", "Sales", unread=True)
            self.every = [self.renamed, self.unread, _EditedCode("stock", "rename", "Store")]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should write the new name as the title of its own file and as its heading in the domain model"):
            expect(self.renamed.refusal).to(equal(""))
            expect(self.renamed.after[_ORDERING_FILE]).to(equal(CONTEXT_FILES[_ORDERING_FILE].replace("# Ordering", "# Sales")))
            expect(self.renamed.after[DOCUMENT]).to(equal(_WITH_STOCK.replace("## Ordering | custom", "## Sales | custom")))

        with it("should name it on the lines of its aggregates' code that name their place, code the graph had not read too"):
            sales = [each.replace("Ordering | custom", "Sales | custom") for each in (ORDER_PY, BASKET_PY)]
            expect([[edited.after[file] for file in (CODE, BASKET_CODE)] for edited in (self.renamed, self.unread)]).to(equal([sales, sales]))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))

    with context("with a bounded context added or removed"):
        with before.all:
            self.added = _EditedCode("catalogue", "new_context_after", "Prices", "Where prices are kept.")
            self.removed = _EditedCode("catalogue", "remove")
            self.every = [self.added, self.removed, _EditedCode("stock", "remove")]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should hold one with no file of its own beside those that have one"):
            expect(self.added.refusal).to(equal(""))
            expect([self.added.shop.node(path).type for path in ("ordering", "catalogue", "prices", "stock")]).to(equal(["BoundedContext"] * 4))

        with it("should take the own file of one removed away with its heading"):
            expect(self.removed.refusal).to(equal(""))
            expect(_CATALOGUE_FILE in self.removed.after).to(equal(False))
            expect(self.removed.after[DOCUMENT]).not_to(contain("## Catalogue"))

        with it("should leave the knowledge graph holding what a fresh read of every file gives"):
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))

    with context("with an edit its code cannot follow"):
        with before.all:
            self.unmoved = [
                _EditedCode("ordering/basket", "rename", "Cart", beside={"ordering/cart/notes.txt": "kept"}),
                _EditedCode("ordering/basket", "rename", "Cart", beside={"tools/report.py": "import ordering.basket.basket\n"}),
                _EditedCode("ordering/basket", "move_under", "stock"),
                _EditedCode("ordering/basket", "rename", "Class", beside={_USES: _USES_PY}),
                _EditedCode("ordering", "rename", 'Order"""ing'),
            ]
            self.unremoved = [_EditedCode(path, "remove", unread=unread) for path in ("ordering/basket", "ordering") for unread in (False, True)]
            self.every = [*self.unmoved, *self.unremoved]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should refuse a folder already there, an import of its code by its whole dotted name and a context with no folder, and write nothing"):
            expect(self.unmoved[0].refusal).to(contain("AggregateRuleBroken", "ordering/cart is there already"))
            expect(self.unmoved[1].refusal).to(contain("AggregateRuleBroken", "tools/report.py line 1 imports ordering.basket.basket by its whole name"))
            expect(self.unmoved[2].refusal).to(contain("AggregateRuleBroken", "stock has no folder of its own"))
            expect([(each.wrote_nothing, each.unlike_a_fresh_read) for each in self.unmoved]).to(equal([(True, [])] * 5))

        with it("should refuse a name no import or doc comment of its code could be read with, showing the line"):
            expect(self.unmoved[3].refusal).to(contain("AggregateRuleBroken", f"{_USES} would read `from ordering", "which its language cannot read"))
            expect(self.unmoved[4].refusal).to(contain("AggregateRuleBroken", 'would read `"""Module: Order"""ing | custom'))

        with it("should refuse to remove an aggregate or a context whose classes code declares, code the graph had not read too"):
            for each in self.unremoved:
                expect(each.refusal).to(contain("AggregateRuleBroken", f"{BASKET_CODE}", "declares its classes"))
                expect(each.wrote_nothing).to(equal(True))

    with context("with a file that cannot be written"):
        with before.all:
            self.shop = DomainOnGraph(code=ORDER_PY, basket_code=BASKET_PY, context_files={**CONTEXT_FILES, _USES: _USES_PY})
            before_any = (self.shop.held, self.shop.texts())
            self.left = []
            for path, tool, argument, files in (
                ("ordering/basket", "move_under", "catalogue", (DOCUMENT, _CATALOGUE_FILE, "catalogue/basket/basket.py", _USES)),
                ("ordering/basket", "rename", "Cart", (DOCUMENT, _ORDERING_FILE, "ordering/cart/basket.py", _USES)),
                ("ordering", "rename", "Sales", (DOCUMENT, _ORDERING_FILE, CODE, BASKET_CODE)),
            ):
                for file in files:
                    failure = self.shop.failure_writing(file, path, tool, argument)
                    self.left.append((f"{tool} {path}, {file}", failure, (self.shop.held, self.shop.texts()) == before_any))

        with after.all:
            self.shop.removed()

        with it("should leave every file and the knowledge graph as they were, whichever file it is"):
            expect([edit for edit, failure, left in self.left if failure is None or not left]).to(equal([]))
