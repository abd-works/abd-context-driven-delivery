"""A step's link to a class whose path other nodes of the models share: a parameter of an operation that takes the class,
as 366 of this repository's 611 step links name, or a class of the same name in another model document, as 58 of its class
paths are. The class is told by its type, then by the link the step writes or the document the caller names."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, OPENED, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

COUNTER, DESK = "shop/counter/.context/counter-model.md", "shop/desk/.context/desk-model.md"
TO_COUNTER, TO_DESK = f"../../../{COUNTER}#till", f"../../../{DESK}#till"
# Till and a parameter called till, which the model reads at one path.
MODEL = "# shop/{place}\n\n## Till\n\nThe till of the {place}.\n\n+ Till(name: str)\n------\n+ name: str\n----\n+ join(till: Till): None\n"
SAID = "*When* the Customer opens the Cart at the till"
TEXT = FILES[SCENARIOS].replace("*When* the Customer opens the Cart", SAID, 1)
ONE_TILL = {COUNTER: MODEL.format(place="counter")}
TWO_TILLS = {**ONE_TILL, DESK: MODEL.format(place="desk")}


def _said(link: str) -> str:
    return SAID.replace("till", link)


def _edited(models: dict, said: str, tool: str, **arguments) -> str:
    """The scenarios file once tool edited the step saying said, or what it is refused with."""
    shop = Shop({**FILES, **models, SCENARIOS: TEXT.replace(SAID, said)})
    shop.graph.reads.open_files([shop.root / model for model in models])
    try:
        shop.call(tool, file=SCENARIOS, read_path=f"{OPENED}/step-1", relation="names", **arguments)
    except Exception as refused:  # noqa: BLE001 - whatever the tool is refused with is what the example reads
        return str(refused)
    return shop.text(SCENARIOS)


with description("a step linked to a class") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("whose path a parameter shares"):
        with before.all:
            self.text = _edited(ONE_TILL, SAID, "step.link", target="till")

        with it("should lead to the class"):
            expect(self.text).to(equal(TEXT.replace(SAID, _said(f"++[till]({TO_COUNTER})++"))))

    with context("whose path a class of another model document shares"):
        with before.all:
            self.refused = _edited(TWO_TILLS, SAID, "step.link", target="till")
            self.by_document = _edited(TWO_TILLS, SAID, "step.link", target=f"[till]({TO_DESK})")
            self.taken_out = _edited(TWO_TILLS, _said(f"[till]({TO_DESK})"), "step.unlink", target="till")
            self.relinked = _edited(TWO_TILLS, _said(f"[till]({TO_DESK})"), "step.relink", old="till", new=TO_COUNTER)

        with it("should be refused, naming the document of each"):
            expect(self.refused).to(contain(f"name the one you mean by its document, {TO_COUNTER} or {TO_DESK}"))

        with it("should lead to the class whose document the link names"):
            expect(self.by_document).to(equal(TEXT.replace(SAID, _said(f"++[till]({TO_DESK})++"))))

        with it("should have the link it writes taken out"):
            expect(self.taken_out).to(equal(TEXT))

        with it("should have the link it writes led to the other"):
            expect(self.relinked).to(equal(TEXT.replace(SAID, _said(f"[till]({TO_COUNTER})"))))
