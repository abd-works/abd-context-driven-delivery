"""The examples a story's scenarios share, kept in tables each headed by the class it holds the examples of: a table
named by a link to that class in the domain model is found by the link's target, so every example given it goes into
one table, and a table whose last example is taken out goes with its heading."""

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, OTHER_STORY, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The class Book in the shop's domain model, linked from its scenarios file as a chat writes the table's name.
BOOK = "[book](../../../.context/domain-model.md#book-aggregate-root-entity)"
# The same class, its link written with other words.
BOOKS_ON_SALE = "[books on sale](../../../.context/domain-model.md#book-aggregate-root-entity)"
STORY_HEADING = "## Story: Change Quantity\n\n"


def _with_examples(*tables: str) -> str:
    """The shop's scenarios file with Change Quantity's Examples heading holding tables, each written whole."""
    return FILES[SCENARIOS].replace(STORY_HEADING, STORY_HEADING + "### Examples\n\n" + "\n".join(tables) + "\n", 1)


def _table(heading: str, *titles: str) -> str:
    rows = "".join(f"| {title} | {price} |\n" for title, price in titles)
    return f"#### {heading}\n\n| title | price |\n| --- | --- |\n{rows}"


def _add(shop: Shop, table: str, title: str, price: str) -> None:
    shop.call("story.new_example", file=SCENARIOS, read_path=OTHER_STORY, cells={"title": title, "price": price}, table=table)


def _remove(shop: Shop, example: str) -> None:
    shop.call("example.remove", file=SCENARIOS, read_path=f"{OTHER_STORY}/{example}")


with description("the examples a story's scenarios share, in tables headed by a class of the domain model") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    # Card a6870ecdb204: pml-web's Plans robot gave ten examples the table "[plan feature](...)", and each was written
    # under a heading of its own, since the heading was compared by its words with the link as written.
    with context("that a story is given two examples of a table named by a link to the class"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _add(self.shop, BOOK, "Grand Atlas", "20")

        with it("should write the second example as a row of the first one's table"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table(BOOK, ("Tiny Tales", "5"), ("Grand Atlas", "20")))))

    with context("that a story's table is headed by a link to the class, given an example of a table linking the class in other words"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _add(self.shop, BOOKS_ON_SALE, "Grand Atlas", "20")

        with it("should write the example as a row of that table"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table(BOOK, ("Tiny Tales", "5"), ("Grand Atlas", "20")))))

    with context("that a story's table is headed by a link to the class, given an example of a table named by the heading's words"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _add(self.shop, "book", "Grand Atlas", "20")

        with it("should write the example as a row of that table"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table(BOOK, ("Tiny Tales", "5"), ("Grand Atlas", "20")))))

    with context("that a story's table is headed by words alone, given an example of a table named by the same words"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, "gift books", "Tiny Tales", "5")
            _add(self.shop, "gift books", "Grand Atlas", "20")

        with it("should write the example as a row of that table"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table("gift books", ("Tiny Tales", "5"), ("Grand Atlas", "20")))))

    with context("that a story's table is headed by a link to the class, given a column of a table linking the class in other words"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            self.shop.call("story.new_column", file=SCENARIOS, read_path=OTHER_STORY, name="gift", cells={"Tiny Tales": "a card"}, table=BOOKS_ON_SALE)

        with it("should write the column in that table"):
            table = f"#### {BOOK}\n\n| title | price | gift |\n| --- | --- | --- |\n| Tiny Tales | 5 | a card |\n"
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(table)))

    with context("that a story's only table loses one of its two examples"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _add(self.shop, BOOK, "Grand Atlas", "20")
            _remove(self.shop, "tiny-tales")

        with it("should take out the example's row alone"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table(BOOK, ("Grand Atlas", "20")))))

    with context("that a story's only table loses its last example"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _remove(self.shop, "tiny-tales")

        with it("should take out the table, its heading and the story's Examples heading, leaving the file as it was before"):
            expect(self.shop.text(SCENARIOS)).to(equal(FILES[SCENARIOS]))

    with context("that one of a story's two tables loses its last example"):
        with before.all:
            self.shop = Shop(chosen=())
            _add(self.shop, BOOK, "Tiny Tales", "5")
            _add(self.shop, "gift books", "Grand Atlas", "20")
            _remove(self.shop, "grand-atlas")

        with it("should take out that table and its heading, the other table kept under the Examples heading"):
            expect(self.shop.text(SCENARIOS)).to(equal(_with_examples(_table(BOOK, ("Tiny Tales", "5")))))
