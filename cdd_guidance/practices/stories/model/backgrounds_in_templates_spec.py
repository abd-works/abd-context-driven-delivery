"""A Background edited in the shape CDD's own scenario templates teach: its scenarios inside its block in the story
tests, one realization block under its givens in the scenarios file. The first edit of each is the first call of a server
whose graph holds names only."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import JAVASCRIPT, PYTHON, SCENARIOS, STORY, TYPESCRIPT, Shop
from cdd_guidance.practices.stories.model.fixtures.filled_templates import BOOKS_IN_CART, TEMPLATE_FILES
from space.session.spec_support.spec_folders import SPEC_FOLDERS

BACKGROUND = f"{STORY}/background"
CODE = (PYTHON, TYPESCRIPT, JAVASCRIPT)
PYTHON_GIVEN = '        with given("a customer has a cart"):\n            raise NotImplementedError  # domain state only\n'


class TemplatesEdited:
    """The Bookshop of the templates after each of edits, a node tool, the path of its node and what else it takes."""

    def __init__(self, *edits: tuple, files: "dict | None" = None) -> None:
        self.files = {**TEMPLATE_FILES, **(files or {})}
        self.shop = Shop(self.files)
        self.answers = [self.shop.call(tool, file=SCENARIOS, read_path=path, **arguments) for tool, path, arguments in edits]
        self.text = {file: self.shop.text(file) for file in (SCENARIOS, *CODE)}

    @property
    def failed(self) -> dict:
        told = {format: self.shop.graph.changes.failure_of(format) for format in ("python", "typescript", "javascript")}
        return {format: said for format, said in told.items() if said}

    @property
    def unlike_a_read(self) -> list:
        """Where the graph holds other than a read of the files anew."""
        held, read_anew = self.shop.said_by_the_graph(), Shop.read_again_from(self.shop).said_by_the_graph()
        return [said for said in held if said not in read_anew] + [f"missing {said}" for said in read_anew if said not in held]


with description("a Background whose scenarios stand in its block") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that was taken out"):
        with before.all:
            own = TEMPLATE_FILES[PYTHON].replace("raise NotImplementedError  # domain state only", "cart = Cart()")
            self.edited = TemplatesEdited(("background.remove", BACKGROUND, {}), files={PYTHON: own})
            self.unlike_a_read = self.edited.unlike_a_read

        with it("should leave each scenario, one level further out, with every step of it"):
            python, brace = self.edited.text[PYTHON], self.edited.text[TYPESCRIPT]
            expect(python).to(contain('        pass  # infrastructure — teardown\n\n    with scenario("customer places an order for the books in the cart"):\n        with given("the cart holds one book"):\n            raise'))
            expect(brace).to(contain('  scenario("customer places an order for the books in the cart", ({ given, when, then }) => {\n    given("the cart holds one book", async () => {\n'))
            for file in CODE:
                said = {words: (self.edited.files[file].count(words), self.edited.text[file].count(words)) for words in ("scenario(", "when(", "then(", "the cart is empty", "no order is created")}
                expect([words for words, (before_it, after_it) in said.items() if before_it != after_it]).to(be_empty)

        with it("should take its given out of every file, and its realization block"):
            expect([file for file, text in self.edited.text.items() if "a customer has a cart" in text]).to(be_empty)
            expect(self.edited.text[SCENARIOS]).not_to(contain("<conceptX> = new"))

        with it("should tell the code a person wrote in it"):
            expect(self.edited.answers[0]["code_taken"]).to(contain("cart = Cart()"))

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(list(self.edited.failed.values()) + self.unlike_a_read).to(be_empty)

    with context("that gained a given, and one chained onto its first"):
        with before.all:
            self.edited = TemplatesEdited(("background.new_given", BACKGROUND, {"given": "Given a full shelf"}), ("step.new_continuation", f"{BACKGROUND}/step-1", {"keyword": "And", "text": "a hat"}))
            self.unlike_a_read = self.edited.unlike_a_read

        with it("should write them before the scenarios"):
            expect(self.edited.text[PYTHON]).to(contain(PYTHON_GIVEN + '        with and_("a hat"):\n            raise NotImplementedError\n        with given("a full shelf"):\n            raise NotImplementedError\n\n        with scenario('))
            expect(self.edited.text[JAVASCRIPT]).to(contain("      // domain state only\n    })\n      .and('a hat', () => {\n        throw new Error(\"not implemented\");\n      });\n    given('a full shelf', () => {\n      throw new Error(\"not implemented\");\n    });\n\n    scenario("))

        with it("should write them above the realization block that sets the givens up"):
            expect(self.edited.text[SCENARIOS]).to(contain("*Given* a customer has a cart  \n  *And* that cart holds a bookmark  \n  *And* a hat  \n*Given* a full shelf\n\n```realization\n"))

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(list(self.edited.failed.values()) + self.unlike_a_read).to(be_empty)

    with context("that lost the last given, which no story test says"):
        with before.all:
            self.edited = TemplatesEdited(("step.remove", f"{BACKGROUND}/step-1/step-1", {}))

        with it("should keep the realization block that sets the others up"):
            expect(self.edited.text[SCENARIOS]).to(contain("*Given* a customer has a cart\n\n```realization\n// a <ConceptX>"))

        with it("should leave each story test as it was, with nothing to tell"):
            expect([file for file in CODE if self.edited.text[file] != self.edited.files[file]]).to(be_empty)
            expect(self.edited.failed).to(equal({}))

    with context("whose given a story test says in other words, reworded"):
        with before.all:
            self.other = TEMPLATE_FILES[PYTHON].replace("a customer has a cart", "a shopper has a cart")
            self.edited = TemplatesEdited(
                ("step.rename", f"{BACKGROUND}/step-1", {"name": "a customer has two carts"}),
                ("scenario.rename", BOOKS_IN_CART, {"name": "customer orders"}),
                files={PYTHON: self.other},
            )

        with it("should keep that given as the person wrote it, and tell the file and the given"):
            expect(self.edited.text[PYTHON]).to(contain('with given("a shopper has a cart"):'))
            expect(list(self.edited.failed)).to(equal(["python"]))
            expect(self.edited.failed["python"]).to(contain(PYTHON))
            expect(self.edited.failed["python"]).to(contain("'a customer has a cart'"))

        with it("should write it in the others, and the next edit in all of them"):
            expect([file for file in (TYPESCRIPT, JAVASCRIPT) if "a customer has two carts" not in self.edited.text[file]]).to(be_empty)
            expect([file for file in CODE if "customer orders" not in self.edited.text[file]]).to(be_empty)

    with context("whose edits a story test takes later, its format chosen after they were made"):
        with before.all:
            self.edited = TemplatesEdited()
            shop = self.edited.shop
            chosen = {"session": ".sessions/shop/session.json", "practice": "stories", "fidelity": "acceptance_tests", "format": "python"}
            shop.call("fidelity-session-output.choose_format", **chosen, is_chosen=False)
            for tool, path, arguments in (("step.rename", f"{BACKGROUND}/step-1", {"name": "one cart"}), ("background.new_given", BACKGROUND, {"given": "Given a full shelf"}), ("step.remove", f"{BACKGROUND}/step-1", {})):
                shop.call(tool, file=SCENARIOS, read_path=path, **arguments)
            shop.call("fidelity-session-output.choose_format", **chosen, is_chosen=True)
            shop.call("graph.synch")

        with it("should find each given by the words it had when the edit was made"):
            expect(self.edited.failed).to(equal({}))
            expect(self.edited.shop.text(PYTHON)).to(contain('    with background.each:\n        with given("a full shelf"):\n            raise NotImplementedError\n\n        with scenario('))
