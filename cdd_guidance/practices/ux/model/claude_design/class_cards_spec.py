"""Mamba spec for the class card a step's domain term opens in a story explorer class box: the class's heading, its
language above the first rule and its model from the rule on, shown as plain text, so a class model written from the
Clean Engineering template (a bold class name, italic terms, bold responsibility names) reads as words, not as markdown
marks; and the other classes of its model file it names, which open their own boxes."""

from expects import be_empty, contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCard

_TEMPLATE_SECTION = [
    "### **Cart** <<Aggregate Root>>",
    "",
    "The *Cart* is the books a customer means to buy.",
    "",
    "- **Lines.** The Cart adds a *CartLine* for each book.",
    "",
    "---",
    "+ add(book: Book) -> CartLine",
]


with description("a class card of a class written from the Clean Engineering template") as self:
    with before.all:
        self.card = ClassCard.from_section(_TEMPLATE_SECTION)

    with it("should title the card with the class's name and its stereotypes, without the bold marks"):
        expect(self.card.title).to(equal("Cart «Aggregate Root»"))

    with it("should show the class's language above the rule, without its bold and italic marks, keeping its bullets"):
        expect(self.card.language).to(equal("The Cart is the books a customer means to buy.\n\n- Lines. The Cart adds a CartLine for each book."))

    with it("should show the class's model from the rule on, the rule as a dashed line"):
        expect(self.card.model).to(equal("– – –\n+ add(book: Book) -> CartLine"))

    with it("should name the class without its stereotypes"):
        expect(self.card.name).to(equal("Cart"))

    with description("whose model file writes other classes"):
        with before.all:
            line = ClassCard.from_section(["### CartLine <<Entity>>", "A book in the cart."])
            book = ClassCard.from_section(["### Book <<Entity>>", "A book in the shop."])
            self.linked = self.card.linking({"m#cart": self.card, "m#cartline": line, "m#book": book})

        with it("should link each other class its language and model name, in each spelling it writes, to that class's card"):
            expect(self.linked.links).to(equal({"CartLine": "m#cartline", "book": "m#book", "Book": "m#book"}))

        with it("should not link the class to itself"):
            expect(list(self.linked.links)).not_to(contain("Cart"))


with description("a class card whose model gathers its members into one section for each concept"):
    with it("should hold each concept with its members, each member with the lines set in under it"):
        card = ClassCard.from_section(["### Cart", "A cart.", "---", "// Cart", "+ id: string", "\t// identity", "", "// Lines",
                                       "+ lines: Line[]", "+ addLine(plan: Plan): Line", "\t// stores"])
        expect(card.sections).to(equal([
            {"n": "Cart", "m": [{"x": "+ id: string", "d": "    // identity"}]},
            {"n": "Lines", "m": [{"x": "+ lines: Line[]", "d": ""}, {"x": "+ addLine(plan: Plan): Line", "d": "    // stores"}]},
        ]))

    with it("should hold the members of a model with no concept in one section with no name"):
        card = ClassCard.from_section(["### Line", "---", "+ price: number"])
        expect(card.sections).to(equal([{"n": "", "m": [{"x": "+ price: number", "d": ""}]}]))


with description("a class card of a class written with no rule"):
    with it("should start its model at its first member line"):
        card = ClassCard.from_section(["### Line", "A line on a plan.", "+ price: number"])
        expect((card.language, card.model)).to(equal(("A line on a plan.", "+ price: number")))

    with it("should keep a section with no member line all language"):
        card = ClassCard.from_section(["### Line", "A line on a plan."])
        expect(card.model).to(be_empty)
