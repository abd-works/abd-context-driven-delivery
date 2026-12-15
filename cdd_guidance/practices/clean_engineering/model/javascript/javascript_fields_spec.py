"""The fields a JavaScript class declares, read back from its code: a field is written with no type, as the JavaScript
render writes it (`customer_id;`), with a value (`total = 0;`), or static, and each is read on its own line, so a render
written onto the file finds the fields the class already holds."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.javascript.javascript_class_model import JavaScriptCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared

_CART = (
    "class Cart {\n"
    "  customer_id;\n"
    "  total = 0;\n"
    "  static count = 1;\n"
    "  static newest;\n"
    "\n"
    "  add(item) {\n"
    "    this.items = [item];\n"
    "    return item;\n"
    "  }\n"
    "}\n"
)

def _with_field(declaration: str, kind: str = "") -> list[str]:
    """The lines a field declared as a class card writes it puts in the class, read on its own."""
    lines = _CART.splitlines()
    read = JavaScriptCleanEngineeringModel().class_type("Cart", 1).span_read(lines, JavaScriptCleanEngineeringModel)
    return [line for line in MemberLines(read, lines).added(member_declared(declaration), kind) if line not in lines]


with description("a JavaScript class that declares its fields"):
    with before.all:
        self.cart = JavaScriptCleanEngineeringModel().parse(_CART).modules[0].classes[0]

    with context("with no type, as the JavaScript render writes them"):
        with it("should read each field the class body declares, on its own line"):
            expect(sorted((field.line, field.name) for field in self.cart.properties)).to(equal([(2, "customer_id"), (3, "total"), (4, "count"), (5, "newest")]))

        with it("should read the static field as static"):
            expect([field.name for field in self.cart.properties if field.is_static]).to(equal(["count", "newest"]))

        with it("should read no statement of an operation's body as a field"):
            expect([operation.name for operation in self.cart.operations]).to(equal(["add"]))

    with context("and is given another"):
        with it("should declare it on a line of its own, with no constructor"):
            expect(_with_field("+ weight: number")).to(equal(["  weight;"]))

        with it("should declare a static one static"):
            expect(_with_field("+ weight: number", "static")).to(equal(["  static weight;"]))
