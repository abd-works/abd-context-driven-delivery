"""A file of the code read resolves what a span of its code calls: the one resolver both Clean Engineering's members and
BDD's observations ask, so an invokes edge means the same member whichever practice draws it."""

import gc
import shutil
import sys
import time
from pathlib import Path

from expects import be, be_below, be_none, contain, equal, expect
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.graph.graph import Graph  # noqa: E402

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.model import MODULE_FUNCTION_HOLDER  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import TypeScriptCleanEngineeringModel  # noqa: E402
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeSpan, MemberAnswers  # noqa: E402
from cdd_guidance.practices.source_code import ClassReference  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_CART = """\
from typing import Any


class Till:
    def open(self) -> None:
        pass


class CartLine:
    def __init__(self, sku: str) -> None:
        self.sku = sku

    @property
    def quantity(self) -> int:
        return 1

    @property
    def parent(self) -> "Cart":
        return Cart()


class Cart:
    def __init__(self) -> None:
        self.lines: list[CartLine] = []
        self.till = Till()

    @property
    def total(self) -> int:
        return 0

    def add(self, sku: str) -> CartLine:
        line = CartLine(sku)
        self.lines.append(line)
        return line

    def emptied(self):
        self.lines = []
        return self

    def anything(self) -> Any:
        return self

    def __getitem__(self, index: int) -> CartLine:
        return self.lines[index]


class GiftCart(Cart):
    def wrap(self) -> None:
        pass


class _Basket:
    def weigh(self) -> int:
        return 0


# A class that writes the same names, so a name alone does not say which class's member a call reaches.
class Crate:
    def add(self, sku: str) -> None:
        pass

    @property
    def quantity(self) -> int:
        return 2

    def open(self) -> None:
        pass

    def weigh(self) -> int:
        return 9


def filled_cart():
    cart = Cart()
    cart.add("a")
    return cart


def opened_shop():
    return Cart(), CartLine("a")


CART = Cart()
"""

# A package that passes on a class its own module declares.
_PACKAGE = """\
from shop.cart import Cart
"""

_CART_SCRIPT = """\
export class Till {
  open(): void {}
}

export class Cart {
  readonly till = new Till();

  add(sku: string): void {}
}

export class Crate {
  add(sku: string): void {}

  open(): void {}
}
"""

# A script spec's own helpers: one whose return type is an object of named fields, one that writes no return type.
_CART_SCRIPT_SPEC = """\
import { Cart } from './cart'

async function opened(): Promise<{ cart: Cart; stop: () => void }> {
  return { cart: new Cart(), stop: () => {} }
}

function filled() {
  const cart = new Cart()
  return { cart }
}
"""

# A spec that declares a helper inside its describe block, which the code read does not index.
_CART_SPEC = """\
from pathlib import Path

from shop.cart import Cart

with description("a cart"):
    def filled(self) -> Cart:
        return Cart()
"""

# Test support in another folder, whose imports the read keeps for no production file.
_CART_EXAMPLES = """from shop.cart import Cart


def filled_cart():
    return Cart()
"""

# A constructor that assigns a field what a chain answers, then a second field each item the first one holds, and walks
# the second: what the second field is needs the first, and the walk over it, read with the first, needs the second.
_LIBRARY = """\
class Book:
    def open(self) -> None:
        pass


class Shelf:
    @property
    def books(self) -> list[Book]:
        return []


class Catalogue:
    def read(self, text: str) -> "Catalogue":
        return self

    @property
    def shelves(self) -> list[Shelf]:
        return []


class Library:
    def __init__(self, text: str) -> None:
        self.catalogue = Catalogue().read(text)
        self.books = [book for shelf in self.catalogue.shelves for book in shelf.books]
        for book in self.books:
            book.open()
"""

_FILES = {
    "shop/cart.py": _CART,
    "checkout/cart_examples.py": _CART_EXAMPLES,
    "shop/__init__.py": _PACKAGE,
    "shop/cart.ts": _CART_SCRIPT,
    "shop/cart.spec.ts": _CART_SCRIPT_SPEC,
    "shop/cart_spec.py": _CART_SPEC,
}


# How many names the timed examples read, how many a quarter of them is, and how much longer the whole may take than
# the quarter: a read whose time grows with the size of the code takes about four times as long, one whose time grows
# with its square sixteen times as long, so the limit between them stays clear of both while the machine is busy.
_GROWN = 200
_QUARTER = _GROWN // 4
_ABOUT_FOUR_TIMES = 8


def _fastest(read, times: int = 3) -> float:
    """The fewest seconds read takes in times runs, so a pause of the machine during one run does not count, nor does
    Python's collection of the objects other examples left."""
    took = []
    gc.disable()
    try:
        for _ in range(times):
            start = time.perf_counter()
            read()
            took.append(time.perf_counter() - start)
    finally:
        gc.enable()
    return min(took)


def _written(folder: Path, relative: str, text: str) -> str:
    """Write text to the file at relative under folder, and answer relative."""
    (folder / relative).write_text(text, encoding="utf-8")
    return relative


def _named(members) -> list[str]:
    """Each member as its owner and name, `Cart.add`, and a module's function by its name alone."""
    return [member.name if member.get_fact("owner") == MODULE_FUNCTION_HOLDER else f"{member.get_fact('owner')}.{member.name}" for member in members]


with description("a file of the code read"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        for path, text in _FILES.items():
            (self.folder / path).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / path).write_text(text, encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.folder), ["clean_engineering"], ["shop"])
        self.index = graph.practices.named("clean_engineering").reading.code_index
        self.spec_file = self.index.file(
            "shop/cart_spec.py",
            [ClassReference("shop/cart", name) for name in ("Cart", "GiftCart", "_Basket", "filled_cart", "opened_shop", "CART")],
        )
        self.called = lambda text, before="": _named(self.spec_file.members_called_in(CodeSpan(CodeSpan.code_of(text), before=before)))
        self.script = self.index.file("shop/cart.spec.ts", [ClassReference("shop/cart", "Cart")])
        self.script_called = lambda text, before="": _named(self.script.members_called_in(CodeSpan(CodeSpan.code_of(text), before=before)))
        # A span handed `cart` as a parameter the code writes no type for, as a spec's fixture is.
        self.untyped_span = lambda text: CodeSpan(CodeSpan.code_of(text), None, {"cart": ""})
        self.called_on_untyped = lambda text: _named(self.spec_file.members_called_in(self.untyped_span(text)))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("whose span builds a class by its name"):
        with it("should invoke the class's constructor"):
            expect(self.called("cart = Cart()")).to(equal(["Cart.__init__"]))

    with context("whose span reads a getter"):
        with it("should invoke the getter"):
            expect(self.called("expect(cart.total)", "cart = Cart()")).to(equal(["Cart.total"]))

    with context("whose span uses a local a call answered"):
        with it("should read the local as the class the called operation returns"):
            expect(self.called("line = cart.add('a')\nexpect(line.quantity)", "cart = Cart()")).to(equal(["Cart.add", "CartLine.quantity"]))

    with context("whose code before the span assigns a field on an object of no class the code says"):
        with it("should read the field as the class it was assigned"):
            expect(self.called("world.cart.add('a')", "world.cart = Cart()")).to(equal(["Cart.add"]))

    with context("whose code before the span opens a block on the line above a built local"):
        with it("should type the local, not the block's name"):
            expect(self.called("cart.add('a')", "with before.each:\n    cart = Cart()")).to(equal(["Cart.add"]))

    with context("written in a script that imports a module both languages hold"):
        with it("should name the script's class, not the Python one"):
            script = self.index.file("shop/cart.spec.ts", [ClassReference("shop/cart", "Cart")])
            expect(script.class_named("Cart").source.file).to(equal("shop/cart.ts"))

    with context("whose span follows a chain through a call's answer"):
        with it("should reach the member of the class the call answers"):
            expect(self.called("expect(Cart().add('a').quantity)")).to(equal(["Cart.add", "CartLine.quantity", "Cart.__init__"]))

    with context("whose span calls a function that writes no return type"):
        with it("should read the call as what the function's return statement answers"):
            expect(self.called("filled_cart().add('b')")).to(equal(["Cart.add", "filled_cart"]))

    with context("whose span takes a tuple apart"):
        with it("should type each local by its part of the tuple the function returns"):
            expect(self.called("cart, line = opened_shop()\nexpect(line.quantity)")).to(equal(["CartLine.quantity", "opened_shop"]))

    with context("whose span reads a field the constructor assigns without a type hint"):
        with it("should reach the member of the class the constructor assigns it"):
            expect(self.called("cart.till.open()", "cart = Cart()")).to(equal(["Cart.till", "Till.open"]))

    with context("whose span calls a module variable its import names"):
        with it("should reach the member of the class the module assigns it"):
            expect(self.called("CART.add('a')")).to(equal(["Cart.add"]))

    with context("whose span calls an inherited operation that answers its own object"):
        with it("should read the answer as the receiver's own class"):
            expect(self.called("GiftCart().emptied().wrap()")).to(equal(["Cart.emptied", "GiftCart.wrap"]))

    # Card 2f5349326f11: linking the calls of the files that import a well-used file asked a class's bases 1.5 million
    # times, each time naming every base again in the file the class is written in.
    with context("whose spans call an inherited operation again and again"):
        with before.all:
            cart_file = self.index.file("shop/cart.py")
            asked = self.bases_asked = []
            named = type(cart_file).class_named

            def counted(file, name):
                if file is cart_file and name == "Cart":
                    asked.append(name)
                return named(file, name)

            type(cart_file).class_named = counted
            try:
                self.called("GiftCart().emptied()")
                self.first = len(asked)
                for _ in range(3):
                    self.called("GiftCart().emptied()")
            finally:
                type(cart_file).class_named = named

        with it("should name the classes a class extends in its own file once"):
            expect(len(self.bases_asked)).to(equal(self.first))

    with context("whose span calls an operation whose return type says Any"):
        with it("should reach nothing through its answer"):
            expect(self.called("cart.anything().add('a')", "cart = Cart()")).to(equal(["Cart.anything"]))

    with context("whose span takes an item of an object"):
        with it("should read the item as what the class's __getitem__ returns"):
            expect(self.called("expect(cart[0].quantity)", "cart = Cart()")).to(equal(["CartLine.quantity"]))

    with context("whose span assigns a local the value of a condition"):
        with it("should type the local by the value it holds when the condition holds"):
            expect(self.called("cart = Cart() if ready else None\ncart.add('a')")).to(equal(["Cart.add", "Cart.__init__"]))

    with context("whose span opens a block on an object"):
        with it("should type the block's local by the object"):
            expect(self.called("with Cart() as cart:\n    cart.add('a')")).to(equal(["Cart.add", "Cart.__init__"]))

    with context("whose code writes a comment sign inside a string and a comment on a line of its own"):
        with it("should keep the string and every line after the comment as code"):
            expect(CodeSpan.code_of("label = '# one'\n# the cart\ncart.add('a')")).to(equal("label = '# one'\n\ncart.add('a')"))

    with context("whose span reads a member inside a triple-quoted f-string"):
        with it("should reach the member on the object the expression names"):
            expect(self.called('label = f"""<b>{cart.till}</b>"""', "cart = Cart()")).to(equal(["Cart.till"]))

    with context("whose span builds a class whose name starts with an underscore"):
        with it("should invoke its constructor's class and type the local by it"):
            expect(self.called("basket = _Basket()\nbasket.weigh()")).to(equal(["_Basket.weigh"]))

    with context("whose span reads a member the local's class neither declares nor inherits"):
        with it("should reach no member, though one class in reach declares the name"):
            expect(self.called("basket = _Basket()\nbasket.wrap()")).to(equal([]))

    with context("whose span follows a chain of three or more parts from a parameter the code writes no type for"):
        with it("should reach no member, though one class in reach declares the first"):
            expect(self.called_on_untyped("cart.till.open()")).to(equal([]))

        with it("should reach no member through a call the chain opens with"):
            expect(self.called_on_untyped("cart.emptied().till.open()")).to(equal([]))

    with context("whose span follows a chain of three or more parts from a name the span is neither handed nor assigns"):
        with it("should reach no member, since the name may be a module or an object of any class"):
            expect(self.called("cart.till.open()")).to(equal([]))

    with context("whose span follows a chain of three or more parts from a parameter whose hint names a class the read does not hold"):
        with it("should reach no member, since the hint says the parameter is of another class"):
            span = CodeSpan(CodeSpan.code_of("cart.till.open()"), None, {"cart": "UnreadCart"})
            expect(_named(self.spec_file.members_called_in(span))).to(equal([]))

    with context("written in a script that imports a Python class through its language adapter"):
        with it("should reach no member of the Python code for a parameter the code writes no type for"):
            page = self.index.file("shop/cart_page.ts", [ClassReference("@cdd/shop/cart", "CartData")])
            expect(_named(page.members_called_in(CodeSpan(CodeSpan.code_of("line.parent.till.open()"), None, {"line": ""})))).to(equal([]))

    with context("whose span assigns a local from a chain that opens with a parameter the code writes no type for"):
        with it("should reach no member through the local"):
            expect(self.called_on_untyped("till = cart.emptied().till\ntill.open()")).to(equal([]))

        with it("should reach no member through a local assigned the chain's only member"):
            expect(self.called_on_untyped("till = cart.till\ntill.open()")).to(equal([]))

    with context("whose span follows a chain of three or more parts from an object from outside the code read"):
        with it("should reach no member of the code's classes"):
            expect(self.called("folder = Path('shop')\nfolder.parent.till.open()")).to(equal([]))

        with it("should read an operator on that object as an object from outside the code too"):
            expect(self.called("handlers = Path('shop') / 'a.json'\nhandlers.parent.till.open()")).to(equal([]))

    with context("whose span builds a class through the module it imports"):
        with it("should invoke the constructor and reach the class's member"):
            module_file = self.index.file("shop/cart_spec.py", [ClassReference("shop/cart", "Cart")])
            called = module_file.members_called_in(CodeSpan("shop.Cart().add('a')"))
            expect(_named(called)).to(equal(["Cart.__init__", "Cart.add"]))

    with context("written in test support, whose imports the read keeps for no production file"):
        with it("should name the classes its own text imports"):
            support = self.index.file("checkout/cart_examples.py")
            expect(_named(support.members_called_in(CodeSpan("Cart().add('a')")))).to(equal(["Cart.add", "Cart.__init__"]))

    with context("whose import names a package that passes the class on"):
        with it("should name the class the package's module declares"):
            through_package = self.index.file("checkout_spec.py", [ClassReference("shop", "Cart")])
            expect(through_package.class_named("Cart").source.file).to(equal("shop/cart.py"))

    with context("whose span calls a helper the spec declares inside its describe block"):
        with it("should read the call as the class the helper's hint names"):
            expect(self.called("filled().add('a')")).to(equal(["Cart.add"]))

    with context("written in a script whose helper answers an object of named fields"):
        with it("should type each local the script takes out of it by its field's type"):
            expect(self.script_called("const { cart } = await opened()\ncart.add('a')")).to(equal(["Cart.add", "opened"]))

    with context("written in a script whose helper returns an object literal with no return type"):
        with it("should type the local by the field's value"):
            expect(self.script_called("const { cart } = filled()\ncart.add('a')")).to(equal(["Cart.add", "filled"]))

    with context("written in a script that reads a field its class starts with a value"):
        with it("should reach the member of the class the field starts as"):
            expect(self.script_called("cart.till.open()", "const cart = new Cart()")).to(equal(["Cart.till", "Till.open"]))

    # A big file is read in time that grows with its size, not with its size squared: four times the code takes about
    # four times the time, where a read that looked back over all the code before each name would take sixteen times.
    with context("whose span names many bare names, one after another"):
        with it("should read four times the names in about four times the time"):
            names = lambda count: CodeSpan(CodeSpan.code_of("".join(f"register(filled_cart, Cart, item_{each})\n" for each in range(count))))
            took = lambda span: _fastest(lambda: self.spec_file.reach_of(span), times=3)
            expect(took(names(_GROWN)) / took(names(_QUARTER))).to(be_below(_ABOUT_FOUR_TIMES))

    # A refresh links every call the code makes (#157): finding the member a class declares by its name looks among
    # the members of that name the class's own file holds, never among every one the whole code holds, so code of four
    # times the classes, each declaring the same names, is linked in about four times the time, not sixteen.
    with context("whose code holds many classes, each declaring a member of the same name"):
        with before.all:
            def classes_read(count: int):
                folder = Path(SPEC_FOLDERS.made())
                (folder / "tills").mkdir()
                text = "".join(f"class Till{each}:\n    def total(self) -> int:\n        return {each}\n\n\n" for each in range(count))
                (folder / "tills" / "tills.py").write_text(text, encoding="utf-8")
                graph = Graph()
                graph.load_files(str(folder), ["clean_engineering"], ["tills"])
                index = graph.practices.named("clean_engineering").reading.code_index
                shutil.rmtree(folder, ignore_errors=True)
                return index, [index.classes_named(f"Till{each}")[0] for each in range(count)]

            self.tills = {count: classes_read(count) for count in (_GROWN, _QUARTER)}

        with it("should find the member each of four times the classes declares in about four times the time"):
            declared = lambda count: [self.tills[count][0].member_declared(till, "total") for till in self.tills[count][1]]
            took = lambda count: _fastest(lambda: declared(count), times=3)
            expect(took(_GROWN) / took(_QUARTER)).to(be_below(_ABOUT_FOUR_TIMES))

    with context("whose module assigns many variables, each looked up by its name"):
        with before.all:
            # A file's module values are each read once, so each timed run looks them up in a new file.
            written = lambda count, copy: _written(self.folder, f"shop/settings_{count}_{copy}.py", "".join(f"SETTING_{each} = Cart()  # setting {each}\n" for each in range(count)))
            self.settings = {count: [self.index.file(written(count, copy)) for copy in range(3)] for count in (_GROWN, _QUARTER)}
            # Each file is read from the disk before the timing, which then times its code read for its variables.
            for files in self.settings.values():
                for file in files:
                    self.index.answers.text_of(file.relative)

        with it("should look up four times the variables in about four times the time"):
            look_up = lambda file, count: [file.module_value(f"SETTING_{each}") for each in range(count)]
            took = lambda count, files: _fastest(lambda: look_up(next(files), count))
            expect(took(_GROWN, iter(self.settings[_GROWN])) / took(_QUARTER, iter(self.settings[_QUARTER]))).to(be_below(_ABOUT_FOUR_TIMES))

    with context("whose module declares many functions"):
        with before.all:
            functions = {count: "".join(f"def helper_{each}(value: int) -> int:\n    return value + {each}\n\n\n" for each in range(count)) for count in (_GROWN, _QUARTER)}
            self.operations = {count: [operation for held in PythonCleanEngineeringModel().parse(text).every_class() for operation in held.operations] for count, text in functions.items()}

        with it("should say which class declares each of four times the functions in about four times the time"):
            took = lambda count: _fastest(lambda: [operation.owner for operation in self.operations[count]], times=5)
            expect(took(_GROWN) / took(_QUARTER)).to(be_below(_ABOUT_FOUR_TIMES))

    with context("written in a script that declares many functions, each under a comment"):
        with before.all:
            self.script_functions = {count: "".join(f"// Answer value plus {each}.\nexport function helper{each}(value: number): number {{\n  return value + {each};\n}}\n\n" for each in range(count)) for count in (_GROWN, _QUARTER)}

        with it("should read four times the functions into its model in about four times the time"):
            took = lambda count: _fastest(lambda: TypeScriptCleanEngineeringModel().parse(self.script_functions[count]), times=3)
            expect(took(_GROWN) / took(_QUARTER)).to(be_below(_ABOUT_FOUR_TIMES))

    with context("written in a script that declares many interfaces, each named by a hint"):
        with before.all:
            # A hint is typed once for each time the code writes it, so each timed run reads its names in a new file.
            written = lambda count, copy: _written(self.folder, f"shop/states_{count}_{copy}.ts", "".join(f"export interface State{each} {{\n  value: number;\n}}\n\n" for each in range(count)))
            self.states = {count: [self.index.file(written(count, copy)) for copy in range(3)] for count in (_GROWN, _QUARTER)}
            for files in self.states.values():
                for file in files:
                    self.index.answers.text_of(file.relative)

        with it("should type four times the hints in about four times the time"):
            typed = lambda file, count: [file.hints.typed(f"State{each}") for each in range(count)]
            took = lambda count, files: _fastest(lambda: typed(next(files), count))
            expect(took(_GROWN, iter(self.states[_GROWN])) / took(_QUARTER, iter(self.states[_QUARTER]))).to(be_below(_ABOUT_FOUR_TIMES))

    with context("written in a script that declares many functions, each read for what it answers"):
        with before.all:
            # A function's answer is read once, so each timed run reads its functions in a new file.
            written = lambda count, copy: _written(self.folder, f"shop/helpers_{count}_{copy}.ts", "".join(f"export function helper{each}(value: number) {{\n  return new Cart();\n}}\n\n" for each in range(count)))
            self.helpers = {count: [self.index.file(written(count, copy)) for copy in range(3)] for count in (_GROWN, _QUARTER)}
            for files in self.helpers.values():
                for file in files:
                    self.index.answers.text_of(file.relative)

        with it("should read four times the functions in about four times the time"):
            answered = lambda file, count: [self.index.answers.declared_function(file.relative, f"helper{each}") for each in range(count)]
            took = lambda count, files: _fastest(lambda: answered(next(files), count))
            expect(took(_GROWN, iter(self.helpers[_GROWN])) / took(_QUARTER, iter(self.helpers[_QUARTER]))).to(be_below(_ABOUT_FOUR_TIMES))

    # Card 2f5349326f11: two fields whose answers each need the other's are a recursion. The answer worked out while
    # the other was still being read was kept, so a refresh that asked the first field first typed the second as
    # nothing, where a whole read, asking the second first, typed it: the refresh dropped the second's aggregation.
    with context("whose constructor assigns two fields, each read with what the other is"):
        with before.all:
            folder = Path(SPEC_FOLDERS.made())
            (folder / "library").mkdir()
            (folder / "library" / "library.py").write_text(_LIBRARY, encoding="utf-8")
            graph = Graph()
            graph.load_files(str(folder), ["clean_engineering"], ["library"])
            index = graph.practices.named("clean_engineering").reading.code_index
            shutil.rmtree(folder, ignore_errors=True)
            library = index.classes_named("Library")[0]

            def named(typed):
                if typed is None:
                    return None
                return typed.of.name if typed.of is not None else f"each {named(typed.each)}"

            def asked(first: str, then: str) -> dict:
                # Every answer the read asks goes through the index's own answers, so a new one is put there.
                answers = index.answers = MemberAnswers(index)
                found = {first: named(answers.field_of(library, first))}
                found[then] = named(answers.field_of(library, then))
                return found

            self.catalogue_first = asked("catalogue", "books")
            self.books_first = asked("books", "catalogue")

        with it("should type each field the same, whichever is asked first"):
            expect(self.catalogue_first).to(equal(self.books_first))

        with it("should type the second field as the items of the first"):
            expect(self.catalogue_first).to(equal({"catalogue": "Catalogue", "books": "each Book"}))


# Card e18e6bae477d: an after-edit check walked test files with a code index forgotten after every read, so what each
# file declares at its top and the names it imports from outside the code were worked out again from texts that had
# not changed, asking the file system about every module each file imports, on every check.
_KEPT_CART = "import json\nimport widgets\nfrom shop.till import Till\n\nTILL = Till()\n\n\nclass Cart:\n    def total(self) -> int:\n        return json.loads('1')\n"
_KEPT_TILL = "class Till:\n    def open(self) -> None:\n        pass\n"
_KEPT_CART_CHANGED = "import os\n" + _KEPT_CART + "\nSHELF = Till()\n"


with description("a code index read again") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "shop").mkdir()
        (self.folder / "shop" / "cart.py").write_text(_KEPT_CART, encoding="utf-8")
        (self.folder / "shop" / "till.py").write_text(_KEPT_TILL, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.folder), ["clean_engineering"], ["shop"])
        self.index = self.graph.practices.named("clean_engineering").reading.code_index
        self.declared = lambda: self.index.answers.declarations_of("shop/cart.py")
        self.outside = lambda: self.index.file("shop/cart.py").receiver_causes.outside_names
        self.declared_before, self.outside_before = self.declared(), self.outside()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("whose files are as they were"):
        with before.all:
            self.index.forget()

        with it("should keep what a file declares at its top"):
            expect(self.declared()).to(be(self.declared_before))

        with it("should keep the names a file imports from outside the code"):
            expect(self.outside()).to(be(self.outside_before))

    with context("after a refresh of a file whose text changed"):
        with before.all:
            (self.folder / "shop" / "cart.py").write_text(_KEPT_CART_CHANGED, encoding="utf-8")
            self.graph.refresh([str(self.folder / "shop" / "cart.py")])

        with it("should read again what the file declares at its top"):
            expect(self.declared().assigned("SHELF")).not_to(be_none)

        with it("should read again the names the file imports from outside the code"):
            expect(self.outside()).to(contain("os"))

    with context("after a refresh adding a module a file imported from outside the code"):
        with before.all:
            self.outside()
            (self.folder / "widgets.py").write_text("class Widget:\n    pass\n", encoding="utf-8")
            self.graph.refresh([str(self.folder / "widgets.py")])

        with it("should read the module as part of the code"):
            expect(self.outside()).not_to(contain("widgets"))

        with it("should keep the other names the file imports from outside the code"):
            expect(self.outside()).to(contain("json"))

    # Card 60652a0c2601, from the review of 525fa4fadece: the assignments a class's operations write to its fields are
    # read once per index and kept for every field asked of it, and an index made again reads the file's text anew.
    with context("whose class's constructor assigns two fields with no type hint"):
        with before.all:
            counter = self.folder / "shop" / "counter.py"
            assigns = lambda second: f"from shop.cart import Cart\nfrom shop.till import Till\n\n\nclass Counter:\n    def __init__(self) -> None:\n        self.till = Till()\n        self.cart = {second}()\n"
            counter.write_text(assigns("Cart"), encoding="utf-8")
            self.graph.refresh([str(counter)])
            holder = lambda: self.index.classes_named("Counter")[0]
            typed = lambda name: self.index.answers.field_of(holder(), name).of.name
            # The refresh typed every field as it linked the types, so the fields are asked of answers made anew.
            self.index.answers = MemberAnswers(self.index)
            self.till = typed("till")
            spans = self.index.span_of
            asked: list = []
            self.index.span_of = lambda member, *rest: asked.append(member.name) or spans(member, *rest)
            try:
                self.cart = typed("cart")
            finally:
                del self.index.span_of
            self.asked_again = [name for name in asked if name == "__init__"]
            counter.write_text(assigns("Till"), encoding="utf-8")
            self.graph.refresh([str(counter)])
            self.cart_changed = typed("cart")

        with it("should type the first field asked by what the constructor assigns it"):
            expect(self.till).to(equal("Till"))

        with it("should type the second field by what the constructor assigns it"):
            expect(self.cart).to(equal("Cart"))

        with it("should read the second field from the assignments kept, reading the constructor's code no more"):
            expect(self.asked_again).to(equal([]))

        with it("should read the field again from the changed file once a refresh makes the index again"):
            expect(self.cart_changed).to(equal("Till"))
