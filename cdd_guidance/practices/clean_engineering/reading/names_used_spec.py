"""The names a code file uses, found in its text (card 300fb6bcbc31)."""

from expects import be_false, be_true, contain, equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.reading.names_used import may_import, names_used_in

PYTHON = (
    "from shop.cart import (\n    Cart,\n    priced as costed,\n)\nimport store.shelf\n\n"
    "def total(cart: Cart):\n    discount = 2\n    return cart.lines[0].price * round(discount)\n"
)
SCRIPT = "import { Cart, price } from '../shop/cart'\nconst shelf = require('./shelf')\nnew Cart().add(shelf)\n"

with description("the names a code file uses"):
    with it("should be those it calls, those after a dot and those that start with a capital, none being a value of its own"):
        expect({name for name in names_used_in(PYTHON) if not name.startswith("/")}).to(equal({"Cart", "total", "round", "lines", "price", "cart", "shelf"}))

    with it("should hold each name of an import apart, over every line its brackets hold"):
        expect(names_used_in(PYTHON)).to(contain("/shop", "/cart", "/Cart", "/priced", "/store", "/shelf"))

    with it("should hold the file a script imports or requires"):
        expect(names_used_in(SCRIPT)).to(contain("Cart", "add", "/price", "/shop", "/cart", "/shelf"))

with description("a file that may import from a folder"):
    with it("should be one whose imports name the folder, from the root or from the folder that holds both"):
        expect(may_import(names_used_in(PYTHON), "desk/till.py", "shop")).to(be_true)
        expect(may_import(names_used_in(SCRIPT), "web/page/till.ts", "web/shop")).to(be_true)

    with it("should be none whose imports name another folder, and none inside the folder"):
        expect(may_import(names_used_in(PYTHON), "desk/till.py", "books/shop")).to(be_false)
        expect(may_import(names_used_in(PYTHON), "shop/till.py", "shop")).to(be_false)
