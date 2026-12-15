"""Mamba spec: a scenarios file written after the template, rendered to a code format and back to its scenarios file.

What a person wrote around the scenarios, which no step or example holds, comes back with them: the front matter, the
story's kind, the link to the story map, the domain terms and the sentences under the story's heading, each domain
term's link in the steps, and the realization under a Given and under a When."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory, MarkdownStoryMap
from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_ADD_BOOK = Path(__file__).resolve().parent / "fixtures" / "bookshop" / "story_tests" / "fill-cart" / "add-books" / "add_book_to_cart_story.test.md"
_CHANGE_QUANTITY = _ADD_BOOK.with_name("change_cart_line_quantity_story.test.md")
_DOMAIN_MODEL = "../../../.context/domain-model.md"
_BOOK = f"++[Book]({_DOMAIN_MODEL}#book-aggregate-root-entity)++"
_CART = f"++[Cart]({_DOMAIN_MODEL}#cart-aggregate-root-entity)++"


_EMPTY_CART_GIVEN = f"  *And* the Customer has {_CART} ++empty cart++\n"
# The Background's Givens set up by statements of the flow, each Given's words a comment above its statements.
_GIVEN_REALIZATION = (
    "\n```realization\n// the Bookshop sells Book Tiny Tales\nbook = new Book(TinyTales.title, TinyTales.price)\n"
    "BookRepository.create(book)\n// the Customer has Cart empty cart\ncart = new Cart(Me.customerId)\n"
    "CartRepository.create(cart)\n```\n"
)


def _with_given_realization() -> Path:
    """The Add Book To Cart scenarios file with a realization under its Background's Givens, written in a folder of
    its own."""
    written = Path(SPEC_FOLDERS.made()) / _ADD_BOOK.name
    text = _ADD_BOOK.read_text(encoding="utf-8")
    written.write_text(text.replace(_EMPTY_CART_GIVEN, _EMPTY_CART_GIVEN + _GIVEN_REALIZATION), encoding="utf-8")
    return written


def _back_from(format: type, scenarios: Path = _ADD_BOOK) -> str:
    """The scenarios file, written from the story read back from the code format writes it in."""
    code = format(tests_root="tests")
    files = code.render(MarkdownStoryMap().parse(scenarios.read_text(encoding="utf-8")))
    story = format(tests_root="tests").parse(files).descendants.stories()[0]
    return MarkdownStory.copy_of(story).scenarios_text()


with description("a scenarios file written after the template") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that is rendered to Python and read back into its scenarios file"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.back = _back_from(PythonStoryMap)

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should open with the front matter"):
            expect(self.back.startswith("---\nfidelity: [scenarios]\nartifact: [story-scenarios]\nformat: md\n---\n\n## Story: Add Book To Cart\n")).to(equal(True))

        with it("should keep the story's kind"):
            expect(self.back).to(contain("**Story type:** website"))

        with it("should keep the link to the story map"):
            expect(self.back).to(contain("See the [story map](../../../.context/story-map.md#s-customer----add-book-to-cart) for where this story sits."))

        with it("should keep the domain terms, each with its link"):
            expect(self.back).to(contain(f"### Domain terms\n\n- {_BOOK} — a title the Bookshop sells at a price\n"))

        with it("should link each domain term and each example a step names"):
            expect(self.back).to(contain(f"*When* the Customer adds {_BOOK} ++[Tiny Tales](#fill-cart/add-books/add-book-to-cart/tiny-tales)++ to the {_CART}"))

        with it("should keep the realization under the When"):
            expect(self.back).to(contain("```realization\nCart.addBook(book, 1)\n  -> Book.reserve(1)\n  <- CartLine\n```"))

        with it("should write each examples table once"):
            expect(self.back.count("| book | Tiny Tales | 978-1 | Tiny Tales | 5 | 10 |")).to(equal(1))

    with context("that is rendered to TypeScript and read back into its scenarios file"):
        with before.all:
            self.back = _back_from(TypeScriptStoryMap)

        with it("should open with the front matter"):
            expect(self.back.startswith("---\nfidelity: [scenarios]\nartifact: [story-scenarios]\nformat: md\n---\n\n## Story: Add Book To Cart\n")).to(equal(True))

        with it("should keep the story's kind"):
            expect(self.back).to(contain("**Story type:** website"))

        with it("should keep the link to the story map"):
            expect(self.back).to(contain("See the [story map](../../../.context/story-map.md#s-customer----add-book-to-cart) for where this story sits."))

        with it("should keep the domain terms, each with its link"):
            expect(self.back).to(contain(f"### Domain terms\n\n- {_BOOK} — a title the Bookshop sells at a price\n"))

        with it("should link each domain term and each example a step names"):
            expect(self.back).to(contain(f"*When* the Customer adds {_BOOK} ++[Tiny Tales](#fill-cart/add-books/add-book-to-cart/tiny-tales)++ to the {_CART}"))

        with it("should keep the realization under the When"):
            expect(self.back).to(contain("```realization\nCart.addBook(book, 1)\n  -> Book.reserve(1)\n  <- CartLine\n```"))

        with it("should write each examples table once"):
            expect(self.back.count("| book | Tiny Tales | 978-1 | Tiny Tales | 5 | 10 |")).to(equal(1))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


# Requested 2026-11-24: a scenarios file written after the template comes back byte for byte, its line breaks (two
# spaces at the end of a step line), the indent before an And, its Background and its Behaviors heading included.
with description("a scenarios file written after the template, through a code format and back") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("of a story with a Background and a realization, through Python"):
        with it("should come back as the file was written"):
            expect(_back_from(PythonStoryMap)).to(equal(_ADD_BOOK.read_text(encoding="utf-8")))

    with context("of a story with a Background and a realization, through TypeScript"):
        with it("should come back as the file was written"):
            expect(_back_from(TypeScriptStoryMap)).to(equal(_ADD_BOOK.read_text(encoding="utf-8")))

    with context("of a story with a Scenario Outline and its examples, through Python"):
        with it("should come back as the file was written"):
            expect(_back_from(PythonStoryMap, _CHANGE_QUANTITY)).to(equal(_CHANGE_QUANTITY.read_text(encoding="utf-8")))

    with context("of a story with a Scenario Outline and its examples, through TypeScript"):
        with it("should come back as the file was written"):
            expect(_back_from(TypeScriptStoryMap, _CHANGE_QUANTITY)).to(equal(_CHANGE_QUANTITY.read_text(encoding="utf-8")))

    with context("of a story whose Background Givens have a realization of statements, through Python"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.scenarios = _with_given_realization()

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should come back as the file was written"):
            expect(_back_from(PythonStoryMap, self.scenarios)).to(equal(self.scenarios.read_text(encoding="utf-8")))

    with context("of a story whose Background Givens have a realization of statements, through TypeScript"):
        with before.all:
            self.scenarios = _with_given_realization()

        with it("should come back as the file was written"):
            expect(_back_from(TypeScriptStoryMap, self.scenarios)).to(equal(self.scenarios.read_text(encoding="utf-8")))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
