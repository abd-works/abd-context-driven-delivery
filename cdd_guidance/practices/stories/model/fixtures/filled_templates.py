"""The Bookshop whose story files are CDD's own scenario templates as they stand, the story's name filled in: the Python
and JavaScript story tests write each scenario inside the Background's block, and the scenarios file writes one
realization block under the Background's givens."""

from __future__ import annotations

from pathlib import Path

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, FOLDER, JAVASCRIPT, PYTHON, SCENARIOS, STORY, TYPESCRIPT

_TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
_NAMED = "{Story Verb–Noun}"
BOOKS_IN_CART = f"{STORY}/customer-places-an-order-for-the-books-in-the-cart"
# What the scenarios template writes in angle brackets, filled in with what the story test templates say.
_FILLED = {
    "## Story: `<Story Verb–Noun>`": "## Story: Add Book To Cart",
    "*Given* a ++`<ConceptX>`++ `<in the state every scenario starts from>`": "*Given* a customer has a cart",
    "*And* that ++`<ConceptX>`++ holds a ++`<ConceptY>`++ `<in its state>`": "*And* that cart holds a bookmark",
    "#### Scenario 1: `<outcome-oriented scenario name>`": "#### Scenario 1: customer places an order for the books in the cart",
    "#### Scenario 2: `<alternate outcome-oriented scenario name>`": "#### Scenario 2: customer places an order for an empty cart",
}


def _read(language: str) -> str:
    return (_TEMPLATES / language / f"scenarios.{language}").read_text(encoding="utf-8")


def _scenarios_file() -> str:
    text = _read("md")
    for written, filled in _FILLED.items():
        assert written in text, f"templates/md/scenarios.md no longer writes {written}"
        text = text.replace(written, filled, 1)
    return text


def _story_test(language: str) -> str:
    return _read(language).replace(_NAMED, "Add Book To Cart")


TEMPLATE_FILES = {
    **FILES,
    SCENARIOS: _scenarios_file(),
    PYTHON: _story_test("py"),
    TYPESCRIPT: _story_test("ts"),
    JAVASCRIPT: _story_test("js"),
}
