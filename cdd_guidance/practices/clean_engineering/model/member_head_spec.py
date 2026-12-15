"""What a member declared again keeps of the lines that declare it: the comments among its parameters, the marks Python
puts between them, and every parameter the declaration says nothing new of (card 92a30153e17a)."""

from typing import NamedTuple

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_head import MemberNotRedeclarable
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines


class _Again(NamedTuple):
    """A member's head, the declaration it is declared again by, and the head that writes."""

    head: str
    declaration: str
    written: str


_SPREAD = "constructor(\n    orderId: OrderId, // the order, first\n    at?: number,\n  )"
# Each head of a script's operation, between `  ` and ` {`.
_SCRIPT = {
    "a comment after a parameter, its comma no parameter's": _Again(_SPREAD, "constructor(orderId: OrderNumber, at: number)", _SPREAD.replace("OrderId,", "OrderNumber,")),
    "a comment with a bracket in it": _Again("add(\n    price: int, // in pence (never in pounds\n    at?: number,\n  ): void", "add(price: number, at: string): void", "add(\n    price: number, // in pence (never in pounds\n    at?: string,\n  ): void"),
    "comments in the line": _Again("add(price: int /* in pence, whole */, /* when */ at: Time): void", "add(price: Pence, at: Time): void", "add(price: Pence /* in pence, whole */, /* when */ at: Time): void"),
    "a default with a comma in its text": _Again('add(sep: string = ",", at: Time): void', "add(sep: string, at: Day): void", 'add(sep: string = ",", at: Day): void'),
    "a default with a bracket in its text": _Again("add(close: string = ')', at: Time): void", "add(close: string, at: Day): void", "add(close: string = ')', at: Day): void"),
    "a default declared with a comma in its text": _Again("add(sep: string, at: Time): void", 'add(sep: string = ", ", at: Time): void', 'add(sep: string = ", ", at: Time): void'),
    "a parameter more": _Again("add(\n    price: int, // in pence\n    // when it was sold\n    at: Time,\n  ): void", "add(price: int, at: Time, by: Clerk): void", "add(\n    price: int, // in pence\n    // when it was sold\n    at: Time,\n    by: Clerk,\n  ): void"),
    "a parameter less, whose comment goes with it": _Again("add(\n    price: int, // in pence\n    // when it was sold\n    at: Time,\n  ): void", "add(price: int): void", "add(\n    price: int, // in pence\n  ): void"),
    "a parameter taken apart": _Again("add({ price, at }: Sale, by: Clerk): void", "add({ price, at }, by: Person): void", "add({ price, at }: Sale, by: Person): void"),
    "a parameter after the rest of them": _Again("add(\n    ...prices: int[]\n  ): void", "add(at: Time, ...prices: int[]): void", "add(\n    at: Time,\n    ...prices: int[]\n  ): void"),
    "a parameter taken apart that the declaration leaves out": _Again("add(price: int, { at, by }: Sale): void", "add(price: Pence, till: Till): void", "add(price: Pence, { at, by }: Sale, till: Till): void"),
    "one taken apart that a caller may leave out": _Again("add(price: int, { at = 1 }: Sale = {}): void", "add(price: int, till: Till): void", "add(price: int, till: Till, { at = 1 }: Sale = {}): void"),
    "the rest of them, which the declaration leaves out": _Again("add(price: int, ...codes: string[]): void", "add(price: int, till: Till): void", "add(price: int, till: Till, ...codes: string[]): void"),
    "the object it is called on, and every other one less": _Again("add(this: Till, price: int, ...codes: string[]): void", "add(): void", "add(this: Till, ...codes: string[]): void"),
    "a parameter with a decorator": _Again("add(@Inject({ as: 'till' }) till: Till): void", "add(till: Drawer): void", "add(@Inject({ as: 'till' }) till: Drawer): void"),
    "a field's comment with a semicolon in it": _Again("last: Time = 1; // in pence; whole", "last: Day = 2", "last: Day = 2; // in pence; whole"),
}
# Each head of a Python operation, between `    ` and its body.
_PYTHON = {
    "the mark after the parameters given by place": _Again("def add(self, price: int, /, at: int = 0) -> None:", "add(price: Pence, at: int): None", "def add(self, price: Pence, /, at: int = 0) -> None:"),
    "each mark and default": _Again(
        'def add(self, a: int, /, b: str = ",", *rest: int, c: tuple = (1, 2), **more: str) -> None:',
        "add(a: int, b: str, c: list): None",
        'def add(self, a: int, /, b: str = ",", *rest: int, c: list = (1, 2), **more: str) -> None:',
    ),
    "the star alone": _Again("def add(self, a: int, *, c: int = 0) -> None:", "add(a: Pence, c: int): None", "def add(self, a: Pence, *, c: int = 0) -> None:"),
    "a parameter more": _Again("def add(self, a: int, /, b: int, *, c: int) -> None:", "add(a: int, b: int, d: int, c: int): None", "def add(self, a: int, /, b: int, d: int, *, c: int) -> None:"),
    "the one parameter given by place less, whose mark goes with it": _Again("def add(self, a: int, *, c: int) -> None:", "add(a: int): None", "def add(self, a: int) -> None:"),
    "comments among the parameters and after them": _Again(
        "def add(\n        self,\n        price: int,  # in pence, whole\n        # when it was sold\n        at: int = 0,\n    ) -> None:  # kept",
        "add(price: Pence, at: int, by: Clerk): None",
        "def add(\n        self,\n        price: Pence,  # in pence, whole\n        # when it was sold\n        at: int = 0,\n        by: Clerk,\n    ) -> None:  # kept",
    ),
    "what it answers": _Again("def add(self, price: int) -> int:  # in pence", "add(price: int): Pence", "def add(self, price: int) -> Pence:  # in pence"),
    "the type its object has": _Again("def add(self: Till, price: int, /) -> None:", "add(price: Pence): None", "def add(self: Till, price: Pence, /) -> None:"),
    "no object given": _Again("def add(*prices: int) -> int:", "add(): Pence", "def add(*prices: int) -> Pence:"),
}
# A head that holds what its declaration cannot write back, with the line it is on.
_REFUSED = {
    "typescript": ("add(\n    sale: {\n      price: int; // in pence\n    },\n    at: Time,\n  ): void", "add(sale: Sale, at: Time): void", "line 4 of its class's code holds `// in pence`"),
    "typescript, taken apart": ("add(\n    { price }: Sale,\n  ): void", "add({ price }: Order): void", "line 3 of its class's code holds `{ price }: Sale`"),
    "typescript, one of a name taken apart": ("add({ price, at: sold }: Sale): void", "add(price: Pence): void", "line 2 of its class's code holds `{ price, at: sold }: Sale`"),
    "python": ("def add(\n        self,\n        price: dict[\n            str,  # in pence\n            int,\n        ],\n    ) -> None:", "add(price: Sale): None", "line 5 of its class's code holds `# in pence`"),
    "python, a field": ("last: dict = {\n        1: 2,  # in pence\n    }", "last: dict = {}", "line 3 of its class's code holds `# in pence`"),
}


def _class_of(language: str, head: str) -> list[str]:
    if language.startswith("python"):
        return ["class Till:", *f"    {head}".split("\n"), *([] if head.startswith("last") else ["        self.last = 1"])]
    body = [] if head.startswith("last") else ["    this.last = 1;", "  }"]
    return ["export class Till {", *f"  {head}{' {' if body else ''}".split("\n"), *body, "}"]


def _declared_again(language: str, again: _Again) -> list[str]:
    adapter = CleanEngineering().formats.adapter_class(language.split(",")[0])
    lines = _class_of(language, again.head)
    read = adapter().class_type("Till", 1).span_read(lines, adapter)
    name = next(each for each in ("constructor", "last", "add") if again.head.startswith(each) or each == "add")
    return MemberLines(read, lines).redeclared(name, MemberDeclaration.read(again.declaration))


def _heads(language: str, heads: dict[str, _Again]) -> tuple[dict, dict]:
    written = {}
    for says, again in heads.items():
        written[says] = "\n".join(_declared_again(language, again))
    return written, {says: "\n".join(_class_of(language, again.written)) for says, again in heads.items()}


def _refused(language: str, head: str, declaration: str) -> str:
    try:
        return "\n".join(_declared_again(language, _Again(head, declaration, "")))
    except MemberNotRedeclarable as refused:
        return str(refused)


with description("a member declared again"):
    with context("in TypeScript"):
        with it("should write each parameter as declared, and keep the rest of its head"):
            written, expected = _heads("typescript", _SCRIPT)
            expect(written).to(equal(expected))

    with context("in Python"):
        with it("should write each parameter as declared, and keep the rest of its head"):
            written, expected = _heads("python", _PYTHON)
            expect(written).to(equal(expected))

    with context("whose head holds what the declaration cannot write back"):
        with it("should be refused, naming the line"):
            said = {language: _refused(language, head, declaration) for language, (head, declaration, _line) in _REFUSED.items()}
            expect({language: line in said[language] for language, (_head, _declared, line) in _REFUSED.items()}).to(equal(dict.fromkeys(_REFUSED, True)))
