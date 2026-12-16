"""A scenario moved to another story, after the scenarios it holds or just before one of them, in its scenarios file and
in each story test that writes it, with the code a person wrote in it (card 9d08cfbe8d98)."""

from expects import be_empty, be_false, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import BARE_STORY, COPIES, FILES, MAP, ONE_BOOK, OPENED, OTHER_STORY, PAYING, PYTHON, SCENARIOS, SESSION, STORY, TYPESCRIPT, Shop
from cdd_guidance.practices.stories.model.fixtures.moved_in_bookshop import Moved
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused
from cdd_guidance.practices.stories.model.story_map import StoryNodeNotFound
from space.session.spec_support.spec_folders import SPEC_FOLDERS

UNDER, BEFORE = "scenario.move_under", "scenario.move_before"
PAID = f"{PAYING}/pay-by-card"
PAYING_SCENARIOS = f"story_tests/{PAYING}/pay_for_cart_story.test.md"
PAYING_PYTHON = f"story_tests/{PAYING}/pay_for_cart_story.test.py"
PAYING_TYPESCRIPT = f"story_tests/{PAYING}/pay_for_cart_story.test.ts"
EMPTYING_SCENARIOS = f"story_tests/{BARE_STORY}/empty_cart_story.test.md"
EMPTYING_PYTHON = f"story_tests/{BARE_STORY}/empty_cart_story.test.py"
SERVER_PYTHON = PYTHON.replace("_story.test.py", "_server_story.test.py")

# Pay For Cart with a scenario and story tests of its own, and the helpers Add one book uses beside Add Book To Cart.
WRITTEN = {
    PAYING_SCENARIOS: "## Story: Pay For Cart\n\n### Behaviors\n\n#### Scenario: Pay by card\n\n*When* the Customer pays by card  \n*Then* the order is paid\n",
    PAYING_PYTHON: '''from story_test import scenario, story, then, when
from shop import Cart

# Story: Pay For Cart
# Actor: Customer
with story("Pay For Cart"):
    with scenario("Pay by card"):
        with when("the Customer pays by card"):
            pay(Cart())
''',
    PAYING_TYPESCRIPT: '''import { scenario, story } from "../../../story-test";

/**
 * Story: Pay For Cart
 */
story("Pay For Cart", () => {
  scenario("Pay by card", ({ when }) => {
    when("the Customer pays by card", () => {
      pay();
    });
  });
});
''',
    SCENARIOS: FILES[SCENARIOS].replace("the Customer adds Tiny Tales  ", "the Customer adds Tiny Tales, as [the rules](../rules.md) say  "),
    PYTHON: FILES[PYTHON].replace("from story_test import given, scenario, story, then, when\n", '''from story_test import given, scenario, story, then, when
from shop import Cart, Book as Tome
import prices

PRICE = prices.of("Tiny Tales")


def tiny_tales():
    """The cheapest book."""
    return Tome("Tiny Tales", PRICE)
''').replace('    with scenario("Add one book"):', '    # Bought most often.\n    with scenario("Add one book"):'),
    TYPESCRIPT: FILES[TYPESCRIPT].replace('from "../../../story-test";\n', '''from "../../../story-test";
import { Cart } from "../../../../src/cart";
import prices from "../../prices";

let cart: Cart;

/** The cheapest book. */
function tinyTales() {
  return { title: "Tiny Tales", price: prices.of("Tiny Tales") };
}
'''),
}
ONE_BOOK_PYTHON = '''    # Bought most often.
    with scenario("Add one book"):
        with given("the **Customer** has an empty Cart"):
            cart = Cart()
        with when("the Customer adds Tiny Tales"):
            cart.add(tiny_tales())
        with then("the Cart total is 5"):
            assert cart.total == 5
'''
COPIES_BLOCK = WRITTEN[PYTHON][WRITTEN[PYTHON].index('    with scenario("Add some copies")'):WRITTEN[PYTHON].index('    with scenario("Open the Cart")')]
RUNS = "".join(f'''    with scenario("Add some copies | {example}"):
        with when("the Customer adds {copies} copies of Tiny Tales"):
            cart.add(tiny_tales(), {copies})
''' for example, copies in (("two copies | 2 | 10", 2), ("three copies | 3 | 15", 3)))
THREE_COPIES = WRITTEN[SCENARIOS].replace("| two copies | 2 | 10 |\n", "| two copies | 2 | 10 |\n| three copies | 3 | 15 |\n")


with description("a scenario moved to another story") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that has scenarios and story tests of its own"):
        with before.all:
            self.moved = Moved(ONE_BOOK, PAYING, WRITTEN, UNDER, SCENARIOS)
            self.text = self.moved.shop.text

        with it("should stand last in that story's scenarios file, with its note, its links leading where they did"):
            expect(self.text(PAYING_SCENARIOS)).to(contain("*Then* the order is paid\n\n#### Scenario: Add one book\n\n*Given* the **Customer** has an empty Cart", "[the rules](../../rules.md)", "> Requested 2026-12-14, not built yet: the gift."))
            expect(self.text(SCENARIOS)).not_to(contain("Add one book"))

        with it("should stand last in that story's story tests, its code and the comment above it as they were"):
            expect(self.text(PAYING_PYTHON)).to(contain(f"            pay(Cart())\n{ONE_BOOK_PYTHON}"))
            expect(self.text(PAYING_TYPESCRIPT)).to(contain('      pay();\n    });\n  });\n\n  scenario("Add one book"'))
            expect([name for name in (PYTHON, TYPESCRIPT) if "Add one book" in self.text(name)]).to(be_empty)

        with it("should have there each import, value and helper its code uses, once"):
            expect(self.text(PAYING_PYTHON)).to(contain("import scenario, story, then, when, given\nfrom shop import Cart, Book as Tome\nimport prices\n", 'PRICE = prices.of("Tiny Tales")\n', "def tiny_tales():\n"))
            expect(self.text(PAYING_TYPESCRIPT)).to(contain('import { Cart } from "../../../../src/cart";\nimport prices from "../../prices";\n', "let cart: Cart;\n", "function tinyTales() {"))
            expect([self.text(PAYING_PYTHON).count("def tiny_tales"), self.text(PYTHON).count("def tiny_tales")]).to(equal([1, 1]))

        with it("should be answered at its new path and file"):
            expect([self.moved.answer["read_path"], self.moved.answer["file"]]).to(equal([f"{PAYING}/add-one-book", PAYING_SCENARIOS]))

        with it("should be in every format, on the graph as a fresh read of the files gives it"):
            expect(self.moved.failed).to(be_empty)
            expect(self.moved.said).to(equal(self.moved.read_again))

    # A chat named the story by its path alone, which was handed to the story's loader as its file, and the move failed
    # with a TypeError (card 967f33d57d1f). The path alone names a story in the file the call names; a story written
    # elsewhere is refused naming the file that holds it, as every Stories node named by the wrong file is.
    with context("named by its path alone, written in the scenarios file the call names"):
        with before.all:
            self.shop = Shop(FILES)
            self.answer = self.shop.answer(UNDER, file=SCENARIOS, read_path=OPENED, parent=OTHER_STORY)

        with it("should stand last under that story's heading, answered at its new path"):
            expect(self.shop.text(SCENARIOS)).to(contain("## Story: Change Quantity\n\n### Behaviors\n\n#### Scenario: Change to two copies\n"))
            expect(self.answer["read_path"]).to(equal(f"{OTHER_STORY}/open-the-cart"))

    with context("named by its path alone, written in another file"):
        with before.all:
            self.shop = Shop({**FILES, PAYING_SCENARIOS: WRITTEN[PAYING_SCENARIOS]})
            try:
                self.shop.answer(UNDER, file=SCENARIOS, read_path=ONE_BOOK, parent=PAYING)
            except StoryNodeNotFound as refused:
                self.refused = str(refused)

        with it("should be refused, naming the file that holds the story, and change no file"):
            expect(self.refused).to(contain(f"there is no story named {PAYING}", f"{MAP} holds it"))
            expect(self.shop.text(SCENARIOS)).to(equal(FILES[SCENARIOS]))

    with context("moved by graph.batch, the story named by its file and path"):
        with before.all:
            self.shop = Shop({**FILES, PAYING_SCENARIOS: WRITTEN[PAYING_SCENARIOS]})
            moved = {"file": SCENARIOS, "read_path": ONE_BOOK, "parent": {"file": MAP, "read_path": PAYING}}
            self.batch = self.shop.answer("graph.batch", edits=[{"tool": UNDER, "arguments": moved}])

        with it("should stand last in that story's scenarios file, answered at its new path"):
            expect(self.shop.text(PAYING_SCENARIOS)).to(contain("*Then* the order is paid\n\n#### Scenario: Add one book\n"))
            expect([self.batch["failed"], self.batch["answer"]["read_path"]]).to(equal([False, f"{PAYING}/add-one-book"]))

    with context("that has none"):
        with before.all:
            self.moved = Moved(ONE_BOOK, BARE_STORY, tool=UNDER, file=SCENARIOS)

        with it("should stand in a scenarios file and a story test made for that story"):
            expect(self.moved.shop.text(EMPTYING_SCENARIOS)).to(contain("## Story: Empty Cart\n\n### Behaviors\n\n#### Scenario: Add one book\n"))
            expect(self.moved.shop.text(EMPTYING_PYTHON)).to(contain('with story("Empty Cart"):\n    with scenario("Add one book"):\n'))
            expect([self.moved.shop.text(EMPTYING_PYTHON).count("scenario("), self.moved.failed]).to(equal([1, []]))

        with it("should be on the graph as a fresh read of the files gives it"):
            expect(self.moved.said).to(equal(self.moved.read_again))

    with context("of the same scenarios file, a server story test writing it too"):
        with before.all:
            self.moved = Moved(OPENED, OTHER_STORY, {SERVER_PYTHON: FILES[PYTHON].replace("cart = Cart()", "cart = served()")}, UNDER, SCENARIOS, SCENARIOS)

        with it("should stand last under that story's heading"):
            expect(self.moved.shop.text(SCENARIOS)).to(contain("## Story: Change Quantity\n\n### Behaviors\n\n#### Scenario: Change to two copies\n"))
            expect(self.moved.shop.text(SCENARIOS).rstrip().endswith("#### Scenario: Open the Cart\n\n*When* the Customer opens the Cart")).to(equal(True))

        with it("should stand in a story test of each tier that wrote it"):
            made = [self.moved.shop.text(f"story_tests/{OTHER_STORY}/change_quantity{tier}_story.test.py") for tier in ("", "_server")]
            expect([("cart = Cart()" in text, "cart = served()" in text) for text in made]).to(equal([(True, False), (False, True)]))
            expect(self.moved.said).to(equal(self.moved.read_again))

    with context("before a scenario of that story, an outline whose examples are scenarios of their own in a story test"):
        with before.all:
            self.moved = Moved(COPIES, PAID, {**WRITTEN, SCENARIOS: THREE_COPIES, PYTHON: WRITTEN[PYTHON].replace(COPIES_BLOCK, RUNS)}, BEFORE, SCENARIOS, PAYING_SCENARIOS)

        with it("should stand just before it with its Examples table"):
            expect(self.moved.shop.text(PAYING_SCENARIOS)).to(contain("### Behaviors\n\n#### Scenario Outline: Add some copies\n", "| three copies | 3 | 15 |\n\n#### Scenario: Pay by card\n"))

        with it("should take each of those scenarios, in their order"):
            expect(self.moved.shop.text(PAYING_PYTHON)).to(contain(f'with story("Pay For Cart"):\n{RUNS}    with scenario("Pay by card"):\n'))
            expect(self.moved.shop.text(PYTHON)).not_to(contain("Add some copies"))
            expect([self.moved.failed, self.moved.said]).to(equal([[], self.moved.read_again]))

    with context("out of one that has a Background"):
        with before.all:
            background = "### Background\n\n*Given* an open till  \n*And* a Clerk\n\n### Behaviors\n\n#### Scenario: Add one book"
            self.moved = Moved(ONE_BOOK, PAYING, {**WRITTEN, SCENARIOS: FILES[SCENARIOS].replace("### Behaviors\n\n#### Scenario: Add one book", background)}, UNDER, SCENARIOS)

        with it("should leave it there, and say which givens the scenario no longer has"):
            expect(self.moved.shop.text(PAYING_SCENARIOS)).not_to(contain("an open till"))
            expect(self.moved.answer["text_left"]).to(contain("the Background of Add Book To Cart", "'an open till' and 'a Clerk'"))

    with context("whose story test has another helper of the same name"):
        with before.all:
            paying = WRITTEN[PAYING_PYTHON].replace("\n# Story: Pay", "\ndef tiny_tales():\n    return None\n\n\n# Story: Pay")
            self.moved = Moved(ONE_BOOK, PAYING, {**WRITTEN, PAYING_PYTHON: paying}, UNDER, SCENARIOS)
            self.waited = [self.moved.shop.text(file) == text for file, text in ((PAYING_PYTHON, paying), (PYTHON, WRITTEN[PYTHON]))]
            (self.moved.shop.root / PAYING_PYTHON).write_text(paying.replace("def tiny_tales", "def small_tales"), encoding="utf-8")
            self.synched = self.moved.shop.call("graph.synch")

        with it("should leave both story tests as they were, and say which helper and where"):
            expect(self.waited).to(equal([True, True]))
            expect(self.moved.failed).to(contain(contain("line 4, `def tiny_tales():`, declares tiny_tales otherwise", PAYING_PYTHON)))

        with it("should be written there by graph.synch, once one of them has another name"):
            expect(self.synched["waiting"]).to(be_empty)
            expect(["Add one book" in self.moved.shop.text(file) for file in (PAYING_PYTHON, PYTHON)]).to(equal([True, False]))

    with context("that has a scenario of its name"):
        with before.all:
            self.shop = Shop({**FILES, PAYING_SCENARIOS: WRITTEN[PAYING_SCENARIOS].replace("Pay by card", "Add one book")})
            try:
                self.shop.call(UNDER, file=SCENARIOS, read_path=ONE_BOOK, parent={"file": MAP, "read_path": PAYING})
            except StoryMapEditRefused as refused:
                self.refused = str(refused)

        with it("should be refused, saying why, and change no file"):
            expect(self.refused).to(contain("Pay For Cart has a scenario called Add one book already: rename one of them first"))
            expect(self.shop.text(SCENARIOS)).to(equal(FILES[SCENARIOS]))

    with context("while Python is off, renamed there, and Python chosen again"):
        with before.all:
            self.shop = Shop({**FILES, **WRITTEN})
            chosen = {"session": SESSION, "practice": "stories", "fidelity": "acceptance_tests", "format": "python"}
            self.shop.call("fidelity-session-output.choose_format", **chosen, is_chosen=False)
            self.shop.answer(UNDER, file=SCENARIOS, read_path=ONE_BOOK, parent={"file": MAP, "read_path": PAYING})
            self.shop.answer("scenario.rename", file=PAYING_SCENARIOS, read_path=f"{PAYING}/add-one-book", name="Buy one book")
            self.shop.call("fidelity-session-output.choose_format", **chosen, is_chosen=True)
            self.synched = self.shop.call("graph.synch")

        with it("should stand in the story test of the story it moved to, by the name it has now"):
            expect(self.synched["waiting"]).to(be_empty)
            expect(self.shop.text(PAYING_PYTHON)).to(contain('with scenario("Buy one book")'))
            expect("Add one book" in self.shop.text(PYTHON)).to(be_false)


with description("a scenario moved under the story that holds it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.moved = Moved(ONE_BOOK, STORY, tool=UNDER, file=SCENARIOS, parent_file=SCENARIOS)

    with after.all:
        self.made.remove()

    with it("should stand last there, in its scenarios file and its story tests"):
        expect([self.moved.shop.text(file).index("Add one book") > self.moved.shop.text(file).index("Open the Cart") for file in (SCENARIOS, PYTHON, TYPESCRIPT)]).to(equal([True, True, True]))
        expect([self.moved.failed, self.moved.said]).to(equal([[], self.moved.read_again]))
