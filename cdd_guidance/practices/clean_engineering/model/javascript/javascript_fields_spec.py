"""The fields a JavaScript class declares, read back from its code: a field is written with no type, as the JavaScript
render writes it (`customer_id;`), with a value (`total = 0;`), or static, and each is read on its own line, so a render
written onto the file finds the fields the class already holds."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.javascript.javascript_class_model import JavaScriptCleanEngineeringModel

_CART = (
    "class Cart {\n"
    "  customer_id;\n"
    "  total = 0;\n"
    "  static count = 1;\n"
    "\n"
    "  add(item) {\n"
    "    this.items = [item];\n"
    "    return item;\n"
    "  }\n"
    "}\n"
)

with description("a JavaScript class that declares its fields"):
    with before.all:
        self.cart = JavaScriptCleanEngineeringModel().parse(_CART).modules[0].classes[0]

    with context("with no type, as the JavaScript render writes them"):
        with it("should read each field the class body declares, on its own line"):
            expect(sorted((field.line, field.name) for field in self.cart.properties)).to(equal([(2, "customer_id"), (3, "total"), (4, "count")]))

        with it("should read the static field as static"):
            expect([field.name for field in self.cart.properties if field.is_static]).to(equal(["count"]))

        with it("should read no statement of an operation's body as a field"):
            expect([operation.name for operation in self.cart.operations]).to(equal(["add"]))
