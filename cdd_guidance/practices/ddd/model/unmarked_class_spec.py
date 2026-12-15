"""The blocks and events whose class in code nothing marks: no decorator and no name the naming convention reads. An edit of
one changes the domain model, leaves the class as it is and names it in its answer, so a name is never declared twice.
A class the convention names is the block's, as one with a decorator is. The classes are written as the tactics
templates and ordinary code write them; each edit is also the first call of a graph opened by names."""

import re
from pathlib import Path

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, BOOKSHOP, BOTH_FILES, CODE, ORDER_PY, DomainOnGraph, DomainOpenedByNames

_IN_TYPESCRIPT = {"model": ["markdown"], "tactics": ["typescript"]}
_IN_JAVASCRIPT = {"model": ["markdown"], "tactics": ["javascript"]}
_ORDER_TS, _BASKET_TS = "ordering/order/order.ts", "ordering/basket/basket.ts"
_ORDER_JS, _BASKET_JS = "ordering/order/order.js", "ordering/basket/basket.js"
_ROOT_JS = "/**\n * <<Aggregate Root>> <<Entity>>\n * Module: Ordering | custom · {0}\n */\nexport class {0} {{\n  constructor(id) {{\n    this.id = id;\n  }}\n}}\n"
_DECLARED_IN = {"py": CODE, "ts": _ORDER_TS, "js": _ORDER_JS}
_ROOT_TS = "/** Module: Ordering | custom · {0} */\n@AggregateRoot()\n@Entity()\nexport class {0} {{\n  id: {0}Id;\n}}\n"
_EVENT, _SERVICE, _ORDER, _BASKET = "ordering/order/order-placed", "ordering/order/checkout", "ordering/order", "ordering/basket"
_TEMPLATES = Path(__file__).parents[1] / "templates"


def _template(language: str, name: str, as_name: str) -> str:
    """The block the tactics template of language calls name, as_name in its place, with what it is marked with."""
    written = (_TEMPLATES / language / f"tactics.{language}").read_text(encoding="utf-8")
    block = next(each for each in re.split(r"\n{2,}(?=@|class )", written) if f"class {name}" in each)
    filled = block.replace(name, as_name).replace("{DomainName}", "Order").replace("{operation}", "checkOut")
    return filled.strip("\n") + "\n"


# Each way code writes the event with nothing to mark it, with the word it declares it by.
_PLACED = {
    "a plain class": ("py", "class", 'class OrderPlaced:\n    """The subject."""\n\n    def __init__(self, orderId: OrderId) -> None:\n        self.orderId = orderId\n'),
    "a class of a base": ("py", "class", "class OrderPlaced(DomainEvent):\n    orderId: OrderId\n"),
    "a data class": ("py", "class", "@dataclass(frozen=True)\nclass OrderPlaced:\n    orderId: OrderId\n"),
    "a named tuple": ("py", "name", 'OrderPlaced = namedtuple("OrderPlaced", "orderId")\n'),
    "a class in TypeScript": ("ts", "class", "export class OrderPlaced {\n  constructor(readonly orderId: OrderId) {}\n}\n"),
    "an interface": ("ts", "interface", "export interface OrderPlaced {\n  orderId: OrderId;\n}\n"),
    "a class in JavaScript": ("js", "class", "export class OrderPlaced {\n  constructor(orderId) {\n    this.orderId = orderId;\n  }\n}\n"),
    "a type": ("ts", "type", "export type OrderPlaced = { orderId: OrderId };\n"),
}
_EVENT_EDITS = {"renamed": (_EVENT, "rename", "OrderSubmitted"), "removed": (_EVENT, "remove"), "carrying": (_EVENT, "set_payload", ["total: Money"]), "moved": (_EVENT, "move_under", _BASKET)}
_SERVICES = {
    "py": 'class Checkout:\n    """Coordinates."""\n\n    def checkOut(self, order: Order) -> None:\n        ...\n',
    "ts": "export class Checkout {\n  checkOut(order: Order): void {}\n}\n",
    "js": "export class Checkout {\n  checkOut(order) {}\n}\n",
}
_SERVICE_EDITS = {
    "renamed": (_SERVICE, "rename", "Till"),
    "removed": (_SERVICE, "remove"),
    "linked": (_SERVICE, "link", "worksOn", _BASKET),
    "unlinked": (_SERVICE, "unlink", "worksOn", _ORDER),
    "relinked": (_SERVICE, "relink", "worksOn", _ORDER, _BASKET),
    "moved": (_SERVICE, "move_under", _BASKET),
}
_MARKS = {("py", "DomainEvent"): "@domain_event", ("ts", "DomainEvent"): "@DomainEvent()", ("py", "DomainService"): "@domain_service", ("ts", "DomainService"): "@DomainService()"}
# Node runs no decorators, so a JavaScript class is marked as CDD's own render of one is.
_MARKS |= {("js", kind): f"`<<{label}>>`, first in the comment above it" for kind, label in (("DomainEvent", "Domain Event"), ("DomainService", "Domain Service"))}


def _shop(kind: type, language: str, block: str, text: str = BOOKSHOP) -> DomainOnGraph:
    """The bookshop whose code declares block below Order, Basket's beside it."""
    if language == "py":
        return kind(code=f"{ORDER_PY}\n\n{block}", text=text, formats=BOTH_FILES, basket_code=BASKET_PY)
    if language == "js":
        return kind(text=text, formats=_IN_JAVASCRIPT, other_code={_ORDER_JS: f"{_ROOT_JS.format('Order')}\n{block}", _BASKET_JS: _ROOT_JS.format("Basket")})
    return kind(text=text, formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: f"{_ROOT_TS.format('Order')}\n{block}", _BASKET_TS: _ROOT_TS.format("Basket")})


def _code(shop: DomainOnGraph) -> dict[str, str]:
    return {file: text for file, text in shop.texts().items() if file.endswith((".py", ".ts", ".js"))}


def _line_of(shop: DomainOnGraph, file: str, name: str) -> int:
    """The line file declares name on."""
    declares = re.compile(rf"^(?:export )?(?:class |interface |type )?{name}\b")
    return next(at for at, line in enumerate((shop.root / file).read_text(encoding="utf-8").splitlines(), 1) if declares.match(line))


class _Left:
    """What edits, made each on a shop of its own whose code declares name by block, change in code and answer."""

    def __init__(self, language: str, word: str, block: str, name: str, kind: str, edits: dict) -> None:
        self.code_changed, self.told_otherwise, self.document_alike = [], [], []
        file, mark = _DECLARED_IN[language], _MARKS[language, kind]
        label = {"DomainEvent": "Domain Event", "DomainService": "Domain Service"}[kind]
        how = f"mark it with {mark}" if word == "class" else f"declare it as a class marked with {mark}"
        for said, edit in edits.items():
            for opened in (DomainOnGraph, DomainOpenedByNames):
                shop = _shop(opened, language, block)
                code, text, line = _code(shop), shop.text, _line_of(shop, file, name)
                answered = shop.edited(*edit)
                told = getattr(answered, "_edited", answered).told_with_answer.get("code_left_alone")
                if _code(shop) != code:
                    self.code_changed.append((block, said, opened.__name__))
                if told != [f"{file} line {line}: {name} stays as it was, since nothing marks this {word} as the {label}; {how}, and change it there"]:
                    self.told_otherwise.append((block, said, opened.__name__, told))
                if shop.text == text:
                    self.document_alike.append((block, said, opened.__name__))
                shop.removed()


with description("a block whose class nothing marks"):
    with context("an event"):
        with before.all:
            self.left = [_Left(language, word, block, "OrderPlaced", "DomainEvent", _EVENT_EDITS) for language, word, block in _PLACED.values()]

        with it("should have each edit change its document"):
            expect([each for left in self.left for each in left.document_alike]).to(be_empty)

        with it("should keep its code as it was, and no second class of its name"):
            expect([each for left in self.left for each in left.code_changed]).to(be_empty)

        with it("should have each edit answer the line that declares it, and how to mark it"):
            expect([each for left in self.left for each in left.told_otherwise]).to(be_empty)

    with context("a domain service"):
        with before.all:
            self.left = [_Left(language, "class", block, "Checkout", "DomainService", _SERVICE_EDITS) for language, block in _SERVICES.items()]

        with it("should have each edit change its document"):
            expect([each for left in self.left for each in left.document_alike]).to(be_empty)

        with it("should keep its code as it was"):
            expect([each for left in self.left for each in left.code_changed]).to(be_empty)

        with it("should have each edit answer the line that declares it, and how to mark it"):
            expect([each for left in self.left for each in left.told_otherwise]).to(be_empty)

    with context("added by the name code declares already"):
        with before.all:
            pricing = {language: block.replace("Checkout", "Pricing") for language, block in _SERVICES.items()}
            cancelled = {language: block.replace("Checkout", "OrderCancelled") for language, block in _SERVICES.items()}
            self.left = [
                each for language in ("py", "ts") for each in (
                    _Left(language, "class", pricing[language], "Pricing", "DomainService", {"added": (_ORDER, "new_domain_service", "Pricing", [_ORDER])}),
                    _Left(language, "class", cancelled[language], "OrderCancelled", "DomainEvent", {"added": (_ORDER, "new_domain_event", "OrderCancelled", ["orderId: OrderId"])}),
                )
            ]

        with it("should be declared no second time, and the answer name the class there is"):
            expect([each for left in self.left for each in (*left.code_changed, *left.told_otherwise, *left.document_alike)]).to(be_empty)

    with context("the root of an aggregate one is added to"):
        with before.all:
            self.told, self.code_changed = [], []
            unmarked = ORDER_PY.replace("@aggregate_root\n@entity\n", "").replace("@value_object\n", "")
            edits = ((_ORDER, "new_domain_service", "Pricing", [_ORDER]), (_ORDER, "new_domain_event", "OrderCancelled", ["orderId: OrderId"]), (_EVENT, "set_payload", ["total: Money"]), (_ORDER, "new_domain_event", "OrderClosed"))
            for edit in edits:
                shop = DomainOpenedByNames(code=unmarked, formats=BOTH_FILES, basket_code=BASKET_PY)
                code = _code(shop)
                answered = shop.edited(*edit)
                self.told.append(getattr(answered, "_edited", answered).told_with_answer.get("code_left_alone"))
                if _code(shop) != code:
                    self.code_changed.append(edit)
                shop.removed()

        with it("should answer that no code declares what was added, and which class to mark for it"):
            line = ORDER_PY[: ORDER_PY.index("class Order:")].count("\n") - 1
            said = f"{CODE} line {line}: {{}} is declared in no code, since nothing marks Order as the Aggregate Root; mark it with @aggregate_root and @entity, and declare {{}} beside it"
            expect(self.told).to(equal([*([said.format(name, name)] for name in ("Pricing", "OrderCancelled", "OrderPlaced")), None]))

        with it("should keep the code as it was"):
            expect(self.code_changed).to(be_empty)

    with context("whose name the naming convention reads"):
        with before.all:
            text = BOOKSHOP.replace("#### Checkout ", "#### CheckoutService ")
            self.code, self.told = {}, {}
            for language, block in ((each, _SERVICES[each]) for each in ("py", "ts")):
                for opened in (DomainOnGraph, DomainOpenedByNames):
                    for said, edit in _SERVICE_EDITS.items():
                        if language == "ts" and said == "moved":
                            continue
                        shop = _shop(opened, language, block.replace("Checkout", "CheckoutService"), text)
                        edited = shop.edited(f"{_SERVICE}-service", *("TillService" if each == "Till" else each for each in edit[1:]))
                        self.code[language, opened.__name__, said] = _code(shop)[_DECLARED_IN[language]]
                        self.told[language, opened.__name__, said] = edited.told_with_answer
                        shop.removed()

        with it("should be edited in its document and its code together"):
            written = {
                "renamed": ("class TillService", "class CheckoutService"),
                "removed": ("class Order", "CheckoutService"),
                "linked": (r"order: Order, basket: Basket\)", r"order: Order\)"),
                "unlinked": ("checkOut", "order: Order"),
                "relinked": (r"basket: Basket\)", "order: Order"),
                "moved": ("class Order", "CheckoutService"),
            }
            otherwise = [each for each, code in self.code.items() if not re.search(written[each[2]][0], code) or re.search(written[each[2]][1], code)]
            expect(otherwise).to(be_empty)

        with it("should leave nothing to look at"):
            expect({each: told for each, told in self.told.items() if told}).to(be_empty)

    with context("as the tactics templates write it"):
        with before.all:
            self.twice, self.told = [], []
            for language in ("py", "ts"):
                event, service = _template(language, "{DomainName}{EventName}", "OrderPlaced"), _template(language, "{DomainName}Service", "Checkout")
                for name, block, edits in (("OrderPlaced", event, _EVENT_EDITS), ("Checkout", service, _SERVICE_EDITS)):
                    for said, edit in edits.items():
                        if said in ("moved", "unlinked"):
                            continue
                        shop = _shop(DomainOpenedByNames, language, block)
                        left = [each for each in shop.edited(*edit).told_with_answer.get("code_left_alone", []) if "nothing marks" in each]
                        now = "".join(_code(shop).values())
                        expected = 1 if said in ("linked", "relinked", "carrying") else 0
                        if len(re.findall(rf"class {name}\b", now)) != expected:
                            self.twice.append((language, name, said, now))
                        self.told.extend(left)
                        shop.removed()

        with it("should be written by each edit, declared once"):
            expect(self.twice).to(equal([]))

        with it("should be told as marked"):
            expect(self.told).to(be_empty)
