"""An outline whose table stands under no Examples heading, as 14 of this repository's 87 do, is read with no examples.
Each edit of its examples is refused, saying where the heading goes: made plain, it lost its heading and kept its table;
given an example, it was written a second table."""

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

HEADED = "##### Examples\n\n| example | copies | total |"
TEXT = FILES[SCENARIOS].replace(HEADED, "| example | copies | total |", 1)
LINE = TEXT[: TEXT.index("| example | copies | total |")].count("\n") + 1
WHY = f"its table on line {LINE} stands under no Examples heading"
PRICES = "| title | price |\n| --- | --- |\n| Tiny Tales | 5 |\n"


def _refused(shop: Shop, tool: str, **arguments) -> str:
    try:
        shop.call(tool, file=SCENARIOS, read_path=COPIES, **arguments)
    except Exception as refused:  # noqa: BLE001 - whatever the tool is refused with is what the example reads
        return str(refused)
    return "answered"


with description("an outline whose table stands under no Examples heading") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({**FILES, SCENARIOS: TEXT})
        self.plain = _refused(self.shop, "scenario.make_plain")
        self.example = _refused(self.shop, "scenario.new_example", name="three copies", cells={"copies": "3", "total": "15"})
        self.column = _refused(self.shop, "scenario.rename_column", column="total", name="cost")
        self.own_data = Shop({**FILES, SCENARIOS: FILES[SCENARIOS].replace(f"{HEADED}\n| --- | --- | --- |\n| two copies | 2 | 10 |\n", PRICES)})
        self.beside_data = _refused(self.own_data, "scenario.new_example", name="three copies", cells={"copies": "3", "total": "15"})

    with after.all:
        self.made.remove()

    with it("should not be made plain"):
        expect(self.plain).to(contain(WHY))

    with it("should be given no example"):
        expect(self.example).to(contain(WHY))

    with it("should have no column changed"):
        expect(self.column).to(contain(WHY))

    with it("should keep its file as it was"):
        expect(self.shop.text(SCENARIOS)).to(equal(TEXT))

    with it("should be given its first example when the table is a step's own data"):
        expect(self.beside_data).to(equal("answered"))
