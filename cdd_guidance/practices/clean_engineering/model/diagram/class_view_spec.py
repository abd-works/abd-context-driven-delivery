"""The class view a diagram format draws: an arrow joins two classes only for a relationship the model writes between
them, a property's relationship, a dependency, or a base, never because one class's name appears in another's call or
signature."""

import xml.etree.ElementTree as ET

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from harness.guidance.practice_formats import Written

# A cart whose operation takes a book and calls the book's price, with no relationship written between the two.
_UNRELATED = (
    "# shop\n\n## sales\n\n"
    "### Cart <<Entity>>\n\n------\n+ id: str\n----\n+ add(book: Book): None\n\t-> Book.price()\n\n"
    "### Book <<Entity>>\n\n------\n+ title: str\n----\n+ price(): int\n"
)
# The same cart, which writes that it depends on the book.
_DEPENDING = _UNRELATED.replace("+ add(book: Book): None\n", "+ add(book: Book): None\n---<<prices>>--> Book\n", 1)


def _arrows(text: str) -> list:
    """Each arrow the drawio class view draws for the markdown model text, as its source and target cells."""
    drawn = DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(text), Written(folder=None))
    return [(cell.get("source"), cell.get("target")) for cell in ET.fromstring(drawn).iter("mxCell") if cell.get("edge")]


with description("the class view a diagram draws"):
    with context("of two classes whose operations name each other but which write no relationship"):
        with before.all:
            self.arrows = _arrows(_UNRELATED)

        with it("should draw no arrow between them"):
            expect(self.arrows).to(equal([]))

    with context("of a class that writes a dependency on the other"):
        with before.all:
            self.arrows = _arrows(_DEPENDING)

        with it("should draw the dependency's arrow"):
            expect(self.arrows).to(equal([("shop--cart", "shop--book")]))
