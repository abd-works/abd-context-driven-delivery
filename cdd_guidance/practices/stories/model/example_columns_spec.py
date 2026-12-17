"""The columns of an examples table edited through the node tools of the story or the scenario that writes it: in its
scenarios file, in the story tests that carry its rows, and in what the answer tells is left to do."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, JAVASCRIPT, PYTHON, SCENARIOS, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY = COPIES.rpartition("/")[0]
TABLE = "| example | copies | total |\n| --- | --- | --- |\n| two copies | 2 | 10 |\n"
BOOKS = "| title | price | gift |\n| --- | --- | --- |\n| Tiny Tales | 5 | a card |\n| Grand Atlas | 20 | a ribbon |\n"
OWN_TABLE = "| copies | shelf |\n| --- | --- |\n| 9 | A |\n"
CARRIED = '{"two copies": {"example": "two copies", "copies": "2", "total": "10"}}'
OPENED = '    with scenario("Add some copies"):\n        # examples: two copies\n        # outline-examples: ' + CARRIED + "\n"
TESTS = (PYTHON, TYPESCRIPT, JAVASCRIPT)
STEP = '"the Customer adds <copies> copies of Tiny Tales"'
# A step a tool words again is written in the quotes its format writes every step it makes in.
STEP_SAID = {PYTHON: (STEP, STEP.replace("<copies>", "<quantity>")), **{file: (STEP, STEP.replace("<copies>", "<quantity>").replace('"', "'")) for file in (TYPESCRIPT, JAVASCRIPT)}}


class Edited:
    """A Bookshop, files in place of its own, after one edit of the columns of the node at path."""

    def __init__(self, tool: str, path: str = COPIES, files: dict = {}, **arguments: str) -> None:
        self.files = {**FILES, **files}
        self.shop = Shop(self.files)
        self.refused = ""
        self.answer = {}
        before = self.shop.graph.changes.last_position
        try:
            self.answer = self.shop.answer(tool, file=SCENARIOS, read_path=path, **arguments)
        except Exception as refused:  # noqa: BLE001 - whatever the tool is refused with is what the example reads
            self.refused = str(refused)
        # How many changes the edit gave the change log: none for one refused (card 216e8e8cf16c).
        self.logged = self.shop.graph.changes.last_position - before
        self.changed = [file for file, text in self.files.items() if self.shop.text(file) != text]
        self.failed = [failed for format in ("python", "typescript", "javascript") if (failed := self.shop.graph.changes.failure_of(format))]

    def replaced(self, file: str, *changes: tuple) -> bool:
        """Whether file says what it said before with each of changes made, and nothing else."""
        text = self.files[file]
        for old, new in changes:
            assert old in text, old
            text = text.replace(old, new)
        return self.shop.text(file) == text


def _carrying(cells: str) -> tuple:
    """The line of rows a story test carries, saying cells in place of its own."""
    return (CARRIED, f'{{"two copies": {{{cells}}}}}')


def _scenarios(*changes: tuple) -> dict:
    text = FILES[SCENARIOS]
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new, 1)
    return {SCENARIOS: text}


with description("the columns of a Scenario Outline's Examples table") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("given a new one before another, where a step of the outline holds a table of its own"):
        with before.all:
            step = "*When* the Customer adds <copies>"
            self.edited = Edited("scenario.new_column", files=_scenarios((step, f"{OWN_TABLE}\n{step}")), name="gift", before="total", cells={"two copies": "a card"})

        with it("should hold it there, with what each example says, in its own table alone"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (TABLE, "| example | copies | gift | total |\n| --- | --- | --- | --- |\n| two copies | 2 | a card | 10 |\n"))).to(equal(True))

        with it("should carry it in each story test"):
            carried = _carrying('"example": "two copies", "copies": "2", "gift": "a card", "total": "10"')
            expect([self.edited.replaced(file, carried) for file in TESTS]).to(equal([True] * 3))
            expect(self.edited.failed).to(be_empty)

    with context("given one that says something for an example it does not hold"):
        with before.all:
            self.edited = Edited("scenario.new_column", name="gift", cells={"ten copies": "a card"})

        with it("should be refused, naming those it holds"):
            expect(self.edited.refused).to(contain("holds no example ten copies; it holds two copies"))
            expect(self.edited.changed).to(be_empty)

        with it("should give the change log no change"):
            expect(self.edited.logged).to(equal(0))

    with context("with one called by another name"):
        with before.all:
            self.edited = Edited("scenario.rename_column", files=_scenarios(("| two copies | 2 | 10 |\n", "| two copies | 2 | 10 |\n\n```realization\ncart.add(book, <copies>)\n```\n")), column="copies", name="quantity")

        with it("should say the new name in its table and in the steps that take their values from it"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (TABLE, TABLE.replace("copies | total", "quantity | total")), ("adds <copies> copies", "adds <quantity> copies"))).to(equal(True))

        with it("should say it in the rows and the steps of each story test"):
            carried = _carrying('"example": "two copies", "quantity": "2", "total": "10"')
            expect([self.edited.replaced(file, carried, STEP_SAID[file]) for file in TESTS]).to(equal([True] * 3))
            expect(self.edited.failed).to(be_empty)

        with it("should tell each other line of the scenario that still says the old one"):
            line = self.edited.shop.text(SCENARIOS).splitlines().index("cart.add(book, <copies>)") + 1
            expect(self.edited.answer["text_left"]).to(equal(f"{SCENARIOS} still names the column copies, now called quantity: line {line}, `cart.add(book, <copies>)`: change each by hand"))

        with it("should tell the code that says it, which nobody's tool rewrites"):
            line = FILES[PYTHON].splitlines().index("            cart.add(tiny_tales(), copies)") + 1
            expect(self.edited.answer["code_left"]).to(contain(f"{PYTHON}\n{line}: cart.add(tiny_tales(), copies)", TYPESCRIPT, JAVASCRIPT))

    # Card 4f2106e4bc60: a table with two columns of one name gives each example two cells under one name.
    with context("with one called by the name another column of the table has"):
        with before.all:
            self.edited = Edited("scenario.rename_column", column="copies", name="total")

        with it("should be refused, naming the column already there"):
            expect(self.edited.refused).to(contain("has a column total already"))

        with it("should give the change log no change"):
            expect(self.edited.logged).to(equal(0))

        with it("should leave every file as it was"):
            expect(self.edited.changed).to(be_empty)

    with context("with one moved before another"):
        with before.all:
            self.edited = Edited("scenario.move_column", column="total", before="copies")

        with it("should stand there with its cells, in the scenarios file and in each story test"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (TABLE, "| example | total | copies |\n| --- | --- | --- |\n| two copies | 10 | 2 |\n"))).to(equal(True))
            expect([self.edited.replaced(file, _carrying('"example": "two copies", "total": "10", "copies": "2"')) for file in TESTS]).to(equal([True] * 3))

    with context("with one that no step names taken out"):
        with before.all:
            self.edited = Edited("scenario.remove_column", files=_scenarios(("the Cart total is <total>", "the Cart total is right")), column="total")

        with it("should be gone with its cells, in the scenarios file and in each story test"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (TABLE, "| example | copies |\n| --- | --- |\n| two copies | 2 |\n"))).to(equal(True))
            expect([self.edited.replaced(file, _carrying('"example": "two copies", "copies": "2"')) for file in TESTS]).to(equal([True] * 3))

        with it("should tell the code that says it"):
            line = FILES[PYTHON].splitlines().index("            assert cart.total == total") + 1
            expect(self.edited.answer["code_left"]).to(contain(f"{PYTHON}\n{line}: assert cart.total == total"))

    with context("with one a step takes its value from taken out"):
        with before.all:
            self.edited = Edited("scenario.remove_column", column="total")

        with it("should be refused, with every file as it was"):
            expect(self.edited.refused).to(contain("a step takes its value from the column total"))
            expect(self.edited.changed).to(be_empty)

        with it("should give the change log no change"):
            expect(self.edited.logged).to(equal(0))

    with context("with the one that names each row taken out"):
        with before.all:
            self.edited = Edited("scenario.remove_column", column="example")

        with it("should be refused, since the examples would lose their names"):
            expect(self.edited.refused).to(contain("two copies would be called example-1"))
            expect(self.edited.changed).to(be_empty)

        with it("should give the change log no change"):
            expect(self.edited.logged).to(equal(0))

    with context("whose rows a story test writes as scenarios of their own"):
        with before.all:
            two = TABLE + "| three copies | 3 | 15 |\n"
            run = '    with scenario("Add some copies | two copies | 2 | 10"):\n'
            body = FILES[PYTHON].split(OPENED)[1].split("\n\n")[0].rstrip("\n") + "\n"
            body = body.replace("<copies>", "2").replace("<total>", "10")
            other = "\n" + run.replace("two copies | 2 | 10", "three copies | 3 | 15") + body.replace("adds 2 ", "adds 3 ").replace("is 10", "is 15")
            written = FILES[PYTHON].replace(OPENED, run).replace("<copies>", "2").replace("<total>", "10").replace(body, body + other, 1)
            self.files = {**_scenarios((TABLE, two)), PYTHON: written}

        with context("with one moved"):
            with before.all:
                self.edited = Edited("scenario.move_column", files=self.files, column="total", before="copies")

            with it("should call each of those scenarios by its cells as they now stand"):
                expect(self.edited.failed).to(be_empty)
                expect(self.edited.replaced(PYTHON, ("two copies | 2 | 10", "two copies | 10 | 2"), ("three copies | 3 | 15", "three copies | 15 | 3"))).to(equal(True))

        with context("where the move gives each of two the cells the other had"):
            with before.all:
                table = "| copies | total |\n| --- | --- |\n| 2 | 3 |\n| 3 | 2 |\n"
                files = {**self.files, **_scenarios((TABLE, table)), PYTHON: self.files[PYTHON].replace("two copies | 2 | 10", "2 | 3").replace("three copies | 3 | 15", "3 | 2")}
                self.edited = Edited("scenario.move_column", files=files, column="total", before="copies")
                self.was = files[PYTHON]

            with it("should call each by the cells of its own row"):
                expect(self.edited.failed).to(be_empty)
                was, now = self.was.split("copies | 2 | 3"), self.edited.shop.text(PYTHON).split("copies | 3 | 2")
                expect(now).to(equal([was[0], was[1].replace("copies | 3 | 2", "copies | 2 | 3")]))

        with context("one of which no row gives its name, with a column moved"):
            with before.all:
                stray = {**self.files, PYTHON: self.files[PYTHON].replace("three copies | 3 | 15", "three copies | three | 15")}
                self.edited = Edited("scenario.move_column", files=stray, column="total", before="copies")

            with it("should leave them all as they were, and say why"):
                expect(self.edited.replaced(PYTHON)).to(equal(True))
                expect(str(self.edited.failed)).to(contain("Add some copies | three copies | three | 15"))

with description("the columns of an examples table a story's scenarios share") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("given a new one, after its others"):
        with before.all:
            self.edited = Edited("story.new_column", STORY, name="shelf", table="books")

        with it("should hold it, and each story test should carry it"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (BOOKS, "| title | price | gift | shelf |\n| --- | --- | --- | --- |\n| Tiny Tales | 5 | a card |  |\n| Grand Atlas | 20 | a ribbon |  |\n"))).to(equal(True))
            expect([self.edited.shop.text(file).count('"shelf": ""') for file in TESTS]).to(equal([2] * 3))
            expect(self.edited.failed).to(be_empty)

    with context("with the first, which names its examples, called by another name"):
        with before.all:
            self.edited = Edited("story.rename_column", STORY, column="title", name="book")

        with it("should keep each example's name and path"):
            expect(self.edited.refused).to(be_empty)
            expect(self.edited.replaced(SCENARIOS, (BOOKS, BOOKS.replace("title", "book")))).to(equal(True))
            held = self.edited.shop.graph.practices.named("stories").reading.in_graph
            expect([node.row for node in held.nodes("Example") if node.path == f"{STORY}/tiny-tales"]).to(equal([{"example": "Tiny Tales", "book": "Tiny Tales", "price": "5", "gift": "a card", "group": "books"}]))

    with context("with another moved before the first"):
        with before.all:
            self.edited = Edited("story.move_column", STORY, column="gift", before="title")

        with it("should be refused, since its examples would be called by it"):
            expect(self.edited.refused).to(contain("Tiny Tales would be called a card"))
            expect(self.edited.changed).to(be_empty)

        with it("should give the change log no change"):
            expect(self.edited.logged).to(equal(0))

    with context("with one a scenario's step names taken out"):
        with before.all:
            self.edited = Edited("story.remove_column", STORY, files=_scenarios(("the Customer opens the Cart", "the Customer opens the Cart with {gift}")), column="gift")

        with it("should be gone, and the step told"):
            expect(self.edited.refused).to(be_empty)
            line = next(at for at, line in enumerate(self.edited.shop.text(SCENARIOS).splitlines(), start=1) if "{gift}" in line)
            expect(self.edited.answer["text_left"]).to(contain(f"still names the column gift, taken out: line {line}, `*When* the Customer opens the Cart with {{gift}}`"))

    with context("edited a second time, once the first edit put the line of examples in above the story"):
        with before.all:
            first = Edited("story.new_column", STORY, name="shelf")
            first.shop.answer("story.remove_column", file=SCENARIOS, read_path=STORY, column="shelf")
            self.carried = [first.shop.text(file).count('"gift": "a card"') - first.shop.text(file).count('"shelf"') for file in TESTS]
            self.failed = [first.shop.graph.changes.failure_of(format) for format in ("python", "typescript", "javascript")]

        with it("should find that line in each story test"):
            expect(self.carried).to(equal([1] * 3))
            expect([failed for failed in self.failed if failed]).to(be_empty)

    with context("edited twice, where a story test has no comment above its story"):
        with before.all:
            files = {file: FILES[file].replace("/**\n * Story: Add Book To Cart\n * Actor: Customer\n */\n", "") for file in (TYPESCRIPT, JAVASCRIPT)}
            self.edited = Edited("story.new_column", STORY, files=files, name="shelf", table="books")
            self.once = [self.edited.shop.text(file) for file in TESTS]
            self.edited.shop.answer("story.rename_column", file=SCENARIOS, read_path=STORY, column="shelf", name="place")
            self.twice = [self.edited.shop.text(file) for file in TESTS]

        with it("should carry the examples on one line in each story test, as they are now"):
            expect([text.count("background-examples:") for text in self.twice]).to(equal([1] * 3))
            expect(self.twice).to(equal([text.replace('"shelf"', '"place"') for text in self.once]))
