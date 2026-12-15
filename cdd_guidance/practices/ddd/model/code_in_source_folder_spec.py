"""An aggregate whose code a project keeps in `src/`, imported from there without naming that folder: by a file beside it and
by a test outside it. Its rename and its move take each import along, on a graph that read every file and as the first call
of one opened by names, and a rename of its root, as that first call, reaches the class (card 593fe059c14b)."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, BOTH_FILES, CONTEXT_FILES, DomainOnGraph, DomainOpenedByNames, refusal_of

_AGGREGATE, _ROOT = "ordering/basket", "ordering/basket/basket"
_EDITS = {"renamed": (_AGGREGATE, "rename", "Parcel"), "moved": (_AGGREGATE, "move_under", "catalogue"), "its root renamed": (_ROOT, "rename", "Hamper")}
_BASKET_TS = "/** Module: Ordering | custom · Basket */\n@AggregateRoot()\n@Entity()\nexport class Basket {\n  basketId: BasketId;\n}\n"
_OF_PYTHON = {
    "src/ordering/basket/basket.py": BASKET_PY,
    "src/ordering/basket/label.py": "from ..order.order import Order\nfrom .basket import Basket\n\nLABELLED = (Order, Basket)\n",
    "src/ordering/order/order.py": "class Order:\n    pass\n",
    "src/desk.py": "from ordering.basket.basket import Basket\n\nDESK = Basket\n",
    "tests/test_basket.py": "from ordering.basket import basket as module\nfrom ordering.basket.basket import Basket\n\nTRIED = (module, Basket)\n",
}
_OF_TYPESCRIPT = {
    "src/ordering/basket/basket.ts": _BASKET_TS,
    "src/desk.ts": 'import { Basket } from "ordering/basket/basket";\n\nexport const desk = Basket;\n',
    "tests/basket.test.ts": 'import { Basket } from "ordering/basket/basket";\n\nexport const tried = Basket;\n',
}
# Each bounded context's own file, in the source folder its code is in.
_CONTEXTS = {f"src/{file}": text.replace("](../../", "](../../../") for file, text in CONTEXT_FILES.items()}
_CONFIG = '{"compilerOptions": {"baseUrl": "src"}}\n'


def _files_after(kind: type, files: dict[str, str], language: str, edit: tuple) -> dict[str, str]:
    """Each code file of the bookshop whose code is files, once edit is made, by its path."""
    shop = kind(context_files=_CONTEXTS, other_code=files, formats={"model": ["markdown"], "tactics": [language]})
    if language == "typescript":
        (shop.root / "tsconfig.json").write_text(_CONFIG, encoding="utf-8")
    shop.edited(*edit)
    after = {file: (shop.root / file).read_text(encoding="utf-8") for file in shop.code_files}
    shop.removed()
    return after


def _expected(files: dict[str, str], said: str) -> dict[str, str]:
    """What files are to be once the edit said names is made."""
    if said == "its root renamed":
        return {file: text.replace("Basket\n", "Hamper\n").replace("Basket)", "Hamper)").replace("{ Basket }", "{ Hamper }").replace("= Basket;", "= Hamper;").replace("class Basket", "class Hamper").replace("· Hamper\n", "· Basket\n") for file, text in files.items()}
    folder, place = ("ordering/parcel", "Ordering | custom · Parcel") if said == "renamed" else ("catalogue/basket", "Catalogue · Basket")
    there = {}
    for file, text in files.items():
        text = text.replace("Ordering | custom · Basket", place).replace("ordering.basket", folder.replace("/", ".")).replace("ordering/basket/", f"{folder}/")
        # A folder renamed where it is still reaches the one beside it.
        there[file.replace("ordering/basket/", f"{folder}/")] = text if said == "renamed" else text.replace("from ..order.order", "from ordering.order.order")
    return there


class _Edited:
    """Where the code of files, once each edit is made, is not what it is to be."""

    def __init__(self, files: dict[str, str], language: str) -> None:
        self.otherwise = {}
        for said, edit in _EDITS.items():
            expected = _expected(files, said)
            for kind in (DomainOpenedByNames,) if said == "its root renamed" else (DomainOnGraph, DomainOpenedByNames):
                after = _files_after(kind, files, language, edit)
                wrong = {file: after.get(file) for file in {*after, *expected} if after.get(file) != expected.get(file)}
                if wrong:
                    self.otherwise[said, kind.__name__] = wrong


with description("an aggregate whose code is in a source folder") as self:
    with context("in Python"):
        with before.all:
            self.edited = _Edited(_OF_PYTHON, "python")

        with it("should have every import of it and every use of its root follow each edit"):
            expect(self.edited.otherwise).to(equal({}))

    with context("in TypeScript, under a tsconfig that names that folder as its base"):
        with before.all:
            self.edited = _Edited(_OF_TYPESCRIPT, "typescript")

        with it("should have every import of it and every use of its root follow each edit"):
            expect(self.edited.otherwise).to(equal({}))

    with context("that another source folder holds too"):
        with before.all:
            self.refused = ""
            try:
                _files_after(DomainOnGraph, {**_OF_PYTHON, "lib/ordering/basket/basket.py": "class Other:\n    pass\n"}, "python", _EDITS["renamed"])
            except Exception as refused:  # noqa: BLE001 - the spec asks what the refusal says
                self.refused = str(refused)

        with it("should refuse a rename of it, naming the import that may read either"):
            expect(self.refused).to(contain("tests/test_basket.py imports ordering.basket, which more than one folder of the project holds, src/ordering/basket among them"))

    with context("whose root a file names beside another import"):
        with before.all:
            self.shop = DomainOnGraph(context_files=_CONTEXTS, formats=BOTH_FILES, other_code={**_OF_PYTHON, "src/desk.py": "from crates import Hamper\nfrom ordering.basket.basket import Basket\n\nDESK = (Basket, Hamper)\n"})
            before_it = self.shop.texts()
            self.refused = refusal_of(self.shop, _ROOT, "rename", "Hamper")
            self.is_as_it_was = self.shop.texts() == before_it
            self.shop.removed()

        with it("should refuse its root the name of that import, naming the file and the line"):
            expect(self.refused).to(contain("src/desk.py line 1"))

        with it("should write no line where it is refused"):
            expect(self.is_as_it_was).to(equal(True))
